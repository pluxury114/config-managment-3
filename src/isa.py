"""Instruction names and their fields for VM variant 8."""

from dataclasses import dataclass


OPCODE_BITS = 7
MIN_ADDRESS = 0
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
    if not spec.operand_bits:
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


def encode_instruction(instruction):
    """Pack the opcode and operand into little-endian instruction bytes."""
    validate_instruction(instruction)
    spec = SPECS[instruction.name]
    unsigned = instruction.operand or 0
    mask = (1 << spec.operand_bits) - 1
    word = spec.opcode | ((unsigned & mask) << OPCODE_BITS)
    return word.to_bytes(spec.size, byteorder="little")


def encode_program(instructions):
    """Assemble a sequence of intermediate instructions."""
    return b"".join(encode_instruction(item) for item in instructions)


def decode_one(program, offset):
    """Decode one instruction and return it with the next byte position."""
    if offset >= len(program):
        raise ValueError("Нет команды по указанному смещению")
    opcode = program[offset] & ((1 << OPCODE_BITS) - 1)
    for name, spec in SPECS.items():
        if spec.opcode == opcode:
            break
    else:
        raise ValueError(f"Неизвестный код операции: {opcode}")
    if offset + spec.size > len(program):
        raise ValueError("Обрезанная машинная команда")
    word = int.from_bytes(program[offset:offset + spec.size], "little")
    if word >> (OPCODE_BITS + spec.operand_bits):
        raise ValueError("У команды установлены неиспользуемые старшие биты")
    if not spec.operand_bits:
        return Instruction(name), offset + spec.size
    operand = (word >> OPCODE_BITS) & ((1 << spec.operand_bits) - 1)
    if name == "LOAD" and operand & (1 << (spec.operand_bits - 1)):
        operand -= 1 << spec.operand_bits
    return Instruction(name, operand), offset + spec.size


def decode_program(program):
    """Decode an entire program without assuming fixed-size commands."""
    instructions = []
    offset = 0
    while offset < len(program):
        instruction, offset = decode_one(program, offset)
        instructions.append(instruction)
    return instructions
