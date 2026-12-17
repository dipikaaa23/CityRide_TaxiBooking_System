import requests
import time
import math

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSRM_URL = "https://router.project-osrm.org/route/v1/driving"

# CityRide's conservative planning speed for urban journeys.
# This is NOT live traffic data. It prevents unrealistic short
# estimates when the routing service returns an optimistic time.
MIN_PLANNING_SPEED_KMH = 20

# Identify this application to the public geocoding service.
HEADERS = {
    "User-Agent": "CityRideTaxiBooking/1.0 (educational project)"
}

# Save successful location searches to avoid repeated requests.
_location_cache = {}
_last_search_time = 0


def find_location(address):
    """Return (latitude, longitude) for a typed address in Nepal."""
    global _last_search_time

    address = address.strip()
    if not address:
        raise ValueError("Please enter a location.")

    cache_key = address.casefold()
    if cache_key in _location_cache:
        return _location_cache[cache_key]

    # Nominatim's public service asks clients to keep requests
    # to approximately one request per second.
    wait = 1.1 - (time.time() - _last_search_time)
    if wait > 0:
        time.sleep(wait)

    response = requests.get(
        NOMINATIM_URL,
        params={
            "q": address + ", Nepal",
            "format": "jsonv2",
            "limit": 1,
            "countrycodes": "np"
        },
        headers=HEADERS,
        timeout=15
    )
    _last_search_time = time.time()
    response.raise_for_status()

    results = response.json()
    if not results:
        raise ValueError(
            f"Location not found: {address}. Try a more complete address."
        )

    coordinates = (float(results[0]["lat"]), float(results[0]["lon"]))
    _location_cache[cache_key] = coordinates
    return coordinates


def calculate_route(pickup, dropoff):
    """
    Calculate road distance and a realistic planning duration.

    OSRM provides the road distance and its estimated driving time.
    CityRide compares that time with a minimum-time calculation
    based on MIN_PLANNING_SPEED_KMH and uses the longer result.

    Returns a dictionary containing distance_km and estimated_minutes.
    """
    start_lat, start_lon = find_location(pickup)
    end_lat, end_lon = find_location(dropoff)

    # OSRM coordinate order is longitude,latitude.
    coordinate_text = (
        f"{start_lon},{start_lat};{end_lon},{end_lat}"
    )

    response = requests.get(
        f"{OSRM_URL}/{coordinate_text}",
        params={"overview": "false", "steps": "false"},
        headers=HEADERS,
        timeout=20
    )
    response.raise_for_status()
    result = response.json()

    if result.get("code") != "Ok" or not result.get("routes"):
        raise ValueError("A driving route could not be found.")

    route = result["routes"][0]

    # Keep the actual road distance returned by OSRM.
    distance_km = route["distance"] / 1000

    # Convert OSRM's duration from seconds into whole minutes.
    osrm_minutes = max(1, math.ceil(route["duration"] / 60))

    # Calculate a conservative minimum time using our planning speed.
    # Example: 8.3 km at 20 km/h = 24.9 minutes, rounded up to 25.
    planning_minutes = math.ceil(
        (distance_km / MIN_PLANNING_SPEED_KMH) * 60
    )

    # Never display a journey time shorter than our planning estimate.
    # If OSRM gives a longer time, keep OSRM's longer estimate.
    duration_minutes = max(osrm_minutes, planning_minutes)

    return {
        "distance_km": round(distance_km, 2),
        "estimated_minutes": duration_minutes
    }
