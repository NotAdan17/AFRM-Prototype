
import csv

from afrm.fuel_model import FlightData


def parse_optional_float(value):
    """Convert an optional CSV value to a float."""

    if value is None or not value.strip():
        return None

    return float(value)


def load_flights(file_path):
    """Read and validate single-phase or two-phase flight data."""

    flights = []

    required_columns = [
        "flight_id",
        "initial_fuel",
        "burn_rate",
        "flight_duration",
        "ground_speed",
        "reserve_fuel"
    ]

    optional_columns = [
        "phase_2_burn_rate",
        "phase_2_duration"
    ]

    with open(
        file_path, "r", newline="", encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("CSV file is empty")

        missing_columns = [
            column for column in required_columns
            if column not in reader.fieldnames
        ]

        if missing_columns:
            raise ValueError(
                "CSV file has missing columns: "
                + ", ".join(missing_columns)
            )

        present_optional_columns = [
            column for column in optional_columns
            if column in reader.fieldnames
        ]

        if (
            present_optional_columns
            and len(present_optional_columns) != len(optional_columns)
        ):
            missing_optional_columns = [
                column for column in optional_columns
                if column not in reader.fieldnames
            ]

            raise ValueError(
                "Incomplete second-phase columns: missing "
                + ", ".join(missing_optional_columns)
            )

        for row_number, row in enumerate(reader, start=2):

            try:
                flight = FlightData(
                    flight_id=row["flight_id"],
                    initial_fuel=float(row["initial_fuel"]),
                    burn_rate=float(row["burn_rate"]),
                    flight_duration=float(row["flight_duration"]),
                    ground_speed=float(row["ground_speed"]),
                    reserve_fuel=float(row["reserve_fuel"]),
                    phase_2_burn_rate=parse_optional_float(
                        row.get("phase_2_burn_rate")
                    ),
                    phase_2_duration=parse_optional_float(
                        row.get("phase_2_duration")
                    )
                )

                flight.validate()
                flights.append(flight)

            except (
                ValueError, TypeError, KeyError, OverflowError
            ) as error:

                raise ValueError(
                    f"Invalid flight data on row {row_number}: {error}"
                ) from error

    return flights
