import csv
import tempfile
import unittest
from pathlib import Path

from afrm.csv_handler import load_flights


class TestCSVIntegration(unittest.TestCase):
    """Integration testing of AFRM CSV data processing."""

    def setUp(self):
        self.temp_folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_folder.cleanup)
        self.folder = Path(self.temp_folder.name)

        self.columns = [
            "flight_id",
            "initial_fuel",
            "burn_rate",
            "flight_duration",
            "ground_speed",
            "reserve_fuel"
        ]

    def create_csv(self, columns, rows):
        file_path = self.folder / "test_flights.csv"

        with file_path.open(
            "w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.writer(file)
            writer.writerow(columns)
            writer.writerows(rows)

        return file_path

    def test_TC028_valid_dataset(self):
        data_file = (
            Path(__file__).resolve().parent.parent
            / "data"
            / "simulated_flights.csv"
        )

        flights = load_flights(data_file)
        self.assertEqual(len(flights), 100)

        for flight in flights:
            flight.validate()

    def test_TC029_missing_required_column(self):
        columns = [
            column for column in self.columns
            if column != "burn_rate"
        ]

        file_path = self.create_csv(
            columns,
            [["TEST001", 5000, 3, 750, 1000]]
        )

        with self.assertRaises(ValueError) as context:
            load_flights(file_path)

        self.assertIn("burn_rate", str(context.exception))

    def test_TC030_malformed_numeric_data(self):
        file_path = self.create_csv(
            self.columns,
            [["TEST001", "invalid", 800, 3, 750, 1000]]
        )

        with self.assertRaises(ValueError) as context:
            load_flights(file_path)

        self.assertIn(
            "row", str(context.exception).lower()
        )

    def test_TC031_missing_csv_file(self):
        file_path = self.folder / "missing.csv"

        with self.assertRaises(FileNotFoundError):
            load_flights(file_path)

    def test_TC032_empty_dataset(self):
        file_path = self.create_csv(self.columns, [])

        flights = load_flights(file_path)
        self.assertEqual(len(flights), 0)

    def test_TC033_duplicate_identifiers(self):
        file_path = self.create_csv(
            self.columns,
            [
                ["TEST001", 5000, 800, 3, 750, 1000],
                ["TEST001", 6000, 900, 3, 750, 1000]
            ]
        )

        try:
            flights = load_flights(file_path)
        except ValueError as error:
            print(
                f"\nTC-033: Duplicate records rejected: {error}"
            )
            return

        identifiers = [
            flight.flight_id for flight in flights
        ]

        duplicates = len(identifiers) - len(set(identifiers))

        print(
            f"\nTC-033: Records loaded = {len(flights)}; "
            f"Duplicate identifiers = {duplicates}"
        )


if __name__ == "__main__":
    unittest.main()