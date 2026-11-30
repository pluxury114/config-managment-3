"""Stage four: the ABS arithmetic operation on data memory."""

import csv
import tempfile
import unittest
from pathlib import Path

from src.assembler import load_source, parse_source
from src.isa import encode_program
from src.machine import Machine, write_dump


class AbsTests(unittest.TestCase):
    """Confirm ABS reads a data cell into the accumulator."""

    def test_negative(self):
        """The absolute value of a negative cell is positive."""
        machine = Machine()
        machine.run(encode_program(parse_source(
            "LOAD -23\nSTORE 100\nABS 100\nSTORE 101"
        )))
        self.assertEqual(machine.read(100), -23)
        self.assertEqual(machine.read(101), 23)

    def test_zero(self):
        """The absolute value of zero remains zero."""
        machine = Machine()
        machine.run(encode_program(parse_source(
            "LOAD 0\nSTORE 100\nABS 100"
        )))
        self.assertEqual(machine.accumulator, 0)

    def test_positive(self):
        """The absolute value of a positive cell is unchanged."""
        machine = Machine()
        machine.run(encode_program(parse_source(
            "LOAD 17\nSTORE 100\nABS 100"
        )))
        self.assertEqual(machine.accumulator, 17)

    def test_boundary_negative(self):
        """Absolute value handles the smallest signed LOAD value."""
        machine = Machine()
        machine.run(encode_program(parse_source(
            "LOAD -524288\nSTORE 100\nABS 100\nSTORE 101"
        )))
        self.assertEqual(machine.read(101), 524288)

    def test_does_not_modify_source(self):
        """ABS itself does not write back to memory."""
        machine = Machine()
        machine.run(encode_program(parse_source(
            "LOAD -8\nSTORE 100\nABS 100"
        )))
        self.assertEqual(machine.read(100), -8)
        self.assertEqual(machine.accumulator, 8)

    def test_demo_csv(self):
        """The staged demo saves results in memory for CSV verification."""
        machine = Machine()
        machine.run(encode_program(load_source("examples/abs_demo.asm")))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.csv"
            write_dump(machine, 450, 455, path)
            with path.open(encoding="utf-8", newline="") as file:
                values = [int(row["value"]) for row in csv.DictReader(file)]
        self.assertEqual(values, [-23, 23, 0, 0, 19, 19])
