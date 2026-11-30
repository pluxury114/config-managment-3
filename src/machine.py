"""Accumulator virtual machine with separate code and data memory."""

import csv
from pathlib import Path

from .isa import MAX_ADDRESS, MIN_ADDRESS, decode_one


MAX_DUMP_CELLS = 100_000


class Machine:
    """Run encoded instructions, keeping code separate from data cells."""

    def __init__(self):
        """Initialize zeroed data memory and the accumulator."""
        self.accumulator = 0
        self.memory = {}
        self.executed = 0

    def read(self, address):
        """Read a signed integer from the validated data address."""
        self.check_address(address)
        return self.memory.get(address, 0)

    def write(self, address, value):
        """Write a signed integer to a sparse data-memory cell."""
        self.check_address(address)
        self.memory[address] = value

    @staticmethod
    def check_address(address):
        """Reject addresses not representable in the VM address space."""
        if (
            type(address) is not int
            or not MIN_ADDRESS <= address <= MAX_ADDRESS
        ):
            raise ValueError(f"Недопустимый адрес памяти: {address}")

    def execute(self, instruction):
        """Execute one load or memory-transfer instruction."""
        if instruction.name == "LOAD":
            self.accumulator = instruction.operand
        elif instruction.name == "READ":
            self.accumulator = self.read(self.accumulator)
        elif instruction.name == "STORE":
            self.write(instruction.operand, self.accumulator)
        elif instruction.name == "ABS":
            self.accumulator = abs(self.read(instruction.operand))
        else:
            raise ValueError(
                f"Операция не реализована: {instruction.name}"
            )

    def run(self, program):
        """Fetch variable-length instructions from the encoded program."""
        offset = 0
        while offset < len(program):
            instruction, offset = decode_one(program, offset)
            self.execute(instruction)
            self.executed += 1
        return self.executed


def write_dump(machine, start, end, path):
    """Export the inclusive data-memory range to address/value CSV."""
    Machine.check_address(start)
    Machine.check_address(end)
    if end < start:
        raise ValueError("Последний адрес меньше первого")
    if end - start + 1 > MAX_DUMP_CELLS:
        raise ValueError("Слишком большой диапазон для CSV-дампа")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(("address", "value"))
        for address in range(start, end + 1):
            writer.writerow((address, machine.read(address)))
