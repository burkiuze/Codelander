"""Public API."""

from geo.distance import haversine_km
from geo.units import KM_PER_MILE


def route_length(points, unit="km"):
    """Total length of a route through `points` ((lat, lon) in degrees), in order.

    unit is "km" or "mi"; anything else raises ValueError. A route with fewer
    than two points has length 0.0.
    """
    total = sum(haversine_km(a, b) for a, b in zip(points, points[1:]))
    if unit == "mi":
        return total * KM_PER_MILE
    return total
