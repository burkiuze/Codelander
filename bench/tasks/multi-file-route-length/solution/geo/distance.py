"""Great-circle distance."""

import math

EARTH_RADIUS = 6371.0  # mean Earth radius, km


def haversine_km(a, b):
    """Great-circle distance in kilometres between two (lat, lon) points in degrees."""
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS * math.asin(math.sqrt(h))
