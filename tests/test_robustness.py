"""Independent boundary and negative-path checks for the final VM."""

import csv
import random
import tempfile
import unittest
from pathlib import Path

from src.assembler import parse_source
from src.cli import main
from src.isa import (Instruction, MAX_ADDRESS, SPECS, decode_program,
                     encode_instruction, encode_program)
from src.machine import Machine, write_dump


class BoundaryTests(unittest.TestCase):
    """Exercise bit packing, signed values, and failure reporting."""

    def test_random_roundtrip(self):
        """Hundreds of random instructions survive encode/decode."""
        rng = random.Random(8)
        values = []
        for unused in range(400):
            name = rng.choice(tuple(SPECS))
            if name == "LOAD":
                operand = rng.randint(-524288, 524287)
            elif name == "READ":
                operand = None
            else:
                operand = rng.randint(0, MAX_ADDRESS)
            values.append(Instruction(name, operand))
        self.assertEqual(decode_program(encode_program(values)), values)

    def test_random_packing_independent_oracle(self):
        """Fields match direct bit-shift calculations."""
        rng = random.Random(98)
        for unused in range(250):
            name = rng.choice(("LOAD", "STORE", "ABS"))
            spec = SPECS[name]
            value = rng.randint(0, (1 << (spec.operand_bits - 1)) - 1)
            expected_word = spec.opcode + (value << 7)
            expected = bytes((expected_word >> (8 * i)) & 255
                             for i in range(spec.size))
            self.assertEqual(
                encode_instruction(Instruction(name, value)), expected
            )

    def test_literal_hex(self):
        """The assembler accepts decimal and hexadecimal integers."""
        items = parse_source("load 0xA\nSTORE 0x64\nREAD")
        self.assertEqual(items, [Instruction("LOAD", 10),
                                 Instruction("STORE", 100),
                                 Instruction("READ")])

    def test_empty_program(self):
        """An empty program has no instructions and no memory changes."""
        machine = Machine()
        self.assertEqual(machine.run(b""), 0)
        self.assertFalse(machine.memory)

    def test_short_read_rejected(self):
        """Extra data bits on a one-byte command are not silently ignored."""
        with self.assertRaises(ValueError):
            Machine().run(bytes.fromhex("C6"))

    def test_illegal_store_address(self):
        """A non-representable address cannot be stored by the encoder."""
        with self.assertRaises(ValueError):
            encode_instruction(Instruction("STORE", MAX_ADDRESS + 1))

    def test_negative_address(self):
        """Negative memory addresses are forbidden for direct commands."""
        with self.assertRaises(ValueError):
            parse_source("ABS -1")

    def test_dump_range_past_memory(self):
        """CSV ranges may not extend outside the 22-bit address space."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.csv"
            with self.assertRaises(ValueError):
                write_dump(Machine(), MAX_ADDRESS, MAX_ADDRESS + 1, path)
            self.assertFalse(path.exists())

    def test_dump_excessive_range(self):
        """Unbounded dump requests are refused before writing a file."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "large.csv"
            with self.assertRaises(ValueError):
                write_dump(Machine(), 0, 100000, path)
            self.assertFalse(path.exists())

    def test_cli_nonexistent_input(self):
        """The CLI reports missing files with a nonzero exit code."""
        with tempfile.TemporaryDirectory() as folder:
            result = main(["run", "-i", str(Path(folder) / "missing.bin"),
                           "-d", str(Path(folder) / "out.csv"),
                           "--start", "0", "--end", "1"])
        self.assertEqual(result, 1)

    def test_cli_bad_bin_no_dump(self):
        """An invalid program does not produce an output CSV."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.bin"
            dump = Path(folder) / "out.csv"
            path.write_bytes(bytes.fromhex("00"))
            result = main(["run", "-i", str(path), "-d", str(dump),
                           "--start", "0", "--end", "1"])
            self.assertEqual(result, 1)
            self.assertFalse(dump.exists())

    def test_cli_path_containing_spaces(self):
        """The parser and encoder work with spaces in Windows-style paths."""
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder) / "a space"
            directory.mkdir()
            source = directory / "code file.asm"
            target = directory / "output file.bin"
            source.write_text("LOAD -19\nSTORE 111", encoding="utf-8")
            result = main(["assemble", "-i", str(source),
                           "-o", str(target)])
            self.assertEqual(result, 0)
            self.assertEqual(decode_program(target.read_bytes()),
                             [Instruction("LOAD", -19),
                              Instruction("STORE", 111)])

    def test_sparse_memory_large_address(self):
        """High valid addresses do not allocate an enormous dense array."""
        machine = Machine()
        machine.write(MAX_ADDRESS, -44)
        self.assertEqual(machine.read(MAX_ADDRESS), -44)
        self.assertEqual(len(machine.memory), 1)

    def test_csv_one_cell(self):
        """A range with identical endpoints includes one data record."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "single.csv"
            write_dump(Machine(), 1, 1, path)
            with path.open(encoding="utf-8", newline="") as source:
                records = list(csv.DictReader(source))
            self.assertEqual(records, [{"address": "1", "value": "0"}])
