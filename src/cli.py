"""Command-line interface to the educational assembler and VM."""

import argparse
import sys

from pathlib import Path

from .assembler import load_source
from .isa import encode_program


def make_parser():
    """Define assembler options in a compact CLI."""
    parser = argparse.ArgumentParser(description="УВМ: вариант 8")
    commands = parser.add_subparsers(dest="command", required=True)
    assemble = commands.add_parser("assemble", help="Разобрать ассемблер")
    assemble.add_argument("--input", "-i", required=True)
    assemble.add_argument("--output", "-o", required=True)
    assemble.add_argument("--test", action="store_true")
    run = commands.add_parser("run", help="Выполнить машинный код")
    run.add_argument("--input", "-i", required=True)
    run.add_argument("--dump", "-d", required=True)
    run.add_argument("--start", type=int, required=True)
    run.add_argument("--end", type=int, required=True)
    return parser


def run_binary(args):
    """Run a machine program and export the chosen CSV range."""
    from .machine import Machine, write_dump

    program = Path(args.input).read_bytes()
    machine = Machine()
    count = machine.run(program)
    write_dump(machine, args.start, args.end, args.dump)
    print(f"Выполнено команд: {count}")
    print(f"CSV-дамп: {args.dump}")
    return 0


def main(argv=None):
    """Run the requested CLI command, reporting predictable errors."""
    args = make_parser().parse_args(argv)
    try:
        if args.command == "run":
            return run_binary(args)
        instructions = load_source(args.input)
        data = encode_program(instructions)
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(data)
        print(f"Ассемблировано команд: {len(instructions)}")
        if args.test:
            print(", ".join(f"0x{byte:02X}" for byte in data))
        return 0
    except (OSError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
