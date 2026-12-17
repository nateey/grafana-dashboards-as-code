"""python -m dashgen build boards/ -o out/"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

from .dashboard import Dashboard


def load_dashboards(path: Path) -> list[Dashboard]:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if hasattr(module, "build"):
        result = module.build()
        return result if isinstance(result, list) else [result]
    return [v for v in vars(module).values() if isinstance(v, Dashboard)]


def sources(target: Path) -> list[Path]:
    if target.is_dir():
        return sorted(p for p in target.glob("*.py") if not p.name.startswith("_"))
    return [target]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dashgen")
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="render dashboards to JSON")
    build.add_argument("source", type=Path)
    build.add_argument("-o", "--out", type=Path, default=Path("out"))
    check = sub.add_parser("check", help="validate without writing")
    check.add_argument("source", type=Path)
    args = parser.parse_args(argv)

    failures = 0
    for source in sources(args.source):
        for dashboard in load_dashboards(source):
            problems = dashboard.validate()
            if problems:
                failures += 1
                for problem in problems:
                    print(f"FAIL {dashboard.uid}: {problem}", file=sys.stderr)
                continue
            if args.command == "build":
                path = dashboard.write(args.out)
                print(f"wrote {path} ({len(dashboard.all_panels())} panels)")
            else:
                print(f"ok   {dashboard.uid}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
