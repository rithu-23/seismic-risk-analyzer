"""
earthquake.py - The ``Earthquake`` value class.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

An ``Earthquake`` stores one event from the USGS catalog (time, location,
depth, magnitude and a human-readable place).  The constructor validates
every field so that bad rows in the source data are rejected early with a
clear ``InvalidEarthquakeError`` instead of silently corrupting the analysis.
"""

from datetime import datetime

# Physical limits used for validation (immutable tuples of numbers).
LATITUDE_RANGE = (-90.0, 90.0)
LONGITUDE_RANGE = (-180.0, 180.0)
MAGNITUDE_RANGE = (-2.0, 10.0)   # largest recorded quake is M9.5
MAX_DEPTH_KM = 800.0             # deepest recorded quakes are ~750 km

# Depth classes used by seismologists (upper bound in km, label).
DEPTH_CLASSES = ((70.0, "shallow"), (300.0, "intermediate"), (MAX_DEPTH_KM, "deep"))


class InvalidEarthquakeError(ValueError):
    """Raised when an earthquake record has missing or physically impossible values."""


class Earthquake:
    """
    One earthquake event.

    Attributes:
        event_id (str): unique USGS identifier, e.g. ``"us6000m1ae"``.
        time (datetime): origin time (UTC).
        latitude (float): degrees north, -90..90.
        longitude (float): degrees east, -180..180.
        depth_km (float): hypocentre depth in kilometres.
        magnitude (float): event magnitude.
        place (str): USGS place description, e.g. ``"97 km W of El Aguilar, Argentina"``.
    """

    def __init__(self, event_id, time, latitude, longitude, depth_km, magnitude, place=""):
        """Create an earthquake after validating and converting every field."""
        if not event_id:
            raise InvalidEarthquakeError("event_id must be a non-empty string")
        self.event_id = str(event_id)
        self.time = self._parse_time(time)
        self.latitude = self._check_range("latitude", latitude, *LATITUDE_RANGE)
        self.longitude = self._check_range("longitude", longitude, *LONGITUDE_RANGE)
        # Some shallow events are reported with slightly negative depth
        # (above sea level), so allow a small negative tolerance.
        self.depth_km = self._check_range("depth_km", depth_km, -5.0, MAX_DEPTH_KM)
        self.magnitude = self._check_range("magnitude", magnitude, *MAGNITUDE_RANGE)
        self.place = str(place).strip()

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _check_range(name, value, low, high):
        """Convert ``value`` to float and make sure it lies in ``[low, high]``."""
        try:
            number = float(value)
        except (TypeError, ValueError) as error:
            raise InvalidEarthquakeError(f"{name} is not a number: {value!r}") from error
        if number != number:  # NaN is the only value not equal to itself
            raise InvalidEarthquakeError(f"{name} is missing (NaN)")
        if not low <= number <= high:
            raise InvalidEarthquakeError(f"{name}={number} outside [{low}, {high}]")
        return number

    @staticmethod
    def _parse_time(value):
        """Accept a ``datetime`` or an ISO-8601 string such as ``2024-01-02T22:57:00.970Z``."""
        if isinstance(value, datetime):
            return value
        try:
            # fromisoformat understands the trailing "Z" since Python 3.11
            return datetime.fromisoformat(str(value))
        except ValueError as error:
            raise InvalidEarthquakeError(f"invalid time: {value!r}") from error

    # --------------------------------------------------------------- properties
    @property
    def region(self):
        """
        Country / region name taken from the text after the last comma in ``place``.

        ``"97 km W of El Aguilar, Argentina"`` -> ``"Argentina"``.
        Offshore places without a comma (``"South Sandwich Islands region"``)
        are returned whole.
        """
        if not self.place:
            return "Unknown"
        if "," in self.place:
            return self.place.rsplit(",", 1)[1].strip()
        return self.place

    @property
    def depth_class(self):
        """Return ``"shallow"``, ``"intermediate"`` or ``"deep"`` according to depth."""
        for upper_bound, label in DEPTH_CLASSES:
            if self.depth_km < upper_bound:
                return label
        return "deep"

    def energy_joules(self):
        """
        Approximate radiated seismic energy using the Gutenberg-Richter
        energy relation ``log10(E) = 1.5 * M + 4.8`` (E in joules).
        """
        return 10 ** (1.5 * self.magnitude + 4.8)

    def to_dict(self):
        """Return the event as a plain dictionary (used to build DataFrames)."""
        return {
            "event_id": self.event_id,
            "time": self.time,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "depth_km": self.depth_km,
            "magnitude": self.magnitude,
            "place": self.place,
            "region": self.region,
            "depth_class": self.depth_class,
        }

    # ---------------------------------------------------------- special methods
    def __str__(self):
        """Readable one-line summary, e.g. ``M5.0 | 2024-01-02 22:57 UTC | 97 km W of ...``."""
        return (f"M{self.magnitude:.1f} | {self.time:%Y-%m-%d %H:%M} UTC | "
                f"{self.place or 'Unknown place'} | depth {self.depth_km:.0f} km")

    def __repr__(self):
        """Unambiguous representation for debugging."""
        return f"Earthquake(event_id={self.event_id!r}, magnitude={self.magnitude})"

    def __eq__(self, other):
        """Two earthquakes are equal when they share the same USGS event id."""
        if not isinstance(other, Earthquake):
            return NotImplemented
        return self.event_id == other.event_id

    def __hash__(self):
        """Hash on the event id so earthquakes can live in sets (deduplication)."""
        return hash(self.event_id)

    def __lt__(self, other):
        """Order earthquakes by magnitude so ``sorted`` / ``max`` work naturally."""
        if not isinstance(other, Earthquake):
            return NotImplemented
        return self.magnitude < other.magnitude


if __name__ == "__main__":
    # Small self-demo when the module is run directly: python -m seismic.earthquake
    quake = Earthquake("demo1", "2024-01-01T07:10:09Z", 37.5, 137.2, 10.0, 7.5,
                       "Noto Peninsula, Japan")
    print(quake)
    print("Region:", quake.region, "| depth class:", quake.depth_class)
    print(f"Energy: {quake.energy_joules():.2e} J")
