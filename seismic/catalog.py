"""
catalog.py - Collections of earthquakes.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

Class relationships
-------------------
* **Composition** - an ``EarthquakeCatalog`` *has* a list of ``Earthquake`` objects.
* **Inheritance** - a ``RegionalCatalog`` *is an* ``EarthquakeCatalog`` restricted
  to a named geographic bounding box, and adds region-specific behaviour.
"""

from collections import Counter

import numpy as np
import pandas as pd

from seismic.earthquake import Earthquake
from seismic.utils import binary_search_first, make_box_filter

# Numeric Earthquake attributes that can be pulled out as NumPy arrays.
NUMERIC_FIELDS = frozenset({"latitude", "longitude", "depth_km", "magnitude"})


class EarthquakeCatalog:
    """
    An ordered (by origin time) collection of unique earthquakes.

    Attributes:
        name (str): label used in printouts and chart titles.
        events (list[Earthquake]): the earthquakes, sorted by time.
    """

    def __init__(self, events=None, name="Catalog"):
        """Build a catalog from any iterable of ``Earthquake`` objects."""
        self.name = name
        self.events = []
        self._ids = set()          # event ids already stored -> fast duplicate check
        for quake in events or []:
            self.add(quake)
        self._sort()

    # ------------------------------------------------------------ mutation
    def add(self, quake):
        """
        Add one earthquake. Duplicates (same event id) are ignored.

        Returns:
            bool: True if the event was added, False if it was a duplicate.

        Raises:
            TypeError: if ``quake`` is not an ``Earthquake``.
        """
        if not isinstance(quake, Earthquake):
            raise TypeError(f"expected Earthquake, got {type(quake).__name__}")
        if quake.event_id in self._ids:
            return False
        self._ids.add(quake.event_id)
        self.events.append(quake)
        return True

    def _sort(self):
        """Keep events in chronological order (needed for binary search)."""
        self.events.sort(key=lambda quake: quake.time)

    # ------------------------------------------------------------- queries
    def filter(self, predicate, name=None):
        """Return a new catalog with only the events for which ``predicate(quake)`` is True."""
        kept = filter(predicate, self.events)   # built-in higher-order function
        return EarthquakeCatalog(kept, name or f"{self.name} (filtered)")

    def between(self, start, end):
        """
        Return events with ``start <= time < end`` using a recursive binary
        search on the time-sorted list (O(log n) to locate the slice).
        """
        times = [quake.time for quake in self.events]
        first = binary_search_first(times, start)
        last = binary_search_first(times, end)
        return EarthquakeCatalog(self.events[first:last], f"{self.name} {start:%Y-%m-%d}..{end:%Y-%m-%d}")

    def strongest(self, count=5):
        """Return the ``count`` largest earthquakes, biggest first."""
        return sorted(self.events, reverse=True)[:count]

    def regions(self):
        """Return the *set* of distinct region names in this catalog."""
        return {quake.region for quake in self.events}

    def region_counts(self, top=None):
        """Return a dict ``{region: number_of_events}``, optionally only the ``top`` most active."""
        counts = Counter(quake.region for quake in self.events)
        return dict(counts.most_common(top))

    def values(self, field):
        """
        Return a NumPy array of one numeric attribute for every event,
        e.g. ``catalog.values("magnitude")``. Uses ``getattr`` so the field
        is chosen at run time.

        Raises:
            AttributeError: if ``field`` is not a numeric earthquake attribute.
        """
        if field not in NUMERIC_FIELDS:
            raise AttributeError(f"unknown numeric field {field!r}; choose from {sorted(NUMERIC_FIELDS)}")
        return np.array([getattr(quake, field) for quake in self.events], dtype=float)

    def to_dataframe(self):
        """Convert the catalog into a pandas DataFrame (one row per earthquake)."""
        frame = pd.DataFrame([quake.to_dict() for quake in self.events])
        if not frame.empty:
            frame["time"] = pd.to_datetime(frame["time"], utc=True)
        return frame

    def summary(self):
        """Return a dictionary of headline statistics for the catalog."""
        if not self.events:
            return {"events": 0}
        magnitudes = self.values("magnitude")
        depths = self.values("depth_km")
        return {
            "events": len(self),
            "first": self.events[0].time,
            "last": self.events[-1].time,
            "mean_magnitude": round(float(magnitudes.mean()), 2),
            "max_magnitude": float(magnitudes.max()),
            "median_depth_km": round(float(np.median(depths)), 1),
            "regions": len(self.regions()),
        }

    # ------------------------------------------------------ special methods
    def __len__(self):
        """Number of earthquakes in the catalog."""
        return len(self.events)

    def __iter__(self):
        """Iterate over earthquakes in chronological order."""
        return iter(self.events)

    def __getitem__(self, index):
        """Index or slice the chronological event list."""
        return self.events[index]

    def __contains__(self, quake):
        """``quake in catalog`` checks by event id in O(1)."""
        return getattr(quake, "event_id", None) in self._ids

    def __add__(self, other):
        """
        Merge two catalogs into a new one (e.g. 2023 + 2024).
        Events present in both are kept only once.
        """
        if not isinstance(other, EarthquakeCatalog):
            return NotImplemented
        return EarthquakeCatalog(self.events + other.events, f"{self.name} + {other.name}")

    def __str__(self):
        """Readable summary line."""
        if not self.events:
            return f"{self.name}: empty catalog"
        info = self.summary()
        return (f"{self.name}: {info['events']} events from {info['first']:%Y-%m-%d} "
                f"to {info['last']:%Y-%m-%d}, M{min(self.values('magnitude')):.1f}-"
                f"M{info['max_magnitude']:.1f}, {info['regions']} regions")


class RegionalCatalog(EarthquakeCatalog):
    """
    An ``EarthquakeCatalog`` limited to a named latitude/longitude box.

    Extra attributes:
        bounds (tuple): immutable ``(lat_min, lat_max, lon_min, lon_max)``.
        area_km2 (float): approximate surface area of the box.
    """

    EARTH_RADIUS_KM = 6371.0

    def __init__(self, source, name, bounds):
        """
        Select the events of ``source`` (any EarthquakeCatalog) that fall in ``bounds``.

        Args:
            source (EarthquakeCatalog): the catalog to cut from.
            name (str): region label, e.g. ``"Japan"``.
            bounds (tuple): ``(lat_min, lat_max, lon_min, lon_max)`` in degrees.
        """
        self.bounds = tuple(float(value) for value in bounds)
        if len(self.bounds) != 4:
            raise ValueError("bounds must have exactly four values")
        inside = make_box_filter(*self.bounds)
        # Call the parent constructor with only the events inside the box.
        super().__init__((quake for quake in source if inside(quake)), name)
        self.area_km2 = self._box_area_km2()

    def _box_area_km2(self):
        """Area of a lat/lon box on a sphere: R^2 * dLon * (sin(lat2) - sin(lat1))."""
        lat_min, lat_max, lon_min, lon_max = np.radians(self.bounds)
        return float(self.EARTH_RADIUS_KM ** 2 * (lon_max - lon_min)
                     * (np.sin(lat_max) - np.sin(lat_min)))

    def event_density(self, years=1.0):
        """Events per 10,000 km^2 per year - lets regions of different size be compared."""
        if years <= 0:
            raise ValueError("years must be positive")
        return len(self) / (self.area_km2 / 10_000) / years

    def centroid(self):
        """Magnitude-weighted centre (lat, lon) of the regional activity."""
        if not self.events:
            raise ValueError(f"{self.name} has no events")
        weights = self.values("magnitude")
        return (float(np.average(self.values("latitude"), weights=weights)),
                float(np.average(self.values("longitude"), weights=weights)))

    def __str__(self):
        """Regional summary including the bounding box and event density."""
        base = super().__str__()
        return f"{base} | box {self.bounds} | area {self.area_km2:,.0f} km^2"


if __name__ == "__main__":
    demo = EarthquakeCatalog([
        Earthquake("a", "2024-01-01T00:00:00Z", 36.0, 140.0, 10, 5.0, "Honshu, Japan"),
        Earthquake("b", "2024-02-01T00:00:00Z", -33.0, -71.0, 30, 6.1, "Valparaiso, Chile"),
    ], "Demo")
    print(demo)
    print(RegionalCatalog(demo, "Japan", (30, 46, 128, 146)))
