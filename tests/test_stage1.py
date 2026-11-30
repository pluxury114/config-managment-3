"""Stage one: assembly parsing and reference instruction fields."""

import unittest

from src.assembler import format_ir, parse_source
from src.isa import Instruction


class ParserTests(unittest.TestCase):
    """Check the human-readable instruction format."""

    def test_reference_fields(self):
        """All four reference instructions have the specified fields."""
        source = "LOAD 914\nREAD\nSTORE 995\nABS 729"
        instructions = parse_source(source)
        self.assertEqual(
            [format_ir(item) for item in instructions],
            ["LOAD: A=110, B=914", "READ: A=70",
             "STORE: A=123, B=995", "ABS: A=80, B=729"],
        )

    def test_comments_and_empty_lines(self):
        """Blank lines and inline comments do not create commands."""
        self.assertEqual(parse_source("# x\nLOAD 2 # note\n"),
                         [Instruction("LOAD", 2)])

    def test_signed_load(self):
        """Negative literals fit signed 20-bit load operands."""
        self.assertEqual(parse_source("LOAD -15"),
                         [Instruction("LOAD", -15)])

    def test_bad_mnemonic(self):
        """Unknown mnemonic is reported with line number."""
        with self.assertRaisesRegex(ValueError, "Строка 2"):
            parse_source("LOAD 4\nGOTO 2")

    def test_invalid_argument(self):
        """Noninteger operands are not accepted."""
        with self.assertRaises(ValueError):
            parse_source("STORE xyz")

    def test_extra_argument(self):
        """READ requires exactly zero operands."""
        with self.assertRaises(ValueError):
            parse_source("READ 4")

    def test_overflow(self):
        """Operands outside the instruction bit fields fail."""
        with self.assertRaises(ValueError):
            parse_source("LOAD 524288")
        with self.assertRaises(ValueError):
            parse_source("STORE 4194304")

    def test_load_boundary(self):
        """The signed load field accepts both boundary values."""
        values = parse_source("LOAD -524288\nLOAD 524287")
        self.assertEqual([item.operand for item in values],
                         [-524288, 524287])
