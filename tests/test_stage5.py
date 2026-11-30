"""Stage five: three ten-cell ABS vector examples and CSV results."""

import csv
import tempfile
import unittest
from pathlib import Path

from src.assembler import load_source
from src.cli import main
from src.isa import decode_program, encode_program
from src.machine import Machine


EXAMPLES = {
    "temperature": (100, [-12, 0, 7, -19, 22, -1, -500, 42, 3, -9]),
    "signal": (300, [-1, -2, -3, -5, -8, 13, 21, -34, 55, -89]),
    "measurements": (
        500, [524287, -524288, 0, -100000, 9999, -9999,
              2, -2, 150000, -250000]
    ),
}


class VectorTests(unittest.TestCase):
    """Validate the actual machine-code result and exported dumps."""

    def test_all_vectors(self):
        """Each of the three programs updates its original ten cells."""
        for name, (base, source) in EXAMPLES.items():
            with self.subTest(name=name):
                program = encode_program(load_source(
                    f"examples/{name}.asm"))
                machine = Machine()
                machine.run(program)
                actual = [machine.read(base + index)
                          for index in range(len(source))]
                self.assertEqual(actual, list(map(abs, source)))
                self.assertEqual(machine.executed, 40)

    def test_dumps_from_cli(self):
        """CSV outputs contain the exact expected values for every case."""
        with tempfile.TemporaryDirectory() as directory:
            for name, (base, values) in EXAMPLES.items():
                with self.subTest(name=name):
                    binary = Path(directory) / f"{name}.bin"
                    csv_path = Path(directory) / f"{name}.csv"
                    arguments = ["assemble", "-i",
                                 f"examples/{name}.asm",
                                 "-o", str(binary)]
                    self.assertEqual(main(arguments), 0)
                    self.assertEqual(main([
                        "run", "-i", str(binary), "-d", str(csv_path),
                        "--start", str(base),
                        "--end", str(base + len(values) - 1)
                    ]), 0)
                    with csv_path.open(encoding="utf-8", newline="") as fp:
                        rows = list(csv.DictReader(fp))
                    actual = [int(row["value"]) for row in rows]
                    addresses = [int(row["address"]) for row in rows]
                    self.assertEqual(actual, list(map(abs, values)))
                    self.assertEqual(addresses,
                                     list(range(base, base + len(values))))

    def test_binary_really_uses_abs(self):
        """The source and machine code each contain ten ABS operations."""
        for name in EXAMPLES:
            with self.subTest(name=name):
                original = load_source(f"examples/{name}.asm")
                decoded = decode_program(encode_program(original))
                self.assertEqual(original, decoded)
                self.assertEqual(
                    sum(item.name == "ABS" for item in decoded), 10
                )

    def test_full_value_range(self):
        """The widest negative signed literal becomes a positive magnitude."""
        machine = Machine()
        machine.run(encode_program(load_source(
            "examples/measurements.asm")))
        self.assertEqual(machine.read(500), 524287)
        self.assertEqual(machine.read(501), 524288)

    def test_no_extra_memory_cells(self):
        """Vector examples never write outside their intended ten cells."""
        for name, (base, unused) in EXAMPLES.items():
            with self.subTest(name=name):
                machine = Machine()
                machine.run(encode_program(load_source(
                    f"examples/{name}.asm")))
                self.assertEqual(set(machine.memory), set(range(base,
                                                                 base + 10)))
