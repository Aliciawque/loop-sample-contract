import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "loop_sample_contract.py"
EXAMPLE = ROOT / "examples"
EX = json.loads((EXAMPLE / "witness.json").read_text())["samples"]

def command(witness, delivery, *opts):
    p = subprocess.run([sys.executable, "-B", str(SOURCE), str(witness), str(delivery),
                        "--position-tolerance", "0", "--velocity-tolerance", "0", *opts],
                        capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout) if p.stdout else None

def rows(values):
    return [[i+1, x, 0, 0] for i, x in enumerate(values)]

class TestContract(unittest.TestCase):
    def check_files(self, witness, delivery, *opts):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ("w.json", "d.json")]
            for path, sample in zip(paths, (witness, delivery)):
                path.write_text(json.dumps({"samples": sample}), encoding="utf-8")
            return command(*paths, *opts)

    def test_example(self):
        rc, report = command(EXAMPLE / "witness.json", EXAMPLE / "delivery.json")
        self.assertEqual(rc, 0)
        self.assertEqual((report["incoming_velocity"], report["outgoing_velocity"]), ([2,0,0],[2,0,0]))

    def test_stationary_delivery_valid_only_half_open(self):
        witness = rows([0]*6)
        self.assertEqual(self.check_files(witness, witness[:-1])[0], 0)
        rc, report = self.check_files(witness, witness)
        self.assertEqual((rc, report["closure_frame_delivered"], report["unexpected_frames"]), (1,True,[6]))

    def test_correct_position_but_reverse_velocity(self):
        witness = rows([0,2,4,4,2,0])
        rc, report = self.check_files(witness, witness[:-1])
        self.assertEqual((rc, report["closure_pass"], report["velocity_gap_per_frame"], report["delivery_pass"]), (1,True,4,True))

    def test_velocity_pass_but_repositioned(self):
        witness = rows([0,2,4,6,8,10])
        rc, report = self.check_files(witness, witness[:-1])
        self.assertEqual((rc, report["closure_gap"], report["velocity_pass"], report["delivery_pass"]), (1,10,True,True))

    def test_changed_delivery(self):
        out = [r[:] for r in EX[:-1]]
        out[2][2] = .25
        rc, report = self.check_files(EX, out)
        self.assertEqual((rc, report["closure_pass"], report["velocity_pass"], report["mismatching_frames"]), (1,True,True,[3]))
        self.assertEqual(self.check_files(EX, out, "--delivery-tolerance", ".25")[0], 0)

    def test_omitted_edge(self):
        rc, report = self.check_files(EX, EX[1:-1])
        self.assertEqual((rc, report["missing_frames"]), (1,[1]))

    def test_invalid_nonconsecutive_or_nonfinite(self):
        for bad in (EX[:1]+EX[2:], rows([0,float("nan"),0,0]), rows([0,True,0,0])):
            with self.subTest(bad=bad):
                self.assertEqual(self.check_files(bad, EX[:-1])[0], 2)

    def test_invalid_tolerance(self):
        self.assertEqual(command(EXAMPLE / "witness.json", EXAMPLE / "delivery.json", "--velocity-tolerance", "inf")[0], 2)
