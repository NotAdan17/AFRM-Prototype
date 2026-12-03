
import unittest
from dataclasses import replace

from afrm.fuel_model import (
    FlightData,
    calculate_fuel,
    calculate_effective_burn_rate,
    calculate_endurance,
    calculate_range
)
from afrm.fuel_status import assess_fuel_status


class TestPhaseModel(unittest.TestCase):

    def setUp(self):
        self.flight = FlightData(
            flight_id="PHASE001",
            initial_fuel=5000,
            burn_rate=1600,
            flight_duration=3,
            ground_speed=750,
            reserve_fuel=1000,
            phase_2_burn_rate=1200,
            phase_2_duration=2
        )

    def test_CT001_phase_investigation_scenarios(self):
        """Confirm all seven original investigation scenarios."""

        scenarios = [
            ("SC-001", 800, 800, 2400, 2600, "NORMAL"),
            ("SC-002", 1200, 800, 2800, 2200, "NORMAL"),
            ("SC-003", 400, 800, 2000, 3000, "NORMAL"),
            ("SC-004", 800, 1200, 3200, 1800, "NORMAL"),
            ("SC-005", 1600, 1200, 4000, 1000, "CAUTION"),
            ("SC-006", 1800, 1200, 4200, 800, "CRITICAL"),
            ("SC-007", 3000, 1200, 5400, -400, "CRITICAL")
        ]

        for scenario in scenarios:

            scenario_id, rate_1, rate_2, expected_used, \
                expected_remaining, expected_status = scenario

            with self.subTest(scenario=scenario_id):

                flight = replace(
                    self.flight,
                    flight_id=scenario_id,
                    burn_rate=rate_1,
                    phase_2_burn_rate=rate_2
                )

                used, remaining = calculate_fuel(flight)
                status = assess_fuel_status(flight)

                self.assertAlmostEqual(
                    used, expected_used, delta=0.000001
                )

                self.assertAlmostEqual(
                    remaining, expected_remaining,
                    delta=0.000001
                )

                self.assertEqual(status, expected_status)

                print(
                    f"\n{scenario_id}: "
                    f"Used={used:.2f} kg; "
                    f"Remaining={remaining:.2f} kg; "
                    f"Status={status}"
                )

    def test_CT002_effective_burn_rate(self):
        self.assertAlmostEqual(
            calculate_effective_burn_rate(self.flight),
            4000 / 3,
            delta=0.000001
        )

    def test_CT003_phase_endurance(self):
        self.assertAlmostEqual(
            calculate_endurance(self.flight),
            3.75,
            delta=0.000001
        )

    def test_CT004_phase_range(self):
        self.assertAlmostEqual(
            calculate_range(self.flight),
            2812.5,
            delta=0.000001
        )

    def test_CT005_equal_rate_equivalence(self):
        """Equal phase rates must reproduce single-phase results."""

        phase_flight = replace(
            self.flight,
            burn_rate=800,
            phase_2_burn_rate=800
        )

        legacy_flight = replace(
            phase_flight,
            phase_2_burn_rate=None,
            phase_2_duration=None
        )

        self.assertEqual(
            calculate_fuel(phase_flight),
            calculate_fuel(legacy_flight)
        )

        self.assertAlmostEqual(
            calculate_endurance(phase_flight),
            calculate_endurance(legacy_flight),
            delta=0.000001
        )

        self.assertAlmostEqual(
            calculate_range(phase_flight),
            calculate_range(legacy_flight),
            delta=0.000001
        )

        self.assertEqual(
            assess_fuel_status(phase_flight),
            assess_fuel_status(legacy_flight)
        )

    def test_CT006_zero_second_phase_duration(self):
        flight = replace(
            self.flight,
            phase_2_duration=0
        )

        self.assertEqual(
            calculate_fuel(flight),
            (4800, 200)
        )

    def test_CT007_zero_first_phase_duration(self):
        flight = replace(
            self.flight,
            phase_2_duration=3
        )

        self.assertEqual(
            calculate_fuel(flight),
            (3600, 1400)
        )

    def test_CT008_zero_total_duration(self):
        flight = replace(
            self.flight,
            flight_duration=0,
            phase_2_duration=0
        )

        self.assertEqual(
            calculate_fuel(flight),
            (0, 5000)
        )

        self.assertEqual(
            calculate_effective_burn_rate(flight),
            1600
        )

        self.assertAlmostEqual(
            calculate_endurance(flight),
            3.125,
            delta=0.000001
        )

    def test_CT009_missing_second_phase_rate(self):
        flight = replace(
            self.flight,
            phase_2_burn_rate=None
        )

        with self.assertRaises(ValueError):
            calculate_fuel(flight)

    def test_CT010_missing_second_phase_duration(self):
        flight = replace(
            self.flight,
            phase_2_duration=None
        )

        with self.assertRaises(ValueError):
            calculate_fuel(flight)

    def test_CT011_non_positive_phase_rate(self):
        for rate in (0, -1):

            with self.subTest(rate=rate):

                flight = replace(
                    self.flight,
                    phase_2_burn_rate=rate
                )

                with self.assertRaises(ValueError):
                    calculate_fuel(flight)

    def test_CT012_negative_phase_duration(self):
        flight = replace(
            self.flight,
            phase_2_duration=-1
        )

        with self.assertRaises(ValueError):
            calculate_fuel(flight)

    def test_CT013_excessive_phase_duration(self):
        flight = replace(
            self.flight,
            phase_2_duration=3.000001
        )

        with self.assertRaises(ValueError):
            calculate_fuel(flight)

    def test_CT014_non_finite_phase_inputs(self):
        for value in (
            float("nan"),
            float("inf"),
            float("-inf")
        ):

            for parameter in (
                "phase_2_burn_rate",
                "phase_2_duration"
            ):

                with self.subTest(
                    parameter=parameter,
                    value=value
                ):

                    flight = replace(
                        self.flight,
                        **{parameter: value}
                    )

                    with self.assertRaises(ValueError):
                        calculate_fuel(flight)

    def test_CT015_invalid_phase_input_types(self):
        for value in ("invalid", True, False):

            for parameter in (
                "phase_2_burn_rate",
                "phase_2_duration"
            ):

                with self.subTest(
                    parameter=parameter,
                    value=value
                ):

                    flight = replace(
                        self.flight,
                        **{parameter: value}
                    )

                    with self.assertRaises(ValueError):
                        calculate_fuel(flight)

    def test_CT016_phase_numerical_overflow(self):
        flight = replace(
            self.flight,
            phase_2_burn_rate=1e308
        )

        with self.assertRaises((ValueError, OverflowError)):
            calculate_fuel(flight)

    def test_CT017_endurance_overflow(self):
        flight = replace(
            self.flight,
            initial_fuel=1e308,
            burn_rate=0.1,
            phase_2_burn_rate=None,
            phase_2_duration=None
        )

        with self.assertRaises((ValueError, OverflowError)):
            calculate_endurance(flight)

    def test_CT018_range_overflow(self):
        flight = replace(
            self.flight,
            ground_speed=1e308
        )

        with self.assertRaises((ValueError, OverflowError)):
            calculate_range(flight)

    def test_CT019_phase_reserve_boundaries(self):
        cases = [
            (5201, 1201, "NORMAL"),
            (5200, 1200, "CAUTION"),
            (5199, 1199, "CAUTION"),
            (5001, 1001, "CAUTION"),
            (5000, 1000, "CAUTION"),
            (4999, 999, "CRITICAL")
        ]

        for initial, expected_remaining, expected_status in cases:

            with self.subTest(initial_fuel=initial):

                flight = replace(
                    self.flight,
                    initial_fuel=initial
                )

                _, remaining = calculate_fuel(flight)

                self.assertAlmostEqual(
                    remaining,
                    expected_remaining,
                    delta=0.000001
                )

                self.assertEqual(
                    assess_fuel_status(flight),
                    expected_status
                )


if __name__ == "__main__":
    unittest.main()
