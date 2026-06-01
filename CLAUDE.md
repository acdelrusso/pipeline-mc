# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
uv sync                          # install / update dependencies
uv run pipeline-montecarlo --help
uv run pipeline-montecarlo <csv> --nsim <N> [--vol <float>]
uv run python main.py <csv> --nsim <N> [--vol <float>]  # without installing entry point
```

## Architecture

Two-file design: `simulation.py` owns all math, `main.py` owns the CLI and rendering.

**`simulation.py`** — four pure functions, no side effects:
- `load_pipeline(path)` — reads and validates the input CSV
- `build_year_range(df, buffer=5)` — integer year axis from first launch to last peak + buffer
- `run_simulation(df, years, nsim, vol)` — vectorized Monte Carlo; returns `(nsim, n_years)` float array
- `compute_percentiles(total_demand, years)` — collapses to a DataFrame with columns `Year, P1, P5, P10, P25, P50, P75, P90, P95, P99`

**`main.py`** — CLI entry point (`argparse`), calls simulation functions, writes `<stem>_output.csv` and `<stem>_output.png` next to the input file.

## Simulation model

For each simulation draw, per program:
- `success ~ Bernoulli(PTRS)` — program either fully contributes or contributes zero
- `multiplier ~ lognormal(mu=-vol²/2, sigma=vol)` — mean-preserving noise on peak demand (skipped entirely when `vol=0`)
- Demand is 0 in the launch year, ramps linearly over `Ramp Up` years, then holds at peak

The core computation is a fully-vectorized 3D broadcast over `(simulations, programs, years)` — no Python loops.

## Input CSV format

| Column | Type | Description |
|---|---|---|
| Program | string | Program name |
| Launch Year | int | Year demand begins ramping |
| PTRS | float 0–1 | Probability of success |
| Ramp Up | float | Years from launch to peak |
| Peak Demand | float | Demand at plateau |
