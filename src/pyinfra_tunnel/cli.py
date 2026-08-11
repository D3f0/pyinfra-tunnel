from __future__ import annotations

import argparse
import subprocess
import sys
from importlib.resources import as_file, files
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Deploy and monitor an SSH SOCKS tunnel with pyinfra."
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0",
    )
    parser.add_argument(
        "--inventory",
        required=True,
        type=Path,
        help="Path to the pyinfra inventory file.",
    )
    parser.add_argument(
        "pyinfra_args",
        nargs=argparse.REMAINDER,
        help="Additional arguments passed to pyinfra.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()

    if not args.inventory.is_file():
        print(f"Inventory file not found: {args.inventory}", file=sys.stderr)
        return 2

    deploy_script = files("pyinfra_tunnel").joinpath("deploy.py")
    with as_file(deploy_script) as deploy_path:
        command = [
            "pyinfra",
            str(args.inventory),
            str(deploy_path),
            *args.pyinfra_args,
        ]
        return subprocess.run(command, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
