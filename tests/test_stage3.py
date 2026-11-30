"""Stage three: execute machine code and dump separate data memory."""

import csv
import tempfile
import unittest
from pathlib import Path

from src.assembler import load_source, parse_source
from src.cli import main
from src.isa import decode_one, decode_program, encode_program
from src.machine import Machine, write_dump


class InterpreterTests(unittest.TestCase):
    """Check the accumulator, data memory, and instruction decoder."""

    def test_round_trip_reference(self):
        """The decoder recovers the original four instruction fields."""
        instructions = load_source("examples/spec_commands.asm")
        self.assertEqual(decode_program(encode_program(instructions)),
                         instructions)

    def test_signed_load_roundtrip(self):
        """Negative constants survive machine-code encoding."""
        instructions = parse_source("LOAD -7\nSTORE 100\nLOAD -524288")
        self.assertEqual(decode_program(encode_program(instructions)),
                         instructions)

    def test_copy_array(self):
        """READ and STORE copy an initialized array correctly."""
        instructions = load_source("examples/copy_array.asm")
        machine = Machine()
        machine.run(encode_program(instructions))
        self.assertEqual([machine.read(200 + i) for i in range(5)],
                         [-12, 9, 0, -7, 23])
        self.assertEqual([machine.read(100 + i) for i in range(5)],
                         [-12, 9, 0, -7, 23])

    def test_read_indirect(self):
        """READ uses the accumulator as the data-memory address."""
        machine = Machine()
        machine.write(91, -11)
        machine.run(encode_program(parse_source("LOAD 91\nREAD")))
        self.assertEqual(machine.accumulator, -11)

    def test_uninitialized_cells(self):
        """Memory cells default to zero."""
        self.assertEqual(Machine().read(123), 0)

    def test_code_is_not_data(self):
        """Program bytes do not populate the data-memory dictionary."""
        machine = Machine()
        machine.run(encode_program(parse_source("LOAD 70\nREAD")))
        self.assertEqual(machine.accumulator, 0)

    def test_truncated_binary(self):
        """An incomplete four-byte command is rejected."""
        with self.assertRaisesRegex(ValueError, "Обрезанная"):
            decode_one(bytes.fromhex("6E C9 01"), 0)

    def test_invalid_opcode(self):
        """Unknown seven-bit opcodes do not execute."""
        with self.assertRaisesRegex(ValueError, "Неизвестный"):
            Machine().run(bytes.fromhex("00"))

    def test_padding_bits(self):
        """Unexpected nonzero padding is rejected."""
        with self.assertRaisesRegex(ValueError, "старшие биты"):
            Machine().run(bytes.fromhex("6E C9 01 F0"))

    def test_out_of_range_address(self):
        """Accumulators containing negative addresses cannot read memory."""
        machine = Machine()
        with self.assertRaisesRegex(ValueError, "адрес"):
            machine.run(encode_program(parse_source("LOAD -1\nREAD")))

    def test_csv_dump(self):
        """CSV includes zeros and uses inclusive address boundaries."""
        machine = Machine()
        machine.write(101, -8)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dump.csv"
            write_dump(machine, 100, 102, path)
            with path.open(encoding="utf-8", newline="") as source:
                records = list(csv.DictReader(source))
        self.assertEqual(records,
                         [{"address": "100", "value": "0"},
                          {"address": "101", "value": "-8"},
                          {"address": "102", "value": "0"}])

    def test_invalid_dump_range(self):
        """Backwards or excessively large ranges are not written."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dump.csv"
            with self.assertRaises(ValueError):
                write_dump(Machine(), 400, 300, path)
            self.assertFalse(path.exists())

    def test_binary_cli_end_to_end(self):
        """Run a program from disk and verify the resulting CSV."""
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "copy.bin"
            dump = Path(directory) / "copy.csv"
            binary.write_bytes(encode_program(
                load_source("examples/copy_array.asm")))
            result = main(["run", "-i", str(binary), "-d", str(dump),
                           "--start", "200", "--end", "204"])
            self.assertEqual(result, 0)
            with dump.open(encoding="utf-8", newline="") as output:
                records = list(csv.DictReader(output))
            self.assertEqual([int(item["value"]) for item in records],
                             [-12, 9, 0, -7, 23])
