"""
analysis.py - Seismological statistics and regional risk scoring.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

Science background
------------------
The **Gutenberg-Richter law** states that the number of earthquakes with
magnitude >= M follows ``log10 N(M) = a - b * M``.  The *b-value* (usually
close to 1.0) describes how quickly large quakes become rarer than small ones,
and the *a-value* measures overall activity.  From a fitted (a, b) we can
estimate the yearly rate of large earthquakes, their mean recurrence interval
and - assuming a Poisson process - the probability of at least one such event
in a future time window.
"""

import math
from typing import NamedTuple

import numpy as np
import pandas as pd

from seismic.utils import timed

LOG10_E = math.log10(math.e)   # 0.4343, used in the Aki-Utsu estimator

# (minimum probability, label) thresholds for the risk level (immutable).
RISK_LEVELS = ((0.50, "Very High"), (0.20, "High"), (0.05, "Moderate"), (0.0, "Low"))


class GutenbergRichterFit(NamedTuple):
    """Immutable result of a Gutenberg-Richter fit."""
    a_value: float
    b_value: float
    b_uncertainty: float
    completeness: float
    sample_size: int


def magnitude_frequency(magnitudes, bin_width=0.1):
    """
    Build the frequency-magnitude distribution.

    Returns:
        pandas.DataFrame with columns ``magnitude`` (bin start), ``count``
        (events in the bin) and ``cumulative`` (events with magnitude >= bin).

    Raises:
        ValueError: if ``magnitudes`` is empty or ``bin_width`` is not positive.
    """
    magnitudes = np.asarray(magnitudes, dtype=float)
    if magnitudes.size == 0:
        raise ValueError("no magnitudes supplied")
    if bin_width <= 0:
        raise ValueError("bin_width must be positive")
    # Round to the bin grid first so floating-point noise doesn't split bins.
    binned = np.round(np.floor(magnitudes / bin_width + 1e-9) * bin_width, 2)
    bins, counts = np.unique(binned, return_counts=True)
    cumulative = counts[::-1].cumsum()[::-1]       # N(>= M)
    return pd.DataFrame({"magnitude": bins, "count": counts, "cumulative": cumulative})


def estimate_completeness(magnitudes, bin_width=0.1, correction=0.2):
    """
    Magnitude of completeness (Mc) by the *maximum curvature* method:
    the most frequent magnitude bin plus a standard +0.2 correction.
    Below Mc the catalog misses events, so fits must use M >= Mc only.
    """
    table = magnitude_frequency(magnitudes, bin_width)
    mode_bin = table.loc[table["count"].idxmax(), "magnitude"]
    return round(float(mode_bin) + correction, 2)


@timed
def fit_gutenberg_richter(magnitudes, completeness=None, bin_width=0.1, years=1.0):
    """
    Fit the Gutenberg-Richter law with the Aki-Utsu maximum-likelihood estimator.

    ``b = log10(e) / (mean(M) - (Mc - bin_width / 2))`` with the Shi & Bolt (1982)
    standard error. The a-value is normalised to **one year** using ``years``.

    Raises:
        ValueError: if fewer than 10 events are at or above completeness, or
                    if the magnitudes show no spread (division by zero).
    """
    magnitudes = np.asarray(magnitudes, dtype=float)
    if completeness is None:
        completeness = estimate_completeness(magnitudes, bin_width)
    complete = magnitudes[magnitudes >= completeness - 1e-9]
    if complete.size < 10:
        raise ValueError(f"only {complete.size} events >= Mc={completeness}; need at least 10")

    spread = complete.mean() - (completeness - bin_width / 2)
    if spread <= 0:
        raise ValueError("magnitudes have no spread above completeness; cannot fit b-value")
    b_value = LOG10_E / spread
    # Shi & Bolt (1982) uncertainty of the b-value
    n = complete.size
    b_error = 2.3 * b_value ** 2 * math.sqrt(((complete - complete.mean()) ** 2).sum() / (n * (n - 1)))
    a_value = math.log10(n / years) + b_value * completeness
    return GutenbergRichterFit(round(float(a_value), 3), round(float(b_value), 3),
                               round(float(b_error), 3), float(completeness), int(n))


def annual_rate(fit, magnitude):
    """Expected number of earthquakes per year with magnitude >= ``magnitude``."""
    return 10 ** (fit.a_value - fit.b_value * magnitude)


def recurrence_interval(fit, magnitude):
    """Mean number of years between earthquakes of magnitude >= ``magnitude``."""
    return 1.0 / annual_rate(fit, magnitude)


def exceedance_probability(fit, magnitude, horizon_years):
    """
    Poisson probability of at least one earthquake >= ``magnitude`` within
    ``horizon_years``:  ``P = 1 - exp(-rate * T)``.
    """
    if horizon_years < 0:
        raise ValueError("horizon_years must be non-negative")
    return 1.0 - math.exp(-annual_rate(fit, magnitude) * horizon_years)


def risk_level(probability):
    """Translate an exceedance probability (0..1) into a text risk level."""
    if not 0.0 <= probability <= 1.0:
        raise ValueError(f"probability must be within [0, 1], got {probability}")
    for threshold, label in RISK_LEVELS:
        if probability >= threshold:
            return label
    return "Low"


@timed
def regional_risk_table(regional_catalogs, years, target_magnitude=7.0, horizon_years=10,
                        completeness=None):
    """
    Score every region and return a DataFrame sorted from highest to lowest risk.

    Args:
        regional_catalogs (list[RegionalCatalog]): regions to compare.
        years (float): length of the observation period in years.
        target_magnitude (float): magnitude whose probability is reported.
        horizon_years (float): future window for the probability.
        completeness (float | None): fixed Mc for all regions, or None to estimate per region.

    Regions with too few events for a reliable fit are kept in the table with
    ``NaN`` values and the note "insufficient data" instead of raising.
    """
    rows = []
    for region in regional_catalogs:
        row = {"region": region.name, "events": len(region),
               "density_per_10k_km2_yr": round(region.event_density(years), 3)}
        try:
            fit = fit_gutenberg_richter(region.values("magnitude"), completeness, years=years)
        except ValueError as error:
            row.update(b_value=np.nan, max_magnitude=np.nan, rate_per_year=np.nan,
                       recurrence_years=np.nan, probability=np.nan, risk_level="insufficient data",
                       note=str(error))
        else:
            probability = exceedance_probability(fit, target_magnitude, horizon_years)
            row.update(b_value=fit.b_value,
                       max_magnitude=float(region.values("magnitude").max()),
                       rate_per_year=round(annual_rate(fit, target_magnitude), 4),
                       recurrence_years=round(recurrence_interval(fit, target_magnitude), 1),
                       probability=round(probability, 3),
                       risk_level=risk_level(probability), note="")
        rows.append(row)
    table = pd.DataFrame(rows)
    return table.sort_values("probability", ascending=False, na_position="last").reset_index(drop=True)


if __name__ == "__main__":
    # Synthetic check: draw magnitudes from a true b = 1.0 distribution.
    rng = np.random.default_rng(seed=1)
    synthetic = 4.45 + rng.exponential(scale=LOG10_E / 1.0, size=5000)
    result = fit_gutenberg_richter(np.round(synthetic, 1), completeness=4.5)
    print(result)
    print(f"Rate of M7+ per year: {annual_rate(result, 7.0):.2f}")
