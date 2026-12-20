"""
test_seismic.py - Pytest suite for the seismic package.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

Run from the project root with:  python -m pytest -v
"""

import math
from datetime import datetime, timezone

import numpy as np
import pytest

from seismic.analysis import (LOG10_E, annual_rate, exceedance_probability,
                              fit_gutenberg_richter, magnitude_frequency, risk_level)
from seismic.catalog import EarthquakeCatalog, RegionalCatalog
from seismic.data_loader import DataLoadError, load_catalog
from seismic.earthquake import Earthquake, InvalidEarthquakeError
from seismic.monitor import SwarmMonitor, haversine_km
from seismic.utils import binary_search_first, make_magnitude_filter

HEADER = "time,latitude,longitude,depth,mag,magType,id,place,type\n"


def make_quake(event_id, day=1, lat=35.0, lon=139.0, magnitude=5.0, hour=0, place="Honshu, Japan"):
    """Helper that builds a valid Earthquake with sensible defaults."""
    return Earthquake(event_id, datetime(2024, 1, day, hour, tzinfo=timezone.utc),
                      lat, lon, 10.0, magnitude, place)


# ------------------------------------------------------------- Earthquake
def test_earthquake_region_and_depth_class():
    """Region is parsed from the place text and depth classes follow the 70/300 km limits."""
    quake = Earthquake("x1", "2024-01-02T22:57:00.970Z", -23.4, -66.6, 188.6, 5.0,
                       "97 km W of El Aguilar, Argentina")
    assert quake.region == "Argentina"
    assert quake.depth_class == "intermediate"
    assert "M5.0" in str(quake)


@pytest.mark.parametrize("field, value", [("latitude", 95), ("magnitude", "abc"), ("depth_km", float("nan"))])
def test_invalid_earthquake_values_raise(field, value):
    """Physically impossible or non-numeric values are rejected."""
    arguments = dict(event_id="bad", time="2024-01-01T00:00:00Z", latitude=0, longitude=0,
                     depth_km=10, magnitude=5)
    arguments[field] = value
    with pytest.raises(InvalidEarthquakeError):
        Earthquake(**arguments)


# ---------------------------------------------------------------- Catalog
def test_catalog_add_merges_and_removes_duplicates():
    """``+`` merges catalogs, keeps time order and stores shared events only once."""
    first = EarthquakeCatalog([make_quake("a", day=3), make_quake("b", day=1)], "A")
    second = EarthquakeCatalog([make_quake("b", day=1), make_quake("c", day=2)], "B")
    merged = first + second
    assert len(merged) == 3
    assert [quake.event_id for quake in merged] == ["b", "c", "a"]
    assert make_quake("c") in merged


def test_catalog_between_uses_time_window():
    """``between`` returns exactly the events with start <= time < end."""
    catalog = EarthquakeCatalog([make_quake(str(day), day=day) for day in range(1, 11)])
    window = catalog.between(datetime(2024, 1, 3, tzinfo=timezone.utc),
                             datetime(2024, 1, 6, tzinfo=timezone.utc))
    assert [quake.event_id for quake in window] == ["3", "4", "5"]


def test_catalog_rejects_wrong_type():
    """Adding something that is not an Earthquake raises TypeError."""
    with pytest.raises(TypeError):
        EarthquakeCatalog(["not a quake"])


def test_regional_catalog_keeps_only_events_in_box():
    """RegionalCatalog (subclass) filters by bounding box and still behaves like a catalog."""
    catalog = EarthquakeCatalog([make_quake("jp", lat=36, lon=140),
                                 make_quake("cl", lat=-33, lon=-71, place="Chile")])
    japan = RegionalCatalog(catalog, "Japan", (30, 46, 128, 148))
    assert isinstance(japan, EarthquakeCatalog)
    assert [quake.event_id for quake in japan] == ["jp"]
    assert japan.area_km2 > 0


# --------------------------------------------------------------- Analysis
def test_gutenberg_richter_recovers_known_b_value():
    """On synthetic data generated with b = 1.0 the estimator returns b close to 1.0."""
    rng = np.random.default_rng(seed=42)
    magnitudes = np.round(4.45 + rng.exponential(LOG10_E / 1.0, size=20_000), 1)
    fit = fit_gutenberg_richter(magnitudes, completeness=4.5)
    assert fit.b_value == pytest.approx(1.0, abs=0.05)
    # a-value must reproduce the number of events above completeness
    # (within 1 %, because a and b are rounded to three decimals).
    assert annual_rate(fit, 4.5) == pytest.approx(fit.sample_size, rel=1e-2)


def test_fit_with_too_few_events_raises():
    """Fewer than 10 complete events cannot be fitted."""
    with pytest.raises(ValueError):
        fit_gutenberg_richter([5.0, 5.1, 5.2], completeness=5.0)


def test_magnitude_frequency_cumulative_counts():
    """Cumulative column counts events with magnitude >= each bin."""
    table = magnitude_frequency([4.5, 4.5, 4.6, 5.0])
    assert table["count"].tolist() == [2, 1, 1]
    assert table["cumulative"].tolist() == [4, 2, 1]


def test_probability_and_risk_level():
    """Poisson exceedance probability matches 1 - exp(-rate*T) and maps to a level."""
    fit = fit_gutenberg_richter(np.round(4.45 + np.random.default_rng(1).exponential(LOG10_E, 500), 1),
                                completeness=4.5)
    rate = annual_rate(fit, 6.0)
    assert exceedance_probability(fit, 6.0, 2) == pytest.approx(1 - math.exp(-2 * rate))
    assert risk_level(0.6) == "Very High"
    assert risk_level(0.01) == "Low"
    with pytest.raises(ValueError):
        risk_level(1.5)


# ------------------------------------------------------------ Data loading
def test_load_catalog_counts_bad_rows(tmp_path):
    """Invalid rows are rejected and non-earthquake rows skipped, without crashing."""
    data_file = tmp_path / "sample.csv"
    data_file.write_text(HEADER
                         + "2024-01-01T00:00:00Z,10,20,5,5.5,mb,ok1,\"Place, Peru\",earthquake\n"
                         + "2024-01-02T00:00:00Z,10,20,5,,mb,bad1,Nowhere,earthquake\n"
                         + "2024-01-03T00:00:00Z,10,20,0,4.6,ml,qb1,Mine,quarry blast\n")
    catalog, report = load_catalog(data_file)
    assert len(catalog) == 1
    assert report == {"rows": 3, "loaded": 1, "skipped_type": 1, "rejected": 1,
                      "errors": report["errors"]}
    assert "magnitude" in report["errors"][0]


def test_load_catalog_missing_file_and_columns(tmp_path):
    """Missing files and files without the required columns raise DataLoadError."""
    with pytest.raises(DataLoadError):
        load_catalog(tmp_path / "does_not_exist.csv")
    wrong = tmp_path / "wrong.csv"
    wrong.write_text("a,b,c\n1,2,3\n")
    with pytest.raises(DataLoadError):
        load_catalog(wrong)


# ------------------------------------------------------------ Monitor/utils
def test_swarm_monitor_raises_one_alert_per_swarm():
    """Five close events in a few hours trigger exactly one alert; a distant event does not."""
    monitor = SwarmMonitor(window_hours=24, radius_km=50, min_events=5)
    events = [make_quake(f"s{i}", hour=i, lat=35 + i * 0.01) for i in range(7)]
    events.append(make_quake("far", hour=8, lat=-33, lon=-71))
    alerts = list(monitor.run(EarthquakeCatalog(events)))
    assert len(alerts) == 1
    assert alerts[0]["events_in_window"] == 5


def test_helpers():
    """Haversine distance, recursive binary search and the magnitude closure."""
    assert haversine_km(0, 0, 0, 1) == pytest.approx(111.19, abs=0.1)
    assert binary_search_first([1, 3, 5, 7], 5) == 2
    assert binary_search_first([1, 3, 5, 7], 100) == 4
    strong = make_magnitude_filter(6.0)
    assert strong(make_quake("big", magnitude=6.5)) and not strong(make_quake("small"))
    with pytest.raises(ValueError):
        make_magnitude_filter(7.0, 6.0)
