
from dataclasses import dataclass
import math


def is_finite_number(value):
    """Check that a value is a finite numerical input."""

    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False

    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate_result(value, description):
    """Prevent non-finite calculation results from being returned."""

    if not is_finite_number(value):
        raise ValueError(f"{description} must be a finite number")

    return value


@dataclass
class FlightData:
    """Stores fuel and flight parameters for one flight."""

    flight_id: str
    initial_fuel: float
    burn_rate: float
    flight_duration: float
    ground_speed: float
    reserve_fuel: float

    # Optional second-phase parameters
    phase_2_burn_rate: float | None = None
    phase_2_duration: float | None = None

    def validate(self):
        """Check that flight and phase parameters are valid."""

        if not isinstance(self.flight_id, str):
            raise ValueError("Flight ID must be a string")

        if not self.flight_id.strip():
            raise ValueError("Flight ID cannot be empty")

        values = [
            self.initial_fuel,
            self.burn_rate,
            self.flight_duration,
            self.ground_speed,
            self.reserve_fuel
        ]

        if not all(is_finite_number(value) for value in values):
            raise ValueError(
                "Fuel and flight values must be finite numbers"
            )

        if self.initial_fuel < 0:
            raise ValueError("Initial fuel cannot be negative")

        if self.burn_rate <= 0:
            raise ValueError("Burn rate must be greater than zero")

        if self.flight_duration < 0:
            raise ValueError("Flight duration cannot be negative")

        if self.ground_speed <= 0:
            raise ValueError("Ground speed must be greater than zero")

        if self.reserve_fuel < 0:
            raise ValueError("Reserve fuel cannot be negative")

        # Both optional phase parameters must be supplied together.
        if (
            (self.phase_2_burn_rate is None)
            != (self.phase_2_duration is None)
        ):
            raise ValueError(
                "Both second-phase parameters must be supplied together"
            )

        if self.phase_2_burn_rate is not None:

            if not is_finite_number(self.phase_2_burn_rate):
                raise ValueError(
                    "Second-phase burn rate must be a finite number"
                )

            if not is_finite_number(self.phase_2_duration):
                raise ValueError(
                    "Second-phase duration must be a finite number"
                )

            if self.phase_2_burn_rate <= 0:
                raise ValueError(
                    "Second-phase burn rate must be greater than zero"
                )

            if not 0 <= self.phase_2_duration <= self.flight_duration:
                raise ValueError(
                    "Second-phase duration must be between zero "
                    "and total flight duration"
                )


def calculate_fuel(flight):
    """Calculate single-phase or two-phase fuel consumption."""

    flight.validate()

    if flight.phase_2_burn_rate is None:
        fuel_used = flight.burn_rate * flight.flight_duration

    else:
        phase_1_duration = (
            flight.flight_duration - flight.phase_2_duration
        )

        phase_1_fuel = flight.burn_rate * phase_1_duration

        phase_2_fuel = (
            flight.phase_2_burn_rate * flight.phase_2_duration
        )

        fuel_used = phase_1_fuel + phase_2_fuel

    validate_result(fuel_used, "Fuel consumption")

    remaining_fuel = flight.initial_fuel - fuel_used

    validate_result(remaining_fuel, "Remaining fuel")

    return fuel_used, remaining_fuel


def calculate_effective_burn_rate(flight):
    """Calculate the duration-weighted effective fuel burn rate."""

    flight.validate()

    if (
        flight.phase_2_burn_rate is None
        or flight.flight_duration == 0
    ):
        return flight.burn_rate

    fuel_used, _ = calculate_fuel(flight)

    effective_rate = fuel_used / flight.flight_duration

    validate_result(effective_rate, "Effective burn rate")

    if effective_rate <= 0:
        raise ValueError(
            "Effective burn rate must be greater than zero"
        )

    return effective_rate


def calculate_endurance(flight):
    """Calculate theoretical total endurance from initial fuel."""

    effective_rate = calculate_effective_burn_rate(flight)

    endurance = flight.initial_fuel / effective_rate

    return validate_result(endurance, "Total endurance")


def calculate_range(flight):
    """Calculate theoretical range using constant ground speed."""

    endurance = calculate_endurance(flight)

    estimated_range = endurance * flight.ground_speed

    return validate_result(estimated_range, "Theoretical range")
