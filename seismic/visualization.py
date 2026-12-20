"""
visualization.py - matplotlib charts for the seismic analysis.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

Every function returns the matplotlib ``Figure`` so the notebook can display
it and, optionally, save it to the ``output/`` folder.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from seismic.analysis import magnitude_frequency


def plot_epicenter_map(frame, title="Earthquake epicentres", ax=None):
    """
    Scatter-plot epicentres on a longitude/latitude grid.
    Marker size grows with magnitude and colour shows depth.
    """
    if frame.empty:
        raise ValueError("nothing to plot: the DataFrame is empty")
    if ax is None:
        fig, ax = plt.subplots(figsize=(12, 6))
    else:
        fig = ax.figure
    sizes = 2 ** (frame["magnitude"] - 3.5) * 4          # exaggerate big quakes
    points = ax.scatter(frame["longitude"], frame["latitude"], s=sizes,
                        c=frame["depth_km"], cmap="viridis_r", alpha=0.6, edgecolors="none")
    fig.colorbar(points, ax=ax, label="Depth (km)")
    ax.set(xlim=(-180, 180), ylim=(-90, 90), xlabel="Longitude (deg)",
           ylabel="Latitude (deg)", title=title)
    ax.grid(alpha=0.3)
    return fig


def plot_gutenberg_richter(magnitudes, fit, title="Frequency-magnitude distribution", years=1.0):
    """
    Plot observed cumulative annual counts N(>=M) on a log scale together with
    the fitted Gutenberg-Richter line.
    """
    table = magnitude_frequency(magnitudes)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.semilogy(table["magnitude"], table["cumulative"] / years, "o", ms=4,
                label="Observed N(>=M) per year")
    line_m = np.linspace(fit.completeness, table["magnitude"].max(), 50)
    ax.semilogy(line_m, 10 ** (fit.a_value - fit.b_value * line_m), "-", lw=2,
                label=f"Fit: log N = {fit.a_value:.2f} - {fit.b_value:.2f} M")
    ax.axvline(fit.completeness, ls="--", color="grey", label=f"Mc = {fit.completeness}")
    ax.set(xlabel="Magnitude M", ylabel="Events per year with magnitude >= M", title=title)
    ax.legend()
    ax.grid(alpha=0.3, which="both")
    return fig


def plot_monthly_counts(frame, title="Monthly earthquake counts"):
    """Bar chart of events per month (uses pandas resampling on the time column)."""
    monthly = frame.set_index("time").resample("MS").size()
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.bar(monthly.index.strftime("%Y-%m"), monthly.values, color="tab:orange")
    ax.set(xlabel="Month", ylabel="Events", title=title)
    ax.tick_params(axis="x", rotation=60)
    fig.tight_layout()
    return fig


def plot_risk_ranking(risk_table, title="Probability of an M7+ earthquake"):
    """Horizontal bar chart of the per-region exceedance probability."""
    table = risk_table.dropna(subset=["probability"]).sort_values("probability")
    colours = {"Very High": "tab:red", "High": "tab:orange", "Moderate": "gold", "Low": "tab:green"}
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(table["region"], table["probability"],
            color=[colours.get(level, "grey") for level in table["risk_level"]])
    ax.set(xlabel="Probability", xlim=(0, 1), title=title)
    ax.grid(alpha=0.3, axis="x")
    fig.tight_layout()
    return fig


def save_figure(fig, path):
    """Save a figure as PNG, creating the folder if needed, and return the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=120, bbox_inches="tight")
    return path


if __name__ == "__main__":
    print("visualization module: import it from main.ipynb to draw charts.")
