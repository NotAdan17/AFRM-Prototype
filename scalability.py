
import gc
import statistics
import time
import tracemalloc
from pathlib import Path

from afrm.csv_handler import load_flights
from performance import process_flights


WORKLOAD_SIZES = (100, 1000, 10000)
REPETITIONS = 100
WARMUP_RUNS = 5


def create_workload(flights, size):
    """Create a repeatable workload from the simulated dataset."""

    if not flights:
        raise ValueError("The source dataset is empty.")

    return [
        flights[index % len(flights)]
        for index in range(size)
    ]


def measure_execution_time(flights):
    """Measure processing time without memory tracing."""

    timings = []

    for _ in range(WARMUP_RUNS):
        process_flights(flights)

    gc.collect()

    for _ in range(REPETITIONS):
        start = time.perf_counter()
        results = process_flights(flights)
        elapsed = time.perf_counter() - start

        timings.append(elapsed * 1000)

        if len(results) != len(flights):
            raise RuntimeError("Unexpected result count.")

        del results

    return {
        "mean": statistics.mean(timings),
        "median": statistics.median(timings),
        "minimum": min(timings),
        "maximum": max(timings),
        "stdev": statistics.stdev(timings)
    }


def measure_memory(flights):
    """Measure traced Python allocations separately from timing."""

    gc.collect()
    tracemalloc.start()

    try:
        results = process_flights(flights)
        current, peak = tracemalloc.get_traced_memory()

        if len(results) != len(flights):
            raise RuntimeError("Unexpected result count.")

        return current / 1024, peak / 1024

    finally:
        tracemalloc.stop()


def main():
    data_file = (
        Path(__file__).resolve().parent
        / "data"
        / "simulated_flights.csv"
    )

    source_flights = load_flights(data_file)

    print("AFRM Scalability Evaluation")
    print("---------------------------")
    print(f"Source records: {len(source_flights)}")
    print(f"Timing repetitions: {REPETITIONS}")
    print(f"Warm-up runs: {WARMUP_RUNS}")
    print("Timing and memory measured separately")

    for size in WORKLOAD_SIZES:
        workload = create_workload(source_flights, size)

        timings = measure_execution_time(workload)
        current, peak = measure_memory(workload)

        print(f"\nWorkload: {size:,} flight records")
        print("-" * 40)
        print(f"Mean time: {timings['mean']:.4f} ms")
        print(f"Median time: {timings['median']:.4f} ms")
        print(f"Minimum time: {timings['minimum']:.4f} ms")
        print(f"Maximum time: {timings['maximum']:.4f} ms")
        print(f"Standard deviation: {timings['stdev']:.4f} ms")
        print(f"Time per flight: {timings['mean'] / size:.6f} ms")
        print(f"Current traced memory: {current:.2f} KiB")
        print(f"Peak traced memory: {peak:.2f} KiB")
        print(f"Flight evaluations: {size * REPETITIONS:,}")

    print("\nScalability evaluation completed successfully.")


if __name__ == "__main__":
    main()
