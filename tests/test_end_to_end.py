
import csv
import re
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path


class TestEndToEnd(unittest.TestCase):
    """End-to-end verification of the AFRM application."""

    @classmethod
    def setUpClass(cls):
        cls.project_root = Path(__file__).resolve().parent.parent

        cls.execution = subprocess.run(
            [sys.executable, str(cls.project_root / "main.py")],
            cwd=cls.project_root,
            capture_output=True,
            text=True,
            check=True,
            timeout=30
        )

        cls.output = cls.execution.stdout

        with (
            cls.project_root / "data" / "simulated_flights.csv"
        ).open(encoding="utf-8-sig", newline="") as file:
            cls.records = list(csv.DictReader(file))

        pattern = (
            r"Flight: ([^\n]+)\n"
            r"Fuel consumed: ([-\d.]+) kg\n"
            r"Remaining fuel: ([-\d.]+) kg\n"
            r"Total endurance: ([-\d.]+) hours\n"
            r"Theoretical range: ([-\d.]+) km\n"
            r"Fuel status: (NORMAL|CAUTION|CRITICAL)"
        )

        cls.results = re.findall(pattern, cls.output)

    def test_TC034_complete_application_workflow(self):
        self.assertEqual(self.execution.returncode, 0)
        self.assertEqual(len(self.records), 100)
        self.assertEqual(len(self.results), len(self.records))

        for record, result in zip(self.records, self.results):
            with self.subTest(flight=record["flight_id"]):
                initial = float(record["initial_fuel"])
                burn = float(record["burn_rate"])
                duration = float(record["flight_duration"])
                speed = float(record["ground_speed"])
                reserve = float(record["reserve_fuel"])

                # Independent reference calculations
                expected_used = burn * duration
                expected_remaining = initial - expected_used
                expected_endurance = initial / burn
                expected_range = expected_endurance * speed

                if expected_remaining < 0 or expected_remaining < reserve:
                    expected_status = "CRITICAL"
                elif expected_remaining <= reserve * 1.2:
                    expected_status = "CAUTION"
                else:
                    expected_status = "NORMAL"

                self.assertEqual(result[0], record["flight_id"])

                self.assertAlmostEqual(
                    float(result[1]), expected_used, delta=0.005001
                )
                self.assertAlmostEqual(
                    float(result[2]), expected_remaining, delta=0.005001
                )
                self.assertAlmostEqual(
                    float(result[3]), expected_endurance, delta=0.005001
                )
                self.assertAlmostEqual(
                    float(result[4]), expected_range, delta=0.005001
                )

                self.assertEqual(result[5], expected_status)

        print(
            f"\nTC-034: Verified {len(self.results)} flight records "
            "against independent reference calculations."
        )

    def test_TC035_flight_summary_accuracy(self):
        actual_counts = Counter(
            result[5] for result in self.results
        )

        summary = re.search(
            r"Total flights: (\d+)\n"
            r"Normal: (\d+)\n"
            r"Caution: (\d+)\n"
            r"Critical: (\d+)",
            self.output
        )

        self.assertIsNotNone(summary)

        total, normal, caution, critical = map(
            int, summary.groups()
        )

        self.assertEqual(total, len(self.records))
        self.assertEqual(total, len(self.results))
        self.assertEqual(normal, actual_counts["NORMAL"])
        self.assertEqual(caution, actual_counts["CAUTION"])
        self.assertEqual(critical, actual_counts["CRITICAL"])
        self.assertEqual(normal + caution + critical, total)

        print(
            f"\nTC-035: Total={total}; Normal={normal}; "
            f"Caution={caution}; Critical={critical}"
        )


if __name__ == "__main__":
    unittest.main()
