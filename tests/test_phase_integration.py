
import csv
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from afrm.csv_handler import load_flights
from afrm.fuel_model import calculate_fuel
from afrm.fuel_status import assess_fuel_status


ROOT = Path(__file__).resolve().parents[1]
PHASE_DATA = ROOT / "data" / "phase_flights.csv"

HEADERS = [
    "flight_id",
    "initial_fuel",
    "burn_rate",
    "flight_duration",
    "ground_speed",
    "reserve_fuel",
    "phase_2_burn_rate",
    "phase_2_duration"
]

EXPECTED = {
    "SC-001": (2400, 2600, 6.25, 4687.5, "NORMAL"),
    "SC-002": (2800, 2200, 75 / 14, 28125 / 7, "NORMAL"),
    "SC-003": (2000, 3000, 7.5, 5625, "NORMAL"),
    "SC-004": (3200, 1800, 4.6875, 3515.625, "NORMAL"),
    "SC-005": (4000, 1000, 3.75, 2812.5, "CAUTION"),
    "SC-006": (4200, 800, 25 / 7, 18750 / 7, "CRITICAL"),
    "SC-007": (5400, -400, 25 / 9, 6250 / 3, "CRITICAL"),
    "LEGACY-001": (2400, 2600, 6.25, 4687.5, "NORMAL")
}


class TestPhaseIntegration(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        self.temp_path = (
            Path(self.temp_directory.name) / "test_flights.csv"
        )

        self.valid_row = [
            "TEST001", 5000, 1600, 3, 750, 1000, 1200, 2
        ]

    def write_csv(self, headers, rows):
        """Create an isolated CSV input for integration testing."""

        with self.temp_path.open(
            "w", newline="", encoding="utf-8"
        ) as file:

            writer = csv.writer(file)
            writer.writerow(headers)
            writer.writerows(rows)

        return self.temp_path

    def run_application(self, path):
        """Execute the application using the active Python interpreter."""

        return subprocess.run(
            [
                sys.executable,
                str(ROOT / "main.py"),
                "--data",
                str(path)
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30
        )

    def test_CT020_valid_phase_dataset(self):
        flights = load_flights(PHASE_DATA)

        self.assertEqual(len(flights), 8)

        self.assertEqual(
            {flight.flight_id for flight in flights},
            set(EXPECTED)
        )

        for flight in flights:

            with self.subTest(flight=flight.flight_id):

                used, remaining = calculate_fuel(flight)
                expected = EXPECTED[flight.flight_id]

                self.assertAlmostEqual(
                    used, expected[0], delta=0.000001
                )

                self.assertAlmostEqual(
                    remaining, expected[1], delta=0.000001
                )

                self.assertEqual(
                    assess_fuel_status(flight),
                    expected[4]
                )

    def test_CT021_mixed_dataset_compatibility(self):
        flights = load_flights(PHASE_DATA)

        phase_flights = [
            flight for flight in flights
            if flight.phase_2_burn_rate is not None
        ]

        legacy_flights = [
            flight for flight in flights
            if flight.phase_2_burn_rate is None
        ]

        self.assertEqual(len(phase_flights), 7)
        self.assertEqual(len(legacy_flights), 1)

        legacy = legacy_flights[0]

        self.assertEqual(legacy.flight_id, "LEGACY-001")
        self.assertIsNone(legacy.phase_2_duration)
        self.assertEqual(calculate_fuel(legacy), (2400, 2600))

    def test_CT022_incomplete_phase_columns(self):
        for missing_column in (
            "phase_2_burn_rate",
            "phase_2_duration"
        ):

            with self.subTest(column=missing_column):

                index = HEADERS.index(missing_column)

                headers = HEADERS.copy()
                row = self.valid_row.copy()

                headers.pop(index)
                row.pop(index)

                path = self.write_csv(headers, [row])

                with self.assertRaises(ValueError) as context:
                    load_flights(path)

                self.assertIn(
                    missing_column, str(context.exception)
                )

    def test_CT023_incomplete_phase_values(self):
        for index in (6, 7):

            with self.subTest(column=HEADERS[index]):

                row = self.valid_row.copy()
                row[index] = ""

                path = self.write_csv(HEADERS, [row])

                with self.assertRaises(ValueError) as context:
                    load_flights(path)

                self.assertIn("row 2", str(context.exception))

    def test_CT024_invalid_phase_numeric_data(self):
        cases = [
            (6, "invalid"),
            (7, "invalid"),
            (6, "nan"),
            (7, "inf"),
            (6, 0),
            (6, -1),
            (7, -1),
            (7, 4)
        ]

        for index, value in cases:

            with self.subTest(
                column=HEADERS[index], value=value
            ):

                row = self.valid_row.copy()
                row[index] = value

                path = self.write_csv(HEADERS, [row])

                with self.assertRaises(ValueError) as context:
                    load_flights(path)

                self.assertIn("row 2", str(context.exception))

    def test_CT025_legacy_csv_without_phase_columns(self):
        path = self.write_csv(
            HEADERS[:6],
            [["LEGACY", 5000, 800, 3, 750, 1000]]
        )

        flights = load_flights(path)

        self.assertEqual(len(flights), 1)
        self.assertIsNone(flights[0].phase_2_burn_rate)
        self.assertIsNone(flights[0].phase_2_duration)

        self.assertEqual(
            calculate_fuel(flights[0]),
            (2400, 2600)
        )

    def test_CT026_phase_application_outputs(self):
        result = self.run_application(PHASE_DATA)

        self.assertEqual(
            result.returncode, 0, result.stdout + result.stderr
        )

        pattern = (
            r"Flight: ([^\n]+)\n"
            r"Fuel consumed: (-?[\d.]+) kg\n"
            r"Remaining fuel: (-?[\d.]+) kg\n"
            r"Total endurance: (-?[\d.]+) hours\n"
            r"Theoretical range: (-?[\d.]+) km\n"
            r"Fuel status: (NORMAL|CAUTION|CRITICAL)"
        )

        records = re.findall(pattern, result.stdout)

        self.assertEqual(len(records), 8)

        self.assertEqual(
            {record[0] for record in records},
            set(EXPECTED)
        )

        for record in records:

            flight_id = record[0]
            expected = EXPECTED[flight_id]

            with self.subTest(flight=flight_id):

                for actual, reference in zip(
                    record[1:5], expected[:4]
                ):

                    self.assertAlmostEqual(
                        float(actual),
                        reference,
                        delta=0.005001
                    )

                self.assertEqual(record[5], expected[4])

        print(
            "\nCT-026: Verified all eight flight records "
            "against independent reference values."
        )

    def test_CT027_phase_application_summary(self):
        result = self.run_application(PHASE_DATA)

        self.assertEqual(result.returncode, 0)

        summary = result.stdout.split(
            "========== FLIGHT SUMMARY =========="
        )[-1]

        self.assertIn("Total flights: 8", summary)
        self.assertIn("Normal: 5", summary)
        self.assertIn("Caution: 1", summary)
        self.assertIn("Critical: 2", summary)

        statuses = re.findall(
            r"Fuel status: (NORMAL|CAUTION|CRITICAL)",
            result.stdout
        )

        self.assertEqual(len(statuses), 8)
        self.assertEqual(statuses.count("NORMAL"), 5)
        self.assertEqual(statuses.count("CAUTION"), 1)
        self.assertEqual(statuses.count("CRITICAL"), 2)

        print(
            "\nCT-027: Total=8; Normal=5; "
            "Caution=1; Critical=2"
        )

    def test_CT028_application_invalid_input(self):
        row = self.valid_row.copy()
        row[7] = 4

        path = self.write_csv(HEADERS, [row])

        result = self.run_application(path)

        self.assertEqual(result.returncode, 1)

        self.assertIn(
            "Unable to load flight data",
            result.stdout
        )

        self.assertIn("row 2", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_CT029_application_numerical_overflow(self):
        row = self.valid_row.copy()
        row[6] = 1e308

        path = self.write_csv(HEADERS, [row])

        result = self.run_application(path)

        self.assertEqual(result.returncode, 1)

        self.assertIn(
            "Unable to process flight TEST001",
            result.stdout
        )

        self.assertIn("finite", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_CT030_application_missing_file(self):
        missing_file = (
            Path(self.temp_directory.name) / "missing.csv"
        )

        result = self.run_application(missing_file)

        self.assertEqual(result.returncode, 1)

        self.assertIn(
            "Unable to load flight data",
            result.stdout
        )

        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
