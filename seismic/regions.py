"""
regions.py - Named seismic zones used for the regional risk comparison.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

Each zone is an immutable ``(lat_min, lat_max, lon_min, lon_max)`` tuple in
degrees. The boxes are deliberately simple rectangles drawn around well-known
plate-boundary zones; they are an approximation, not official hazard zones.
"""

from seismic.catalog import RegionalCatalog

SEISMIC_ZONES = {
    "Japan": (30.0, 46.0, 128.0, 148.0),
    "Indonesia": (-11.0, 6.0, 94.0, 141.0),
    "Philippines": (4.0, 21.0, 116.0, 128.0),
    "Papua New Guinea": (-11.0, 0.0, 141.0, 156.0),
    "Tonga": (-25.0, -14.0, -177.0, -172.0),
    "Chile": (-56.0, -17.0, -77.0, -66.0),
    "Alaska-Aleutians": (50.0, 65.0, -180.0, -140.0),
    "Mexico-Central America": (8.0, 20.0, -106.0, -82.0),
    "California": (32.0, 42.0, -125.0, -114.0),
    "Turkey-Iran": (26.0, 42.0, 26.0, 63.0),
    "Himalaya": (24.0, 36.0, 70.0, 98.0),
    "Italy-Greece": (35.0, 47.0, 6.0, 30.0),
}


def build_regional_catalogs(catalog, zones=None):
    """
    Cut ``catalog`` into one ``RegionalCatalog`` per zone.

    Args:
        catalog (EarthquakeCatalog): the full catalog.
        zones (dict | None): ``{name: bounds}``; defaults to ``SEISMIC_ZONES``.

    Returns:
        list[RegionalCatalog]: one entry per zone, in the order given.
    """
    zones = zones or SEISMIC_ZONES
    return [RegionalCatalog(catalog, name, bounds) for name, bounds in zones.items()]


if __name__ == "__main__":
    for zone_name, zone_bounds in SEISMIC_ZONES.items():
        print(f"{zone_name:<25}{zone_bounds}")
