"""Read human-readable assembly and create intermediate commands."""

from pathlib import Path

from .isa import Instruction, SPECS, validate_instruction


def parse_source(source):
    """Parse one mnemonic per line, allowing blank lines and # comments."""
    result = []
    for number, line in enumerate(source.splitlines(), start=1):
        text = line.split("#", 1)[0].strip()
        if not text:
            continue
        parts = text.split()
        name = parts[0].upper()
        if name not in SPECS:
            raise ValueError(f"Строка {number}: неизвестная команда {name}")
        needs_operand = bool(SPECS[name].operand_bits)
        count = 1 + needs_operand
        if len(parts) != count:
            raise ValueError(f"Строка {number}: неверное число аргументов")
        try:
            operand = int(parts[1], 0) if needs_operand else None
        except ValueError as error:
            raise ValueError(
                f"Строка {number}: аргумент должен быть целым числом"
            ) from error
        instruction = Instruction(name, operand)
        try:
            validate_instruction(instruction)
        except ValueError as error:
            raise ValueError(f"Строка {number}: {error}") from error
        result.append(instruction)
    return result


def load_source(path):
    """Load assembly text from UTF-8 source file."""
    return parse_source(Path(path).read_text(encoding="utf-8-sig"))


def format_ir(instruction):
    """Show the variant's A/B instruction fields for stage one."""
    spec = SPECS[instruction.name]
    if spec.operand_bits:
        return f"{instruction.name}: A={spec.opcode}, B={instruction.operand}"
    return f"{instruction.name}: A={spec.opcode}"
