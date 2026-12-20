"""
seismic - Earthquake Catalog & Seismic Risk Analyzer package.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)
Python:  3.12+

This package groups every supporting module used by ``main.ipynb``:

* ``earthquake``     - the ``Earthquake`` value class and custom exceptions
* ``catalog``        - ``EarthquakeCatalog`` (composition) and ``RegionalCatalog`` (inheritance)
* ``data_loader``    - CSV reading with a generator and robust error handling
* ``analysis``       - Gutenberg-Richter statistics, recurrence and risk scoring
* ``monitor``        - queue-based swarm detector for streaming events
* ``utils``          - decorators, closures and small helpers
* ``visualization``  - matplotlib charts and maps
"""

# Submodules are imported explicitly by callers (e.g. ``from seismic.catalog
# import EarthquakeCatalog``) so that each module can also be run on its own
# with ``python -m seismic.<module>``.
__all__ = ("earthquake", "catalog", "data_loader", "analysis", "monitor", "utils", "visualization")
