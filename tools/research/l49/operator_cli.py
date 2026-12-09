"""Run or score the private, local H4 operator flow with pinned inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from threading import Event

from .operator_flow import AssignedCase, serve
from .operator_scoring import assigned_store, score_saved


def load_cases(path: Path, expected_sha256: str) -> list[AssignedCase]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("inventory_pin_mismatch")
    rows = json.loads(raw)["cases"]
    if len(rows) != 12 or len({r["food_id"] for r in rows}) != 12:
        raise ValueError("expected_12_distinct_foods")
    if any(r["relation"] != "PRESENT" or r["export_filter_state"] != "EXPORT_ELIGIBLE" for r in rows):
        raise ValueError("non_exportable_record")
    return [
        AssignedCase(
            f"c{i:02d}", "", row["food_name"], row["compound_name"],
            "FooDB 1.0", "Bản ghi nguồn: có ghi nhận hợp chất đang xét.",
            "Bạn đang xem thông tin về một nguyên liệu trong công thức.",
        )
        for i, row in enumerate(rows, 1)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("serve", "score"))
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--schedule-sha256", required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    try:
        cases = load_cases(args.inventory, args.inventory_sha256)
        if args.ledger.resolve() == args.inventory.resolve():
            raise ValueError("ledger_must_not_overwrite_the_inventory")
        if args.action == "score":
            result = score_saved(cases, args.seed, args.schedule_sha256, str(args.ledger))
            print(json.dumps(asdict(result), sort_keys=True))
            return
        if not args.ledger.parent.is_dir():
            raise ValueError("ledger_requires_an_existing_private_directory")
        store = assigned_store(cases, args.seed, args.schedule_sha256, str(args.ledger))
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(2, f"H4 refused: {exc}\n")
    server = serve(store, sequential_only=True)
    print(f"http://127.0.0.1:{server.server_port}/?p=P01", flush=True)
    try:
        Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
