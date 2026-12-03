# Aircraft Fuel and Range Management (AFRM)

## Overview

AFRM is a Python-based prototype that calculates aircraft fuel consumption, remaining fuel, theoretical endurance and range using simulated flight data.

The application supports single-phase and two-phase fuel consumption, input validation and fuel reserve classification.

This prototype is intended for educational purposes and is not suitable for operational aviation use.

## Development Environment

- Python 3.15.0
- Windows 11 Pro (64-bit)
- Intel Core i7-12800H
- 32 GB RAM
- Visual Studio Code
- Git and GitHub

The application uses Python's standard library only. No external dependencies are required.

## Project Structure

```text
AFRM-Prototype/
├── afrm/
│   ├── __init__.py
│   ├── fuel_model.py
│   ├── fuel_status.py
│   └── csv_handler.py
├── data/
│   ├── simulated_flights.csv
│   └── phase_flights.csv
├── tests/
├── main.py
├── performance.py
├── scalability.py
├── phase_model_investigation.py
├── phase_performance.py
├── README.md
└── .gitignore
```

## Fuel Model

Single-phase consumption:

    Fuel consumed = Burn rate × Flight duration

Two-phase consumption:

    Phase 1 duration = Total duration - Phase 2 duration

    Fuel consumed = (Rate 1 × Duration 1) + (Rate 2 × Duration 2)

Remaining fuel, endurance and range:

    Remaining fuel = Initial fuel - Fuel consumed

    Effective burn rate = Fuel consumed / Total duration

    Total endurance = Initial fuel / Effective burn rate

    Theoretical range = Total endurance × Ground speed

For single-phase flights or zero-duration flights, the original burn rate is used.

Fuel is measured in kilograms, burn rates in kg/h, duration in hours, ground speed in km/h and range in kilometres.

Both optional second-phase parameters must be supplied together or omitted.

## Fuel Status Classification

| Status | Remaining fuel |
|---|---|
| NORMAL | Above 120% of required reserve |
| CAUTION | Between 100% and 120%, inclusive |
| CRITICAL | Below required reserve |

These thresholds are illustrative simulation criteria.

## Setup

```powershell
git clone https://github.com/NotAdan17/AFRM-Prototype.git
cd AFRM-Prototype
py -3.15 -m venv .venv
```

## Running the Application

Original dataset (100 simulated flights):

```powershell
.\.venv\Scripts\python.exe main.py
```

Extended dataset (seven two-phase flights and one single-phase flight):

```powershell
.\.venv\Scripts\python.exe main.py --data data/phase_flights.csv
```

Successful execution returns exit code 0. Handled input or calculation failures return exit code 1 with a diagnostic message.

## Automated Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The verification suite contains 71 automated test methods covering functional calculations, boundary conditions, input validation, numerical robustness, CSV integration, end-to-end execution and regression testing.

All 71 test methods passed during the recorded combined verification run.

## Performance Evaluation

```powershell
.\.venv\Scripts\python.exe performance.py
.\.venv\Scripts\python.exe scalability.py
.\.venv\Scripts\python.exe phase_performance.py
```

The original benchmark processes 100 records across 100 repetitions.

The scalability and comparative phase benchmarks evaluate workloads of 100, 1000 and 10000 records using five warm-up runs and 100 timed repetitions per workload. Timing and memory measurements are performed separately.

Memory measurements represent traced Python allocations rather than total process memory. Results depend on hardware, interpreter version and system load.

## Function-Level Profiling

```powershell
.\.venv\Scripts\python.exe -c "import cProfile, pstats; from afrm.csv_handler import load_flights; from performance import process_flights; flights = load_flights('data/phase_flights.csv') * 1250; profiler = cProfile.Profile(); profiler.runcall(process_flights, flights); pstats.Stats(profiler).strip_dirs().sort_stats('cumulative').print_stats(20)"
```

Profiles a 10000-record mixed-phase workload to identify computational hotspots. Profiled timings include instrumentation overhead.

## Configuration Control

The original controlled baseline is preserved under Git tag `v1.0.0`.

Development history and controlled changes can be inspected using:

```powershell
git log --oneline
git --no-pager diff --stat v1.0.0 HEAD
```

## Limitations

- Fuel burn and ground speed remain constant within the modelled assumptions.
- Weather, altitude and aircraft mass changes are not represented.
- Endurance and range estimates do not deduct reserve fuel.
- Duplicate flight identifiers are permitted.
- Repeated validation introduces computational overhead.
- Synthetic datasets and performance measurements do not establish operational suitability.

## Future Development

- Reduce redundant calculations while retaining validation safeguards.
- Introduce reserve-aware range calculations.
- Define numerical operating limits and performance requirements.
- Extend the model using representative aircraft performance data.