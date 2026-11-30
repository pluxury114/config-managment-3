"""Stage two: compare machine bytes with the exact PDF examples."""

import tempfile
import unittest
from pathlib import Path

from src.assembler import parse_source
from src.cli import main
from src.isa import Instruction, encode_instruction, encode_program


REFERENCE = (
    ("LOAD", 914, bytes.fromhex("6E C9 01 00")),
    ("READ", None, bytes.fromhex("46")),
    ("STORE", 995, bytes.fromhex("FB F1 01 00")),
    ("ABS", 729, bytes.fromhex("D0 6C 01 00")),
)


class MachineCodeTests(unittest.TestCase):
    """Compare output to known canonical instruction bytes."""

    def test_reference_bytes(self):
        """All reference commands match the PDF byte by byte."""
        for name, operand, expected in REFERENCE:
            with self.subTest(instruction=name):
                self.assertEqual(
                    encode_instruction(Instruction(name, operand)), expected
                )

    def test_reference_program(self):
        """The entire sample is exactly thirteen bytes."""
        instructions = parse_source("LOAD 914\nREAD\nSTORE 995\nABS 729")
        expected = b"".join(item[2] for item in REFERENCE)
        self.assertEqual(encode_program(instructions), expected)
        self.assertEqual(len(expected), 13)

    def test_negative_literal_bits(self):
        """Signed 20-bit constants use two's complement."""
        self.assertEqual(encode_instruction(Instruction("LOAD", -1)),
                         bytes.fromhex("EE FF FF 07"))

    def test_first_and_last_address(self):
        """Address operands cover the full 22-bit field."""
        for address in (0, (1 << 22) - 1):
            with self.subTest(address=address):
                self.assertEqual(
                    len(encode_instruction(Instruction("STORE", address))), 4
                )

    def test_cli_creates_output_file(self):
        """The command-line interface saves the binary as specified."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "sample.bin"
            result = main(["assemble", "--input",
                           "examples/spec_commands.asm",
                           "--output", str(output), "--test"])
            self.assertEqual(result, 0)
            self.assertEqual(output.read_bytes(),
                             b"".join(item[2] for item in REFERENCE))

    def test_bad_source_does_not_write(self):
        """Parsing errors do not produce a partial machine program."""
        with tempfile.TemporaryDirectory() as directory:
            src = Path(directory) / "broken.asm"
            output = Path(directory) / "broken.bin"
            src.write_text("LOAD 10\nBAD 3", encoding="utf-8")
            result = main(["assemble", "-i", str(src), "-o", str(output)])
            self.assertEqual(result, 1)
            self.assertFalse(output.exists())
