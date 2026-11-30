"""Instruction names and their fields for VM variant 8."""

from dataclasses import dataclass


OPCODE_BITS = 7
MAX_ADDRESS = (1 << 22) - 1


@dataclass(frozen=True)
class Spec:
    """Bit layout of a single instruction."""

    opcode: int
    operand_bits: int
    size: int


SPECS = {
    "LOAD": Spec(110, 20, 4),
    "READ": Spec(70, 0, 1),
    "STORE": Spec(123, 22, 4),
    "ABS": Spec(80, 22, 4),
}


@dataclass(frozen=True)
class Instruction:
    """Intermediate instruction with a readable operand."""

    name: str
    operand: int | None = None


def validate_instruction(instruction):
    """Check an instruction before it is encoded or executed."""
    spec = SPECS.get(instruction.name)
    if spec is None:
        raise ValueError(f"Неизвестная команда: {instruction.name}")
    value = instruction.operand
    if spec.operand_bits == 0:
        if value is not None:
            raise ValueError(f"{instruction.name} не принимает аргумент")
        return
    if type(value) is not int:
        raise ValueError(f"{instruction.name}: требуется целый аргумент")
    if instruction.name == "LOAD":
        minimum = -(1 << (spec.operand_bits - 1))
        maximum = (1 << (spec.operand_bits - 1)) - 1
    else:
        minimum, maximum = 0, (1 << spec.operand_bits) - 1
    if not minimum <= value <= maximum:
        raise ValueError(
            f"{instruction.name}: аргумент вне диапазона "
            f"{minimum}..{maximum}: {value}"
        )
