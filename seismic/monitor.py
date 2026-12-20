"""
monitor.py - Queue-based detection of earthquake swarms / aftershock sequences.

Course:  AAI/CPE/EE 551 - Course Project
Author:  Rethick Arun (rarun@stevens.edu, GitHub: rithu-23)

A ``SwarmMonitor`` replays events in time order (as a live feed would deliver
them).  It keeps a sliding time window of recent events in a FIFO queue
(``collections.deque``): new events enter at the right, events older than the
window leave at the left.  When enough nearby events accumulate inside the
window an alert is raised - a simple early-warning style rule.
"""

import math
from collections import deque
from datetime import timedelta

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in kilometres between two (lat, lon) points in degrees."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


class SwarmMonitor:
    """
    Sliding-window swarm detector.

    Attributes:
        window (timedelta): how far back events are remembered.
        radius_km (float): events within this distance count as "nearby".
        min_events (int): nearby events (including the new one) needed for an alert.
        recent (deque): FIFO queue of events inside the current window.
        alerts (list[dict]): every alert raised so far.
    """

    def __init__(self, window_hours=48, radius_km=100.0, min_events=5):
        """Configure the detector; all thresholds must be positive."""
        if window_hours <= 0 or radius_km <= 0 or min_events < 2:
            raise ValueError("window_hours and radius_km must be > 0 and min_events >= 2")
        self.window = timedelta(hours=window_hours)
        self.radius_km = float(radius_km)
        self.min_events = int(min_events)
        self.recent = deque()
        self.alerts = []
        self._alerted_ids = set()   # events already part of an alert (avoid repeats)

    def process(self, quake):
        """
        Feed one new earthquake (events must arrive in time order).

        Returns:
            dict | None: the alert raised by this event, or None.
        """
        # 1) Dequeue events that fell out of the time window (FIFO behaviour).
        while self.recent and quake.time - self.recent[0].time > self.window:
            self.recent.popleft()
        # 2) Enqueue the new event.
        self.recent.append(quake)
        # 3) Count neighbours inside the radius.
        nearby = [other for other in self.recent
                  if haversine_km(quake.latitude, quake.longitude,
                                  other.latitude, other.longitude) <= self.radius_km]
        nearby_ids = {other.event_id for other in nearby}
        # A swarm that was already reported keeps growing silently:
        # the new event joins it instead of raising a duplicate alert.
        if nearby_ids & self._alerted_ids:                    # set intersection
            self._alerted_ids.add(quake.event_id)
            return None
        if len(nearby) >= self.min_events:
            self._alerted_ids |= nearby_ids                   # set union update
            alert = {
                "time": quake.time,
                "region": quake.region,
                "events_in_window": len(nearby),
                "max_magnitude": max(other.magnitude for other in nearby),
                "latitude": quake.latitude,
                "longitude": quake.longitude,
            }
            self.alerts.append(alert)
            return alert
        return None

    def run(self, catalog):
        """Generator: replay a whole catalog and yield each alert as it happens."""
        for quake in catalog:
            alert = self.process(quake)
            if alert is not None:
                yield alert

    def __len__(self):
        """Number of events currently held in the sliding window."""
        return len(self.recent)

    def __str__(self):
        """Readable description of the monitor's settings and state."""
        return (f"SwarmMonitor(window={self.window}, radius={self.radius_km:.0f} km, "
                f"min_events={self.min_events}, alerts={len(self.alerts)})")


if __name__ == "__main__":
    print(f"Tokyo -> Osaka: {haversine_km(35.68, 139.69, 34.69, 135.50):.0f} km")
    print(SwarmMonitor())
