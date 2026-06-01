import math

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["Program", "Launch Year", "PTRS", "Ramp Up", "Peak Demand"]
PERCENTILES = [1, 5, 10, 25, 50, 75, 90, 95, 99]


def load_pipeline(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df["Launch Year"] = df["Launch Year"].astype(int)
    for col in ["PTRS", "Ramp Up", "Peak Demand"]:
        df[col] = df[col].astype(float)
    if not ((df["PTRS"] >= 0) & (df["PTRS"] <= 1)).all():
        raise ValueError("PTRS values must be between 0 and 1")
    return df


def build_year_range(df: pd.DataFrame, buffer: int = 5) -> np.ndarray:
    year_start = int(df["Launch Year"].min())
    year_end = int(math.ceil((df["Launch Year"] + df["Ramp Up"]).max())) + buffer
    return np.arange(year_start, year_end + 1, dtype=int)


def run_simulation(
    df: pd.DataFrame,
    years: np.ndarray,
    nsim: int,
    vol: float,
) -> np.ndarray:
    launch = df["Launch Year"].to_numpy(dtype=float)   # (P,)
    ramp = df["Ramp Up"].to_numpy(dtype=float)          # (P,)
    peak = df["Peak Demand"].to_numpy(dtype=float)      # (P,)
    ptrs = df["PTRS"].to_numpy(dtype=float)             # (P,)

    rng = np.random.default_rng()

    # Bernoulli success draw: shape (S, P)
    success = (rng.random((nsim, len(df))) < ptrs[np.newaxis, :]).astype(float)

    if vol > 0:
        mu_ln = -0.5 * vol ** 2
        multiplier = rng.lognormal(mean=mu_ln, sigma=vol, size=(nsim, len(df)))
    else:
        multiplier = np.ones((nsim, len(df)))

    # Effective peak per sim per program: (S, P, 1)
    eff_peak = (success * multiplier * peak[np.newaxis, :])[:, :, np.newaxis]

    # Broadcast year axis: (1, 1, T)
    t = years.astype(float)[np.newaxis, np.newaxis, :]
    l = launch[np.newaxis, :, np.newaxis]   # (1, P, 1)
    r = ramp[np.newaxis, :, np.newaxis]     # (1, P, 1)

    pre_launch = t < l
    in_ramp = (t >= l) & (t < l + r)
    ramp_frac = np.where(r > 0, (t - l) / r, 1.0)

    demand_3d = np.where(pre_launch, 0.0, np.where(in_ramp, ramp_frac * eff_peak, eff_peak))

    return demand_3d.sum(axis=1)  # (S, T)


def compute_percentiles(total_demand: np.ndarray, years: np.ndarray) -> pd.DataFrame:
    pct_values = np.percentile(total_demand, PERCENTILES, axis=0)  # (9, T)
    df_out = pd.DataFrame(pct_values.T, columns=[f"P{p}" for p in PERCENTILES])
    df_out.insert(0, "Year", years)
    return df_out
