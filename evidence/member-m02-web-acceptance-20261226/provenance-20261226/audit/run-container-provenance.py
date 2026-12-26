"""Run M-02 through a built FE container on a fresh, isolated Docker network.

Only historical images and synthetic credentials are used. No existing service
is stopped or modified. The unique resources created here are removed on exit.
"""
from pathlib import Path
import argparse
import json
import os
import runpy
import subprocess
import time
import uuid
from hashlib import sha256

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("M02_WORKSPACE_ROOT", HERE.parents[1]))
TEST = Path(os.environ.get("M02_TEST_FIXTURES", ROOT / "evidence/member-m02-real-local-20261226"))
FE_IMAGE = os.environ.get("M02_FE_IMAGE", "chefkix-m02-fe-verify:20261226-timing-provenance")
JAR = Path(os.environ.get("M02_BACKEND_JAR", ROOT / "artifacts/m02-e2e-20261226/app.jar"))
PREFIX = "m02-web-" + uuid.uuid4().hex
NETWORK = PREFIX + "-net"


def docker(*args, env=None, timeout=120):
    return subprocess.run(["docker", *map(str, args)], check=True, env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=timeout).stdout.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--diagnostic-only", action="store_true")
    args = parser.parse_args()
    ai_image = os.environ.get("M02_AI_IMAGE", "chefkix-m02-ai-provenance:20261226")
    backend_ref = os.environ.get("M02_BACKEND_IMAGE", "chefkix-infrastructure-chefkix")
    image = docker("image", "inspect", "--format", "{{.Id}}", ai_image)
    for ref in (FE_IMAGE, image, "mongo:7.0", "redis:7-alpine",
                "maven:3.9.9-eclipse-temurin-21", backend_ref):
        docker("image", "inspect", "--format", "{{.Id}}", ref)
    timing_enabled = docker("image", "inspect", "--format",
        '{{index .Config.Labels "com.chefkix.m02-timing-enabled"}}', FE_IMAGE)
    if timing_enabled != "true":
        raise RuntimeError("Frontend image does not declare M-02 timing enabled")
    assert JAR.is_file()
    endpoint = os.environ.get("M02_DETECTOR_ENDPOINT") or runpy.run_path(
        str(HERE / "probe-staging-detector-network.py"))["rendered_endpoint"]()
    frontend_image = docker("image", "inspect", "--format", "{{.Id}}", FE_IMAGE)
    backend_image = docker("image", "inspect", "--format", "{{.Id}}", backend_ref)
    key_line = next(s for s in (TEST / "detector-test.env").read_text(encoding="utf-8-sig").splitlines()
                    if s.startswith("AI_SERVICE_API_KEY="))
    env = dict(os.environ, AI_SERVICE_API_KEY=key_line.partition("=")[2])
    created = []
    network_created = False

    def create(name, *args):
        container = PREFIX + "-" + name
        docker("create", "--name", container, "--network", NETWORK, *args, env=env)
        created.append(container)
        return container

    try:
        docker("network", "create", "--internal", NETWORK)
        network_created = True
        mongo = create("mongo", "--network-alias", "m02-mongo", "mongo:7.0")
        redis = create("redis", "--network-alias", "m02-redis", "redis:7-alpine")
        issuer = create("issuer", "--network-alias", "m02-issuer", "--entrypoint", "java",
                        "maven:3.9.9-eclipse-temurin-21", "/tmp/TestIssuer.java")
        docker("cp", TEST / "TestIssuer.java", issuer + ":/tmp/TestIssuer.java")
        backend = create("backend", "--network-alias", "chefkix", "--env-file", TEST / "backend-test.env",
                         "--entrypoint", "java", backend_image, "-jar", "/tmp/app.jar")
        docker("cp", JAR, backend + ":/tmp/app.jar")
        ai = create("ai", "--network-alias", "ai-service", "--env-file", TEST / "detector-test.env",
                    "-e", "INGREDIENT_VISION_ENABLED=false", image)
        fe = create("frontend", "--network-alias", "frontend", "-p", "127.0.0.1::3000",
                    "-e", "BACKEND_URL=http://chefkix:8080", "-e", "AI_SERVICE_URL=http://ai-service:8000",
                    "-e", "INGREDIENT_DETECTION_BACKEND_URL=" + endpoint,
                    "-e", "AI_SERVICE_API_KEY", frontend_image)
        for container in (mongo, redis, issuer, backend, ai):
            docker("start", container)
        # Check readiness over the private network. No secrets or response bodies are logged.
        wait = """import time, urllib.request
urls = ['http://m02-issuer:18080/token', 'http://chefkix:8080/api/v1/knowledge/ingredients', 'http://ai-service:8000/health/live']
for url in urls:
 for _ in range(120):
  try:
   with urllib.request.urlopen(url, timeout=5) as response:
    if response.status == 200: break
  except Exception: pass
  time.sleep(1)
 else: raise SystemExit('Private service did not become ready')
"""
        docker("exec", ai, "python", "-c", wait, timeout=420)
        seed = """const c=db.getSiblingDB('chefkix_m02_e2e').user_profiles;
c.insertMany([{userId:'m02-e2e-test',username:'m02-e2e-test',email:'test@example.invalid',allergenFlags:[]},
{userId:'m02-e2e-soy',username:'m02-e2e-soy',email:'soy@example.invalid',allergenFlags:['soy']}]);"""
        docker("exec", mongo, "mongosh", "--quiet", "--eval", seed)
        docker("start", fe)
        # Docker Desktop requires a gateway for loopback port publication.
        docker("network", "connect", "bridge", fe)
        port = docker("port", fe, "3000/tcp").rsplit(":", 1)[-1]
        base = "http://127.0.0.1:" + port
        from urllib.request import urlopen
        for _ in range(90):
            try:
                with urlopen(base + "/scan", timeout=5) as response:
                    if response.status == 200:
                        break
            except OSError:
                pass
            time.sleep(1)
        else:
            raise RuntimeError("Frontend did not become ready")
        check_script = Path(os.environ.get("M02_RUNTIME_CHECK",
            ROOT / "artifacts/m02-current-20261226/infrastructure/scripts/check-m02-runtime.mjs"))
        diagnostic = subprocess.run(
            ["docker", "exec", "-i", fe, "node", "--input-type=module", "-"],
            input=check_script.read_text(encoding="utf-8"), capture_output=True,
            text=True, encoding="utf-8", timeout=60)
        if not diagnostic.stdout.strip():
            raise RuntimeError("Runtime diagnostic did not return a receipt")
        receipt = json.loads(diagnostic.stdout)
        (HERE / "container-runtime-provenance-diagnostic.json").write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        if diagnostic.returncode != 0 or not receipt["passed"]:
            raise RuntimeError("Runtime diagnostic failed; inspect its status-only receipt")
        if args.diagnostic_only:
            print("Isolated runtime diagnostic passed")
            return
        test_env = dict(os.environ, M02_WEB_BASE=base, M02_ISSUER_CONTAINER=issuer,
                        M02_FE_IMAGE=frontend_image, M02_AI_IMAGE=image, M02_BACKEND_IMAGE=backend_image,
                        M02_BACKEND_JAR_SHA256=sha256(JAR.read_bytes()).hexdigest(), M02_DETECTOR_ENDPOINT=endpoint)
        subprocess.run(["node", str(HERE / "container-browser-provenance.mjs")], env=test_env,
                       check=True, timeout=600)
    finally:
        for container in reversed(created):
            try:
                docker("rm", "-f", "-v", container)
            except subprocess.SubprocessError:
                print("Cleanup failed for " + container)
        if network_created:
            try:
                docker("network", "rm", NETWORK)
            except subprocess.SubprocessError:
                print("Cleanup failed for " + NETWORK)


if __name__ == "__main__":
    main()
