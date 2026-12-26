"""Validate and run a reviewed intake in a pinned, offline Docker container."""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "protocol"
sys.path.insert(0, str(PROTOCOL))
import m02_fresh_cohort as cohort


def docker(*args, timeout=120, capture=False):
    return subprocess.run(["docker", *map(str, args)], check=True, timeout=timeout,
                          capture_output=capture, text=True, encoding="utf-8")


def check_image():
    image = cohort.read_json(PROTOCOL / "runtime-image.json")["image_id"]
    actual = docker("image", "inspect", "--format", "{{.Id}}", image,
                    timeout=30, capture=True).stdout.strip()
    if actual != image:
        raise ValueError("Pinned local Docker image is unavailable")
    return image


def in_container(image, code, data=None, output=None, timeout=7200):
    # Copy only the needed inputs into a disposable, network-isolated container.
    # This also avoids Windows bind-mount and file-sharing dependencies.
    name = "chefkix-m02-workstation-" + uuid.uuid4().hex
    created = False
    try:
        docker("create", "--name", name, "--pull=never", "--network", "none",
               "--entrypoint", "python", image, "-u", "-c", code, capture=True)
        created = True
        docker("cp", str(PROTOCOL) + "/.", name + ":/protocol", timeout=1800)
        if data is not None:
            docker("cp", str(data) + "/.", name + ":/data", timeout=1800)
        docker("start", "-a", name, timeout=timeout)
        state = docker("inspect", "--format", "{{.State.ExitCode}}", name,
                       capture=True).stdout.strip()
        if state != "0":
            raise ValueError("Evaluation container exited with code " + state)
        if output is not None:
            docker("cp", name + ":/tmp/m02-out/.", output, timeout=1800)
    finally:
        if created:
            try:
                docker("rm", "--force", "--volumes", name, capture=True)
            except (OSError, subprocess.SubprocessError) as error:
                print("Could not remove temporary container " + name + ": " + str(error), file=sys.stderr)


def stage_inputs(directory, root, manifest, rows):
    paths = {manifest.relative_to(root)}
    paths.update((root / row["local_file_token"]).resolve().relative_to(root) for row in rows)
    for relative in paths:
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, target)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=HERE / "private-data")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--check-runtime", action="store_true", help="Verify the pinned local image without images")
    parser.add_argument("--run", action="store_true", help="Freeze and run inference after validation")
    parser.add_argument("--timeout", type=int, default=7200, help="Maximum seconds for container execution")
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    runtime = cohort.read_json(PROTOCOL / "local-cpu-runtime-pinned.json")
    cohort.runtime_check(runtime)
    if runtime["fixture_only"]:
        parser.error("Fixture runtime cannot evaluate a real cohort")
    image_pin = cohort.read_json(PROTOCOL / "runtime-image.json")
    if image_pin["source_revision"] != runtime["source_revision"]:
        parser.error("Image and runtime source revisions differ")
    if cohort.digest(PROTOCOL / "excluded-historical-sha256.txt") != image_pin["excluded_sha256"]:
        parser.error("Historical exclusion list differs from the pinned list")
    for name, key in (("run_local_yolo.py", "runner_sha256"), ("m02_fresh_cohort.py", "scorer_sha256")):
        if cohort.digest(PROTOCOL / name) != runtime[key]:
            parser.error("Pinned file hash mismatch: " + name)
    if args.check_runtime:
        if args.run or args.manifest:
            parser.error("--check-runtime does not use a manifest or run inference")
        code = ("import json,sys;sys.path.insert(0,'/protocol');import run_local_yolo as r;"
                "from pathlib import Path;p=json.loads(Path('/protocol/local-cpu-runtime-pinned.json').read_text());"
                "d=r.describe(p['source_revision']);assert all(p.get(k)==v for k,v in d.items());"
                "assert r.cohort.digest('/app/models/yolov8_food_ingredients.pt')==r.cohort.CHECKPOINT;"
                "print('Pinned offline runtime verified')")
        in_container(check_image(), code, timeout=args.timeout)
        return 0
    if not args.manifest:
        parser.error("--manifest is required")
    root, manifest = args.data_dir.resolve(), args.manifest.resolve()
    if not manifest.is_relative_to(root / "exports") or manifest.suffix.lower() != ".csv":
        parser.error("Manifest must be a CSV exported under the data directory")
    rows, inventory = cohort.intake(manifest, root, PROTOCOL / "excluded-historical-sha256.txt",
                                    runtime["pinned_at_utc"])
    if not args.run:
        print(json.dumps({"mode": "validation_only", "inventory": inventory}, indent=2))
        return 0
    image = check_image()
    out = root / "results" / str(uuid.uuid4())
    out.mkdir(parents=True, exist_ok=False)
    common = ["--runtime", "/protocol/local-cpu-runtime-pinned.json",
              "--manifest", "/data/" + manifest.relative_to(root).as_posix(), "--raw-root", "/data",
              "--excluded", "/protocol/excluded-historical-sha256.txt"]
    commands = [
        ["/protocol/m02_fresh_cohort.py", "freeze", *common, "--receipt", "/tmp/m02-out/freeze.json"],
        ["/protocol/run_local_yolo.py", "run", *common, "--checkpoint",
         "/app/models/yolov8_food_ingredients.pt", "--receipt", "/tmp/m02-out/freeze.json",
         "--output", "/tmp/m02-out/predictions.jsonl"],
        ["/protocol/m02_fresh_cohort.py", "score", *common, "--receipt", "/tmp/m02-out/freeze.json",
         "--predictions", "/tmp/m02-out/predictions.jsonl", "--output", "/tmp/m02-out/scores.json"],
    ]
    code = ("import pathlib,subprocess,sys;pathlib.Path('/tmp/m02-out').mkdir();"
            "commands=" + repr(commands) + ";"
            "[subprocess.run([sys.executable,*c],check=True) for c in commands]")
    with tempfile.TemporaryDirectory(prefix=".m02-staging-", dir=root) as staging:
        stage_inputs(Path(staging), root, manifest, rows)
        in_container(image, code, data=Path(staging), output=out, timeout=args.timeout)
    score = cohort.read_json(out / "scores.json")["detector_status"]
    print(json.dumps({"scope": "offline_detector_only", "status": score, "results": str(out)}))
    return 0 if score == "PASS" else 3 if score == "NOT_EVALUABLE" else 4


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        raise SystemExit("Evaluation stopped: " + str(error))
