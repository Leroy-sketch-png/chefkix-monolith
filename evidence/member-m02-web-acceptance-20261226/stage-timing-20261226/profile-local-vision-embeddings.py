"""Profile local SigLIP inference on two historical images in a networkless container.

Usage: python profile-local-vision-embeddings.py --image IMAGE --output NEW.json
The image must contain the AI runtime, SigLIP artifacts, and rice_semantics.py.
This diagnostic does not exercise the private vision service or reference bank.
"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASELINE = ROOT / "evidence/m02-baseline-20261214/images"
CASES = [
    {"case_id": "CHICKEN-01", "file": "chicken_raw_slices.jpg",
     "sha256": "eb8dd6b8ce398ae6a2659f3dd6ee2bdff330e63897d30bb8a5f7352053d0bc59"},
    {"case_id": "RICE-01", "file": "rice_bowl_raw.jpg",
     "sha256": "22e95fa3a53c13ed92fe3aed64336e00cd27ae9ab371abd1482ea4df5565e36c"},
]

SCRIPT = r'''
import hashlib, json, time
from pathlib import Path
from PIL import Image, ImageOps
from src.services import rice_semantics as rs
from src.services.ingredient_vision import _views

rows = []
for case in json.loads(Path('/tmp/manifest.json').read_text()):
    path = Path('/tmp/fixtures') / case['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == case['sha256']
    image = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    for repetition in range(1, 4):
        views = []
        for view in _views(image):
            started = time.perf_counter()
            z = rs.embed(view)
            embedded = time.perf_counter()
            assert z is not None
            means = (rs.food_bank() @ z).mean(0)
            grain = rs.classify(rs._load()[1] @ z)
            ended = time.perf_counter()
            assert means.size > 0
            views.append({'embedMs': round((embedded-started)*1000, 2),
                          'scoreMs': round((ended-embedded)*1000, 2),
                          'grainEvidencePresent': grain is not None})
        rows.append({'case': case['case_id'], 'repetition': repetition, 'views': views})
print(json.dumps(rows))
'''


def docker(*args):
    return subprocess.run(["docker", *map(str, args)], check=True, capture_output=True,
                          text=True, encoding="utf-8", timeout=600).stdout.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Output already exists. Choose a new path.")
    image = docker("image", "inspect", "--format", "{{.Id}}", args.image)
    container = docker("create", "--network", "none", "-e", "OMP_NUM_THREADS=2",
                       "-e", "MKL_NUM_THREADS=2", "-e", "PYTHONPATH=/app", "--entrypoint", "python",
                       image, "/tmp/profile.py")
    try:
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            (temp / "profile.py").write_text(SCRIPT, encoding="utf-8")
            (temp / "manifest.json").write_text(json.dumps(CASES), encoding="utf-8")
            (temp / "fixtures").mkdir()
            for case in CASES:
                shutil.copy2(BASELINE / case["file"], temp / "fixtures" / case["file"])
            for name in ("profile.py", "manifest.json", "fixtures"):
                docker("cp", temp / name, container + ":/tmp/" + name)
            rows = json.loads(docker("start", "-a", container))
            assert docker("inspect", "--format", "{{.State.ExitCode}}", container) == "0"
        report = {"scope": "Historical images; two actual local embedding views per run. "
                  "Excludes YOLO, private proposal/confirmation, reference-bank matching, "
                  "network and UI. First embedding includes cold model load. Not web acceptance.",
                  "imageId": image, "cases": CASES, "rows": rows}
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print("Recorded", len(rows), "historical diagnostic runs.")
    finally:
        docker("rm", "-f", "-v", container)


if __name__ == "__main__":
    main()
