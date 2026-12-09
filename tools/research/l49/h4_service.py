"""Loopback-only H4 synthetic service; no real cases are bundled."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
from threading import Event

from .operator_cli import load_cases
from .operator_flow import serve
from .operator_scoring import assigned_store


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--schedule-sha256", required=True)
    parser.add_argument("--state-dir", type=Path, required=True)
    parser.add_argument("--bind", default=os.environ.get("H4_BIND", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("H4_PORT", "18888")))
    parser.add_argument("--base-path", default=os.environ.get("H4_BASE_PATH", "/h4"))
    args = parser.parse_args()
    if args.bind not in {"127.0.0.1", "::1", "localhost"}:
        parser.error("synthetic service must bind loopback")
    if not args.state_dir.is_dir():
        parser.error("state_dir_must_exist_and_be_private")
    cases = load_cases(args.inventory, args.inventory_sha256)
    ledger = args.state_dir / "responses.jsonl"
    store = assigned_store(cases, args.seed, args.schedule_sha256, str(ledger))
    server = serve(store, sequential_only=True, host=args.bind, port=args.port, base_path=args.base_path)
    print(f"H4_SYNTHETIC_READY http://{args.bind}:{server.server_port}{args.base_path}/", flush=True)
    try:
        Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
