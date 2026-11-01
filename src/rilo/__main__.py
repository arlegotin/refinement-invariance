"""Strict command dispatch; scientific commands arrive at their own gates."""

import argparse
import json
from pathlib import Path
import sys

from .environment import discover


class _InvalidInvocation(ValueError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _InvalidInvocation(message)


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(prog="rilo", description="Refinement-invariant learning diagnostics")
    commands = parser.add_subparsers(dest="command", required=True)
    discovery = commands.add_parser("discover", help="record CPU capability and provenance")
    discovery.add_argument("--output", type=Path, required=True)
    try:
        args = parser.parse_args(argv)
        record = discover(args.output)
    except _InvalidInvocation as error:
        print(f"rilo: {error}", file=sys.stderr)
        return 2
    except SystemExit as exit_result:
        return int(exit_result.code)
    except OSError as error:
        print(f"rilo: {error}", file=sys.stderr)
        return 2
    summary = {
        "schema_version": 1, "output": str(args.output),
        "capabilities_passed": record["capabilities"]["passed"],
    }
    print(json.dumps(summary, allow_nan=False))
    return 0 if record["capabilities"]["passed"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
