"""
data_loader.py - Reading USGS earthquake CSV files and writing results.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

Data source: USGS Earthquake Hazards Program, FDSN Event Web Service
(https://earthquake.usgs.gov/fdsnws/event/1/). USGS data is in the U.S.
public domain. The CSV columns used here are
``id, time, latitude, longitude, depth, mag, place, type``.
"""

import csv
from pathlib import Path

from seismic.catalog import EarthquakeCatalog
from seismic.earthquake import Earthquake, InvalidEarthquakeError
from seismic.utils import timed

# Columns that must be present in the CSV header (immutable tuple).
REQUIRED_COLUMNS = ("id", "time", "latitude", "longitude", "depth", "mag", "place", "type")


class DataLoadError(Exception):
    """Raised when a data file cannot be opened or does not have the expected format."""


def read_rows(path):
    """
    Generator that yields one dictionary per CSV data row.

    Streaming the file row by row keeps memory use low even for very large
    catalogs.

    Raises:
        DataLoadError: if the file is missing, unreadable or lacks required columns.
    """
    path = Path(path)
    try:
        handle = path.open(newline="", encoding="utf-8")
    except FileNotFoundError as error:
        raise DataLoadError(f"data file not found: {path}") from error
    except OSError as error:
        raise DataLoadError(f"cannot open {path}: {error}") from error

    with handle:
        reader = csv.DictReader(handle)
        header = set(reader.fieldnames or [])
        missing = set(REQUIRED_COLUMNS) - header          # set difference
        if missing:
            raise DataLoadError(f"{path.name} is missing columns: {sorted(missing)}")
        for row in reader:
            yield row


def row_to_earthquake(row):
    """
    Convert one CSV row (dict of strings) into an ``Earthquake``.

    Raises:
        InvalidEarthquakeError: if any value is missing or invalid.
    """
    return Earthquake(
        event_id=row["id"],
        time=row["time"],
        latitude=row["latitude"],
        longitude=row["longitude"],
        depth_km=row["depth"],
        magnitude=row["mag"],
        place=row["place"],
    )


@timed
def load_catalog(path, name=None, event_type="earthquake"):
    """
    Load a USGS CSV file into an ``EarthquakeCatalog``.

    Rows that are not of ``event_type`` (e.g. quarry blasts) are skipped and
    rows with invalid values are counted instead of crashing the program.

    Returns:
        tuple: ``(catalog, report)`` where ``report`` is a dict with the
        number of rows read, loaded, skipped and rejected, plus a few
        example error messages.
    """
    report = {"rows": 0, "loaded": 0, "skipped_type": 0, "rejected": 0, "errors": []}
    quakes = []
    for row in read_rows(path):
        report["rows"] += 1
        if row.get("type", "").strip() != event_type:
            report["skipped_type"] += 1
            continue
        try:
            quakes.append(row_to_earthquake(row))
        except InvalidEarthquakeError as error:
            report["rejected"] += 1
            if len(report["errors"]) < 5:          # keep only a few examples
                report["errors"].append(f"row {report['rows']}: {error}")
    catalog = EarthquakeCatalog(quakes, name or Path(path).stem)
    report["loaded"] = len(catalog)
    return catalog, report


def save_dataframe(frame, path):
    """
    Write a pandas DataFrame to CSV, creating parent folders if needed.

    Returns:
        Path: the path that was written.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    return path


if __name__ == "__main__":
    catalog, load_report = load_catalog("data/usgs_m45_2024.csv")
    print(catalog)
    print(load_report)
