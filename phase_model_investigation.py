
from afrm.fuel_model import FlightData, calculate_fuel
from afrm.fuel_status import assess_fuel_status


INITIAL_FUEL = 5000
GROUND_SPEED = 750
RESERVE_FUEL = 1000
BASELINE_BURN_RATE = 800


SCENARIOS = [
    ("SC-001", "Equal burn rates", 800, 1, 800, 2),
    ("SC-002", "Higher initial burn", 1200, 1, 800, 2),
    ("SC-003", "Lower initial burn", 400, 1, 800, 2),
    ("SC-004", "Higher second-phase burn", 800, 1, 1200, 2),
    ("SC-005", "Reserve boundary", 1600, 1, 1200, 2),
    ("SC-006", "Below reserve", 1800, 1, 1200, 2),
    ("SC-007", "Fuel deficit", 3000, 1, 1200, 2),
]


def reference_status(remaining, reserve):
    """Independent reference classification."""

    if remaining < 0 or remaining < reserve:
        return "CRITICAL"

    if remaining <= reserve * 1.2:
        return "CAUTION"

    return "NORMAL"


def main():
    print("AFRM Phase-Based Fuel Model Investigation")
    print("----------------------------------------")
    print(f"Initial fuel: {INITIAL_FUEL} kg")
    print(f"Reserve fuel: {RESERVE_FUEL} kg")
    print(f"Baseline burn rate: {BASELINE_BURN_RATE} kg/h")

    differences = 0
    classification_differences = 0

    for scenario in SCENARIOS:
        scenario_id, description, r1, t1, r2, t2 = scenario

        flight = FlightData(
            flight_id=scenario_id,
            initial_fuel=INITIAL_FUEL,
            burn_rate=BASELINE_BURN_RATE,
            flight_duration=t1 + t2,
            ground_speed=GROUND_SPEED,
            reserve_fuel=RESERVE_FUEL
        )

        baseline_used, baseline_remaining = calculate_fuel(flight)
        baseline_status = assess_fuel_status(flight)

        # Independent two-phase reference calculation
        reference_used = (r1 * t1) + (r2 * t2)
        reference_remaining = INITIAL_FUEL - reference_used

        expected_status = reference_status(
            reference_remaining,
            RESERVE_FUEL
        )

        difference = baseline_remaining - reference_remaining

        if abs(difference) > 0.000001:
            differences += 1

        if baseline_status != expected_status:
            classification_differences += 1

        print(f"\n{scenario_id}: {description}")
        print(f"Phase 1: {r1} kg/h for {t1} hours")
        print(f"Phase 2: {r2} kg/h for {t2} hours")
        print(f"Baseline fuel used: {baseline_used:.2f} kg")
        print(f"Reference fuel used: {reference_used:.2f} kg")
        print(f"Baseline remaining fuel: {baseline_remaining:.2f} kg")
        print(f"Reference remaining fuel: {reference_remaining:.2f} kg")
        print(f"Remaining fuel difference: {difference:+.2f} kg")
        print(f"Baseline classification: {baseline_status}")
        print(f"Reference classification: {expected_status}")
        print(
            "Classification agreement: "
            f"{baseline_status == expected_status}"
        )

    print("\n========== INVESTIGATION SUMMARY ==========")
    print(f"Scenarios evaluated: {len(SCENARIOS)}")
    print(f"Fuel calculation differences: {differences}")
    print(f"Classification differences: {classification_differences}")


if __name__ == "__main__":
    main()
