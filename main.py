import argparse
import pathlib

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker

from simulation import (
    build_year_range,
    compute_percentiles,
    load_pipeline,
    run_simulation,
)

matplotlib.use("Agg")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="pipeline-montecarlo",
        description="Monte Carlo simulation of a clinical drug pipeline demand profile.",
    )
    parser.add_argument("csv_path", help="Path to input pipeline CSV")
    parser.add_argument(
        "--vol",
        type=float,
        default=0.0,
        help="Lognormal volatility applied to peak demand per program (default: 0.0)",
    )
    parser.add_argument(
        "--nsim",
        type=int,
        required=True,
        help="Number of Monte Carlo simulations",
    )
    return parser.parse_args()


def write_csv(pct_df, out_path: str) -> None:
    pct_df.to_csv(out_path, index=False, float_format="%.4f")


def plot_fan_chart(pct_df, csv_name: str, nsim: int, vol: float, out_path: str) -> None:
    years = pct_df["Year"].to_numpy()

    fig, ax = plt.subplots(figsize=(12, 6))

    bands = [
        ("P1", "P99", "#c6dbef", "1–99th pct"),
        ("P5", "P95", "#9ecae1", "5–95th pct"),
        ("P10", "P90", "#6baed6", "10–90th pct"),
        ("P25", "P75", "#2171b5", "25–75th pct"),
    ]
    for lo, hi, color, label in bands:
        ax.fill_between(
            years, pct_df[lo], pct_df[hi], color=color, alpha=0.4, label=label
        )

    ax.plot(years, pct_df["P50"], color="#08306b", linewidth=2.5, label="Median (P50)")

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Total Demand", fontsize=12)
    ax.set_title(
        "Clinical Pipeline Demand Forecast — Monte Carlo Simulation", fontsize=14
    )
    ax.legend(loc="upper left", framealpha=0.8)
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:,.0f}")
    )
    ax.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.6)

    param_text = f"nsim = {nsim:,}\nvol  = {vol:.3f}\nsrc  = {csv_name}"
    ax.text(
        0.98,
        0.97,
        param_text,
        transform=ax.transAxes,
        fontsize=9,
        verticalalignment="top",
        horizontalalignment="right",
        bbox=dict(
            boxstyle="round,pad=0.4", facecolor="white", edgecolor="gray", alpha=0.8
        ),
        family="monospace",
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    args = parse_args()

    df = load_pipeline(args.csv_path)
    years = build_year_range(df)
    total_demand = run_simulation(df, years, args.nsim, args.vol)
    pct_df = compute_percentiles(total_demand, years)

    stem = pathlib.Path(args.csv_path).stem
    csv_out = f"{stem}_output.csv"
    png_out = f"{stem}_output.png"

    write_csv(pct_df, csv_out)
    plot_fan_chart(
        pct_df,
        csv_name=pathlib.Path(args.csv_path).name,
        nsim=args.nsim,
        vol=args.vol,
        out_path=png_out,
    )
    print(f"Written: {csv_out}, {png_out}")


if __name__ == "__main__":
    main()
