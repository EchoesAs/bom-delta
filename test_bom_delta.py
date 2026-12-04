import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from bom_delta import compare, read_bom


def parse(text):
    return read_bom(io.StringIO(text), "sample", "part", "qty", ",")


def cli(*args):
    return subprocess.run([sys.executable, str(Path(__file__).with_name("bom_delta.py")), *args],
                          capture_output=True, text=True)


class BomTests(unittest.TestCase):
    def test_split_rows_and_reordering_are_equivalent(self):
        old = parse('part,qty\n"R,1",.1\nBRK,1\n"R,1",.20\n')
        new = parse('part,qty\nBRK,1.0\n"R,1",0.30\n')
        self.assertEqual(compare(old, new), [])

    def test_zero_presence_and_signed_quantity_differences(self):
        old = parse("part,qty\nZ,0\nA,0.75\n")
        new = parse("part,qty\nA,.5\nB,0\n")
        changes = compare(old, new)
        self.assertEqual([c["part"] for c in changes], ["A", "B", "Z"])
        self.assertEqual([c["delta"] for c in changes], ["-0.25", "0", "0"])
        self.assertIsNone(changes[1]["old"])
        self.assertEqual(changes[2]["old"], "0")

    def test_precision_beyond_28_digits(self):
        fraction = "0." + "1" * 40
        new = parse(f"part,qty\nX,{fraction}\nX,2\n")
        self.assertEqual(compare({}, new)[0]["new"], "2." + "1" * 40)

    def test_part_numbers_stay_text(self):
        old = parse("part,qty\n001,2\n1,3\n   \n")
        self.assertEqual(set(old), {"001", "1"})

    def test_rejects_ambiguous_headers_rows_and_quantities(self):
        cases = ["part,part,qty\n", "id,qty\n", "part,qty\n,1\n",
                 "part,qty\nP,2,extra\n", 'part,qty\n"unterminated,4',
                 "part,qty\nX,-1\n", "part,qty\nX,NaN\n", "part,qty\nX,1e2\n"]
        for value in cases:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse(value)

    def test_cli_real_encoded_files_and_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp, "a.csv")
            second = Path(tmp, "b.csv")
            for encoding in ("utf-8-sig", "gb18030"):
                with self.subTest(encoding=encoding):
                    first.write_text("料号;数量\n螺钉;2\n", encoding=encoding)
                    second.write_text("料号;数量\n螺钉;3\n", encoding=encoding)
                    flags = ["--part-column", "料号", "--qty-column", "数量", "--delimiter",
                             "semicolon", "--encoding", encoding, "--check", "--json"]
                    changed = cli(first, second, *flags)
                    self.assertEqual(changed.returncode, 1, changed.stderr)
                    self.assertEqual(json.loads(changed.stdout)[0]["part"], "螺钉")
                    same = cli(first, first, *flags)
                    self.assertEqual((same.returncode, json.loads(same.stdout)), (0, []))

    def test_cli_demo_and_bad_invocation(self):
        demo = cli("--demo", "--json")
        self.assertEqual(demo.returncode, 0, demo.stderr)
        self.assertEqual([c["status"] for c in json.loads(demo.stdout)], ["changed", "added", "removed"])
        self.assertEqual(cli("--demo", "unexpected.csv").returncode, 2)


if __name__ == "__main__":
    unittest.main()
