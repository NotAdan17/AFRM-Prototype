
import gc
import statistics
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

from afrm.csv_handler import load_flights
from performance import process_flights


WORKLOAD_SIZES = (100, 1000, 10000)
REPETITIONS = 100
WARMUP_RUNS = 5


def create_workload(source, size):
    return [
        source[index % len(source)]
        for index in range(size)
    ]


def benchmark(flights):
    for _ in range(WARMUP_RUNS):
        process_flights(flights)

    gc.collect()

    timings = []

    for _ in range(REPETITIONS):
        start = time.perf_counter()
        results = process_flights(flights)
        elapsed = time.perf_counter() - start

        timings.append(elapsed * 1000)

        if len(results) != len(flights):
            raise RuntimeError("Incomplete processing results")

        del results

    gc.collect()

    tracemalloc.start()

    try:
        results = process_flights(flights)
        current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    return {
        "mean": statistics.mean(timings),
        "median": statistics.median(timings),
        "minimum": min(timings),
        "maximum": max(timings),
        "stdev": statistics.stdev(timings),
        "current": current / 1024,
        "peak": peak / 1024
    }


def percentage_change(original, modified):
    return ((modified - original) / original) * 100


def print_results(label, results, size):
    print(f"\n{label}")
    print(f"Mean time: {results['mean']:.4f} ms")
    print(f"Median time: {results['median']:.4f} ms")
    print(f"Minimum time: {results['minimum']:.4f} ms")
    print(f"Maximum time: {results['maximum']:.4f} ms")
    print(f"Standard deviation: {results['stdev']:.4f} ms")
    print(f"Time per flight: {results['mean'] / size:.6f} ms")
    print(f"Current traced memory: {results['current']:.2f} KiB")
    print(f"Peak traced memory: {results['peak']:.2f} KiB")


def main():
    data_path = (
        Path(__file__).resolve().parent
        / "data"
        / "phase_flights.csv"
    )

    flights = load_flights(data_path)

    phase_source = [
        flight for flight in flights
        if flight.phase_2_burn_rate is not None
    ]

    if not phase_source:
        raise ValueError("No two-phase flight records available")

    single_source = [
        replace(
            flight,
            phase_2_burn_rate=None,
            phase_2_duration=None
        )
        for flight in phase_source
    ]

    print("AFRM Two-Phase Performance Evaluation")
    print("-------------------------------------")
    print(f"Source phase records: {len(phase_source)}")
    print(f"Timing repetitions: {REPETITIONS}")
    print(f"Warm-up runs: {WARMUP_RUNS}")
    print("Timing and memory measured separately")
    print("Matched single-phase and two-phase workloads")

    for size in WORKLOAD_SIZES:
        single_workload = create_workload(
            single_source, size
        )

        phase_workload = create_workload(
            phase_source, size
        )

        print(f"\nWorkload: {size:,} flight records")
        print("=" * 45)

        single_results = benchmark(single_workload)
        phase_results = benchmark(phase_workload)

        print_results(
            "Single-phase model",
            single_results,
            size
        )

        print_results(
            "Two-phase model",
            phase_results,
            size
        )

        time_change = percentage_change(
            single_results["mean"],
            phase_results["mean"]
        )

        memory_change = percentage_change(
            single_results["peak"],
            phase_results["peak"]
        )

        print("\nComparative results")
        print(f"Mean time change: {time_change:+.2f}%")
        print(f"Peak memory change: {memory_change:+.2f}%")

        print(
            f"Timed evaluations per model: "
            f"{size * REPETITIONS:,}"
        )

    print("\nTwo-phase performance evaluation completed.")


if __name__ == "__main__":
    main()
