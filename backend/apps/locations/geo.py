"""Utilitaires géo sans PostGIS (MVP)."""
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0


def distance_m(lat1, lon1, lat2, lon2):
    """Distance exacte en mètres entre deux points GPS. Renvoie None si une coordonnée manque."""
    if None in (lat1, lon1, lat2, lon2):
        return None
    lat1, lon1, lat2, lon2 = map(lambda v: radians(float(v)), (lat1, lon1, lat2, lon2))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return EARTH_RADIUS_KM * 2000 * asin(sqrt(a))


def haversine_km(lat1, lon1, lat2, lon2):
    """Distance en km entre deux points GPS. Renvoie None si une coordonnée manque."""
    meters = distance_m(lat1, lon1, lat2, lon2)
    return None if meters is None else round(meters / 1000, 1)
