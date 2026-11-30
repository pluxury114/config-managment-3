"""Command-line interface to the educational assembler and VM."""

import argparse
import sys

from .assembler import format_ir, load_source


def make_parser():
    """Define assembler options in a compact CLI."""
    parser = argparse.ArgumentParser(description="УВМ: вариант 8")
    commands = parser.add_subparsers(dest="command", required=True)
    assemble = commands.add_parser("assemble", help="Разобрать ассемблер")
    assemble.add_argument("--input", "-i", required=True)
    assemble.add_argument("--output", "-o", required=True)
    assemble.add_argument("--test", action="store_true")
    return parser


def main(argv=None):
    """Run the requested CLI command, reporting predictable errors."""
    args = make_parser().parse_args(argv)
    try:
        instructions = load_source(args.input)
        if args.test:
            for instruction in instructions:
                print(format_ir(instruction))
        print(f"Разобрано команд: {len(instructions)}")
        return 0
    except (OSError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
