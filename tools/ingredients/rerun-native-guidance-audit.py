"""Rerun the independent source archive audit into a new evidence directory."""
import importlib.util
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
path=Path(__file__).with_name('audit-source-integrity.py')
spec=importlib.util.spec_from_file_location('independent_native_audit',path)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.OUT=ROOT/'output/deterministic-guidance-audit-20270101/mapping-integrity'
module.main()
