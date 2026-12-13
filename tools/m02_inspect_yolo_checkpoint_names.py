"""Read the pinned YOLO checkpoint's class-name map without deserializing it.

This inspects only the pickle opcode stream embedded in the PyTorch ZIP
container. It never calls pickle.loads or torch.load and never executes model
code. The tool is for a static class-contract audit, not inference.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pickletools
import zipfile
from datetime import datetime, timezone
from pathlib import Path


EXPECTED_SHA256 = "06e0965c4ab1530a3e2e82914c204556f4e3f9ad653775874e1e46344272311f"
EXPECTED_CLASSES = (
    "apple", "banana", "beef", "bell pepper", "cabbage", "carrot", "chicken",
    "chili", "crab", "egg", "eggplant", "garlic", "ginger", "jalapeno", "kiwi",
    "lemon", "lettuce", "mango", "mushroom", "onion", "oyster", "pea", "pork",
    "potato", "rice", "salmon", "shrimp", "spinach", "tofu", "tomato",
)
IGNORED_CONTAINER_OPS = {"MEMOIZE", "BINPUT", "LONG_BINPUT", "BINGET", "LONG_BINGET"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checkpoint_names(pickle_stream: bytes) -> dict[int, str]:
    operations = list(pickletools.genops(pickle_stream))
    candidates: list[dict[int, str]] = []

    for index, (opcode, argument, _) in enumerate(operations):
        if argument != "names" or opcode.name not in {"BINUNICODE", "SHORT_BINUNICODE", "UNICODE"}:
            continue

        empty_dict_index = next(
            (
                cursor
                for cursor in range(index + 1, min(index + 5, len(operations)))
                if operations[cursor][0].name == "EMPTY_DICT"
            ),
            None,
        )
        if empty_dict_index is None:
            continue

        mark_index = next(
            (
                cursor
                for cursor in range(empty_dict_index + 1, min(empty_dict_index + 4, len(operations)))
                if operations[cursor][0].name == "MARK"
            ),
            None,
        )
        if mark_index is None:
            continue

        values: list[object] = []
        cursor = mark_index + 1
        while cursor < len(operations) and operations[cursor][0].name != "SETITEMS":
            item_opcode, item_argument, _ = operations[cursor]
            if item_opcode.name not in IGNORED_CONTAINER_OPS and isinstance(item_argument, (int, str)):
                values.append(item_argument)
            cursor += 1

        if cursor == len(operations) or len(values) == 0 or len(values) % 2:
            continue

        pairs = list(zip(values[0::2], values[1::2]))
        if all(isinstance(key, int) and isinstance(value, str) for key, value in pairs):
            candidates.append({key: value for key, value in pairs})

    matching_candidates = [candidate for candidate in candidates if tuple(candidate.values()) == EXPECTED_CLASSES]
    if len(matching_candidates) == 1:
        return matching_candidates[0]
    if len(candidates) == 1:
        return candidates[0]
    raise ValueError(f"expected_one_class_name_map_found_{len(candidates)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path, help="Path to the pinned .pt checkpoint")
    parser.add_argument("--output", type=Path, help="Optional JSON receipt output path")
    args = parser.parse_args()

    if not args.checkpoint.is_file():
        raise SystemExit("checkpoint_file_missing")

    digest = sha256_file(args.checkpoint)
    with zipfile.ZipFile(args.checkpoint) as archive:
        pickle_members = [name for name in archive.namelist() if name == "data.pkl" or name.endswith("/data.pkl")]
        if len(pickle_members) != 1:
            raise SystemExit(f"expected_one_pickle_member_found_{len(pickle_members)}")
        names = checkpoint_names(archive.read(pickle_members[0]))

    ordered_names = [names[index] for index in sorted(names)]
    result = {
        "protocol": "static checkpoint class-name audit; no pickle or model deserialization",
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "checkpoint_file": args.checkpoint.name,
        "checkpoint_sha256": digest,
        "checkpoint_hash_matches_pin": digest == EXPECTED_SHA256,
        "pickle_member": pickle_members[0],
        "class_count": len(names),
        "rice_class_index": next((index for index, name in names.items() if name == "rice"), None),
        "class_names_by_index": ordered_names,
        "class_order_matches_contract": tuple(ordered_names) == EXPECTED_CLASSES,
        "inspection_method": "zipfile plus pickletools opcode parsing; no pickle.loads, torch.load, inference, or model execution",
    }

    encoded = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0 if result["checkpoint_hash_matches_pin"] and result["class_order_matches_contract"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
