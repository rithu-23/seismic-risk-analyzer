"""
utils.py - Small reusable helpers: a timing decorator, filter closures and
a recursive binary search.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)
"""

import functools
import time

# Shared log of (step name, seconds) pairs filled in by ``timed``.
# It is a mutable list so the notebook can display a timing report at the end.
TIMING_LOG = []


def timed(func):
    """
    Decorator that measures how long ``func`` takes and records it in ``TIMING_LOG``.

    The wrapped function's name and docstring are preserved by ``functools.wraps``.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        """Run ``func``, store its elapsed time and return its result unchanged."""
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        TIMING_LOG.append((func.__name__, elapsed))
        return result
    return wrapper


def make_magnitude_filter(min_magnitude, max_magnitude=10.0):
    """
    Closure factory: return a predicate that checks if an earthquake's magnitude
    lies in ``[min_magnitude, max_magnitude)``.

    The returned function "remembers" the two bounds from this enclosing scope,
    so it can be passed to ``filter`` or ``EarthquakeCatalog.filter`` later.

    Raises:
        ValueError: if the bounds are reversed.
    """
    if min_magnitude >= max_magnitude:
        raise ValueError("min_magnitude must be smaller than max_magnitude")

    def predicate(quake):
        """Return True when ``quake.magnitude`` is within the captured bounds."""
        return min_magnitude <= quake.magnitude < max_magnitude

    return predicate


def make_box_filter(lat_min, lat_max, lon_min, lon_max):
    """
    Closure factory: return a predicate that keeps earthquakes inside a
    latitude/longitude bounding box (all values in degrees).
    """
    if lat_min > lat_max or lon_min > lon_max:
        raise ValueError("bounding box minimums must not exceed maximums")

    def predicate(quake):
        """Return True when ``quake`` lies inside the captured bounding box."""
        return lat_min <= quake.latitude <= lat_max and lon_min <= quake.longitude <= lon_max

    return predicate


def binary_search_first(sorted_values, target, low=0, high=None):
    """
    Recursive binary search.

    Return the index of the first element in ``sorted_values`` that is ``>= target``
    (``len(sorted_values)`` if every element is smaller).  Used to slice a
    time-sorted catalog without scanning it linearly.
    """
    if high is None:
        high = len(sorted_values)
    # Base case: the search window is empty.
    if low >= high:
        return low
    middle = (low + high) // 2
    if sorted_values[middle] < target:
        return binary_search_first(sorted_values, target, middle + 1, high)
    return binary_search_first(sorted_values, target, low, middle)


if __name__ == "__main__":
    # Quick demonstration of the helpers.
    print(binary_search_first([1, 3, 5, 7, 9], 6))   # -> 3
    is_strong = make_magnitude_filter(6.0)

    @timed
    def slow_square(number):
        """Toy function used to show the decorator."""
        return number * number

    print(slow_square(12), TIMING_LOG)
    print(is_strong.__doc__)
