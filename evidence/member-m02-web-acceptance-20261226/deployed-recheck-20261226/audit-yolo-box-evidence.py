"""Exercise the real YOLO box-to-evidence helper on frozen historical images.

Usage: python audit-yolo-box-evidence.py --ai-router PATH --image IMAGE --output NEW.json
The private vision guard is not run. Known labels are hypotheses for this diagnostic.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parents[1] / "m02-baseline-20261214"
SCRIPT = r'''
import csv, hashlib, io, json
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image, ImageOps
from src.ml_loader import ml_loader
from src.routers.detection import _detections_from_results, _matching_yolo_evidence

manifest = Path('/tmp/manifest.csv')
checkpoint = Path('/app/models/yolov8_food_ingredients.pt')
assert hashlib.file_digest(checkpoint.open('rb'), 'sha256').hexdigest() == (
    '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f')
with manifest.open(encoding='utf-8-sig', newline='') as stream:
    cases = sorted(csv.DictReader(stream), key=lambda row: int(row['run_order']))
model = ml_loader.load_yolo()
assert model is not None
report = {'recordedUtc': datetime.now(timezone.utc).isoformat(), 'threshold': 0.20,
          'scope': 'Historical raw YOLO diagnostic. Known target used as hypothesis; no vision guard or web.',
          'checkpointSha256': '06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f',
          'manifestSha256': hashlib.sha256(manifest.read_bytes()).hexdigest(), 'cases': []}
for case in cases:
    name = case['file']
    assert Path(name).name == name
    path = Path('/tmp/images') / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == case['sha256']
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
    with redirect_stdout(io.StringIO()):
        results = list(model(image, conf=0.20, verbose=False))
    boxes = _detections_from_results(results, model)
    target = case['target_class']
    evidence = _matching_yolo_evidence(boxes, target)
    report['cases'].append({'id': case['case_id'], 'role': case['case_role'], 'target': target,
        'sha256': case['sha256'], 'rawBoxCount': len(boxes),
        'matchingTargetEvidence': evidence.model_dump() if evidence else None})
Path('/tmp/result.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
'''


def docker(*args):
    return subprocess.run(["docker", *map(str, args)], check=True, capture_output=True,
                          text=True, encoding="utf-8", timeout=600).stdout.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ai-router", required=True, type=Path)
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    assert args.ai_router.is_file() and not args.output.exists()
    image_id = docker("image", "inspect", "--format", "{{.Id}}", args.image)
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        script = Path(temp) / "audit.py"
        script.write_text(SCRIPT, encoding="utf-8")
        container = docker("create", "--network", "none", "-e", "PYTHONPATH=/app", "-e", "OMP_NUM_THREADS=2",
                           "-e", "MKL_NUM_THREADS=2", "--entrypoint", "python", image_id, "/tmp/audit.py")
        try:
            docker("cp", script, container + ":/tmp/audit.py")
            docker("cp", args.ai_router, container + ":/app/src/routers/detection.py")
            docker("cp", BASELINE / "frozen-manifest.csv", container + ":/tmp/manifest.csv")
            docker("cp", BASELINE / "images", container + ":/tmp/images")
            run = subprocess.run(["docker", "start", "-a", container], capture_output=True,
                                 text=True, encoding="utf-8", errors="replace", timeout=600)
            if run.returncode:
                raise RuntimeError("Isolated audit failed: " + run.stderr[-1500:])
            assert docker("inspect", "--format", "{{.State.ExitCode}}", container) == "0"
            result = Path(temp) / "result.json"
            docker("cp", container + ":/tmp/result.json", result)
            report = json.loads(result.read_text(encoding="utf-8"))
            report["imageId"] = image_id
            report["routerSha256"] = sha256(args.ai_router.read_bytes()).hexdigest()
            with args.output.open("x", encoding="utf-8") as output:
                json.dump(report, output, indent=2)
                output.write("\n")
            print("Recorded", len(report["cases"]), "historical YOLO cases")
        finally:
            docker("rm", "-f", "-v", container)


if __name__ == "__main__":
    main()
