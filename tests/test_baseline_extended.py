import math
import unittest

from afrm.fuel_model import FlightData, calculate_fuel
from afrm.fuel_status import assess_fuel_status


class TestBaselineExtended(unittest.TestCase):
    """Additional verification of the controlled AFRM baseline."""

    def setUp(self):
        self.flight = FlightData(
            flight_id="TEST001",
            initial_fuel=5000,
            burn_rate=800,
            flight_duration=3,
            ground_speed=750,
            reserve_fuel=1000
        )

    # Fuel reserve classification boundaries

    def test_TC006_above_caution_threshold(self):
        self.flight.initial_fuel = 3601
        self.assertEqual(
            assess_fuel_status(self.flight), "NORMAL"
        )

    def test_TC008_below_caution_threshold(self):
        self.flight.initial_fuel = 3599
        self.assertEqual(
            assess_fuel_status(self.flight), "CAUTION"
        )

    def test_TC009_above_reserve_threshold(self):
        self.flight.initial_fuel = 3401
        self.assertEqual(
            assess_fuel_status(self.flight), "CAUTION"
        )

    def test_TC011_below_reserve_threshold(self):
        self.flight.initial_fuel = 3399
        self.assertEqual(
            assess_fuel_status(self.flight), "CRITICAL"
        )

    # Fuel calculation boundaries

    def test_TC012_fuel_deficit(self):
        self.flight.initial_fuel = 2000
        _, remaining = calculate_fuel(self.flight)

        self.assertAlmostEqual(remaining, -400)
        self.assertEqual(
            assess_fuel_status(self.flight), "CRITICAL"
        )

    def test_TC013_zero_duration(self):
        self.flight.flight_duration = 0
        used, remaining = calculate_fuel(self.flight)

        self.assertAlmostEqual(used, 0)
        self.assertAlmostEqual(remaining, 5000)

    # Input validation and robustness

    def test_TC017_negative_burn_rate(self):
        self.flight.burn_rate = -1

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC020_negative_reserve_fuel(self):
        self.flight.reserve_fuel = -1

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC022_infinite_burn_rate(self):
        self.flight.burn_rate = float("inf")

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC023_invalid_numeric_type(self):
        self.flight.initial_fuel = "invalid"

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC024_boolean_input(self):
        self.flight.initial_fuel = True

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC025_empty_flight_identifier(self):
        self.flight.flight_id = ""

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC026_missing_flight_identifier(self):
        self.flight.flight_id = None

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC027_numerical_overflow(self):
        self.flight.burn_rate = 1e308
        self.flight.flight_duration = 10

        try:
            used, remaining = calculate_fuel(self.flight)
        except (ValueError, OverflowError):
            return

        self.assertTrue(
            math.isfinite(used) and math.isfinite(remaining),
            "Fuel calculation produced non-finite results"
        )

    # Additional verification following test plan reconciliation

    def test_reserve_boundary_fuel_values(self):
        cases = [
            ("TC-006", 3601, 1201, "NORMAL"),
            ("TC-007", 3600, 1200, "CAUTION"),
            ("TC-008", 3599, 1199, "CAUTION"),
            ("TC-009", 3401, 1001, "CAUTION"),
            ("TC-010", 3400, 1000, "CAUTION"),
            ("TC-011", 3399, 999, "CRITICAL")
        ]

        for test_id, initial, expected, status in cases:
            with self.subTest(test_case=test_id):
                self.flight.initial_fuel = initial
                _, remaining = calculate_fuel(self.flight)

                self.assertAlmostEqual(remaining, expected)
                self.assertEqual(
                    assess_fuel_status(self.flight), status
                )

    def test_TC015_negative_initial_fuel_boundary(self):
        self.flight.initial_fuel = -1

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)

    def test_TC018_negative_duration_boundary(self):
        self.flight.flight_duration = -1

        with self.assertRaises(ValueError):
            calculate_fuel(self.flight)


if __name__ == "__main__":
    unittest.main()