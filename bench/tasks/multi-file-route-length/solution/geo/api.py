"""Public API."""

from geo.distance import haversine_km
from geo.units import KM_PER_MILE


def route_length(points, unit="km"):
    """Total length of a route through `points` ((lat, lon) in degrees), in order.

    unit is "km" or "mi"; anything else raises ValueError. A route with fewer
    than two points has length 0.0.
    """
    if unit not in ("km", "mi"):
        raise ValueError("unit must be 'km' or 'mi'")
    total = sum(haversine_km(a, b) for a, b in zip(points, points[1:]))
    return total / KM_PER_MILE if unit == "mi" else total
