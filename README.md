# pipeline-montecarlo

Monte Carlo simulation of a clinical drug pipeline demand profile. Given a CSV of programs with launch years, probabilities of success, ramp-up periods, and peak demand, it runs N simulations and outputs a fan-chart plot and percentile CSV.

## Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

## Installation

```bash
git clone <repo-url>
cd pipeline-montecarlo
uv sync
```

## Usage

```bash
uv run pipeline-montecarlo <csv> --nsim <N> [--vol <float>]
```

| Argument | Required | Description |
|---|---|---|
| `csv` | yes | Path to input pipeline CSV |
| `--nsim` | yes | Number of Monte Carlo simulations |
| `--vol` | no | Lognormal volatility on peak demand (default: `0.0`) |

**Examples:**

```bash
# Deterministic (no demand volatility)
uv run pipeline-montecarlo pipeline.csv --nsim 1000

# With demand volatility
uv run pipeline-montecarlo pipeline.csv --nsim 10000 --vol 0.3
```

**Outputs** (written next to the input file):

- `<stem>_output.csv` — percentile table (P1–P99) by year
- `<stem>_output.png` — fan chart showing demand distribution over time

## Input CSV format

| Column | Type | Description |
|---|---|---|
| `Program` | string | Program name |
| `Launch Year` | int | Year demand begins ramping |
| `PTRS` | float 0–1 | Probability of technical and regulatory success |
| `Ramp Up` | float | Years from launch to peak demand |
| `Peak Demand` | float | Demand at plateau |

**Example (`pipeline.csv`):**

```csv
Program,Launch Year,PTRS,Ramp Up,Peak Demand
DrugA,2025,0.69,3,100
DrugB,2027,0.27,2,200
DrugC,2026,0.97,4,500
```

## Simulation model

Each simulation draw, per program:

- **Success** — Bernoulli(`PTRS`): program either contributes fully or contributes zero
- **Demand multiplier** — Lognormal(`mu = -vol²/2`, `sigma = vol`) applied to peak demand when `vol > 0`; mean-preserving so the expected value equals `Peak Demand`
- **Demand curve** — zero before launch, linear ramp over `Ramp Up` years, then flat at peak

Total demand across all programs is summed per simulation, and percentiles (P1, P5, P10, P25, P50, P75, P90, P95, P99) are computed across simulations for each year.

## Without installing the entry point

```bash
uv run python main.py pipeline.csv --nsim 1000 --vol 0.2
```
