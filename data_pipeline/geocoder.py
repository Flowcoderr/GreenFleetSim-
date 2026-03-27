"""
GreenFleetSim – City Geocoder
==============================
Converts city names to (lat, lon) coordinates.
Uses Google Geocoding API with a built-in fallback dictionary
of 60+ major Indian cities.
"""

import logging
import requests

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import GOOGLE_API_KEY, USE_GOOGLE_GEOCODING

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
# BUILT-IN INDIAN CITY COORDINATES (Fallback – no API needed)
# ═══════════════════════════════════════════════════════════════
INDIAN_CITIES_DB = {
    # Metro Cities
    "Mumbai": {"lat": 19.0760, "lon": 72.8777, "state": "Maharashtra"},
    "Delhi": {"lat": 28.7041, "lon": 77.1025, "state": "Delhi"},
    "New Delhi": {"lat": 28.6139, "lon": 77.2090, "state": "Delhi"},
    "Bangalore": {"lat": 12.9716, "lon": 77.5946, "state": "Karnataka"},
    "Bengaluru": {"lat": 12.9716, "lon": 77.5946, "state": "Karnataka"},
    "Hyderabad": {"lat": 17.3850, "lon": 78.4867, "state": "Telangana"},
    "Chennai": {"lat": 13.0827, "lon": 80.2707, "state": "Tamil Nadu"},
    "Kolkata": {"lat": 22.5726, "lon": 88.3639, "state": "West Bengal"},
    "Ahmedabad": {"lat": 23.0225, "lon": 72.5714, "state": "Gujarat"},
    "Pune": {"lat": 18.5204, "lon": 73.8567, "state": "Maharashtra"},

    # Tier-1 Cities
    "Jaipur": {"lat": 26.9124, "lon": 75.7873, "state": "Rajasthan"},
    "Lucknow": {"lat": 26.8467, "lon": 80.9462, "state": "Uttar Pradesh"},
    "Kanpur": {"lat": 26.4499, "lon": 80.3319, "state": "Uttar Pradesh"},
    "Nagpur": {"lat": 21.1458, "lon": 79.0882, "state": "Maharashtra"},
    "Indore": {"lat": 22.7196, "lon": 75.8577, "state": "Madhya Pradesh"},
    "Bhopal": {"lat": 23.2599, "lon": 77.4126, "state": "Madhya Pradesh"},
    "Patna": {"lat": 25.6093, "lon": 85.1376, "state": "Bihar"},
    "Vadodara": {"lat": 22.3072, "lon": 73.1812, "state": "Gujarat"},
    "Surat": {"lat": 21.1702, "lon": 72.8311, "state": "Gujarat"},
    "Visakhapatnam": {"lat": 17.6868, "lon": 83.2185, "state": "Andhra Pradesh"},

    # Tier-2 Cities
    "Coimbatore": {"lat": 11.0168, "lon": 76.9558, "state": "Tamil Nadu"},
    "Madurai": {"lat": 9.9252, "lon": 78.1198, "state": "Tamil Nadu"},
    "Kochi": {"lat": 9.9312, "lon": 76.2673, "state": "Kerala"},
    "Thiruvananthapuram": {"lat": 8.5241, "lon": 76.9366, "state": "Kerala"},
    "Chandigarh": {"lat": 30.7333, "lon": 76.7794, "state": "Chandigarh"},
    "Guwahati": {"lat": 26.1445, "lon": 91.7362, "state": "Assam"},
    "Bhubaneswar": {"lat": 20.2961, "lon": 85.8245, "state": "Odisha"},
    "Dehradun": {"lat": 30.3165, "lon": 78.0322, "state": "Uttarakhand"},
    "Ranchi": {"lat": 23.3441, "lon": 85.3096, "state": "Jharkhand"},
    "Raipur": {"lat": 21.2514, "lon": 81.6296, "state": "Chhattisgarh"},

    # Logistics Hubs
    "Ludhiana": {"lat": 30.9010, "lon": 75.8573, "state": "Punjab"},
    "Amritsar": {"lat": 31.6340, "lon": 74.8723, "state": "Punjab"},
    "Agra": {"lat": 27.1767, "lon": 78.0081, "state": "Uttar Pradesh"},
    "Varanasi": {"lat": 25.3176, "lon": 82.9739, "state": "Uttar Pradesh"},
    "Nashik": {"lat": 20.0063, "lon": 73.7895, "state": "Maharashtra"},
    "Aurangabad": {"lat": 19.8762, "lon": 75.3433, "state": "Maharashtra"},
    "Rajkot": {"lat": 22.3039, "lon": 70.8022, "state": "Gujarat"},
    "Jodhpur": {"lat": 26.2389, "lon": 73.0243, "state": "Rajasthan"},
    "Udaipur": {"lat": 24.5854, "lon": 73.7125, "state": "Rajasthan"},
    "Gwalior": {"lat": 26.2183, "lon": 78.1828, "state": "Madhya Pradesh"},
    "Jabalpur": {"lat": 23.1815, "lon": 79.9864, "state": "Madhya Pradesh"},
    "Vijayawada": {"lat": 16.5062, "lon": 80.6480, "state": "Andhra Pradesh"},
    "Mysore": {"lat": 12.2958, "lon": 76.6394, "state": "Karnataka"},
    "Mysuru": {"lat": 12.2958, "lon": 76.6394, "state": "Karnataka"},
    "Hubli": {"lat": 15.3647, "lon": 75.1240, "state": "Karnataka"},
    "Tiruchirappalli": {"lat": 10.7905, "lon": 78.7047, "state": "Tamil Nadu"},
    "Salem": {"lat": 11.6643, "lon": 78.1460, "state": "Tamil Nadu"},
    "Mangalore": {"lat": 12.9141, "lon": 74.8560, "state": "Karnataka"},
    "Kozhikode": {"lat": 11.2588, "lon": 75.7804, "state": "Kerala"},
    "Thrissur": {"lat": 10.5276, "lon": 76.2144, "state": "Kerala"},
    "Goa": {"lat": 15.2993, "lon": 74.1240, "state": "Goa"},
    "Panaji": {"lat": 15.4909, "lon": 73.8278, "state": "Goa"},
    "Shimla": {"lat": 31.1048, "lon": 77.1734, "state": "Himachal Pradesh"},
    "Jammu": {"lat": 32.7266, "lon": 74.8570, "state": "Jammu and Kashmir"},
    "Srinagar": {"lat": 34.0837, "lon": 74.7973, "state": "Jammu and Kashmir"},
    "Imphal": {"lat": 24.8170, "lon": 93.9368, "state": "Manipur"},
    "Shillong": {"lat": 25.5788, "lon": 91.8933, "state": "Meghalaya"},
    "Gangtok": {"lat": 27.3389, "lon": 88.6065, "state": "Sikkim"},
    "Agartala": {"lat": 23.8315, "lon": 91.2868, "state": "Tripura"},
    "Itanagar": {"lat": 27.0844, "lon": 93.6053, "state": "Arunachal Pradesh"},
    "Dimapur": {"lat": 25.7215, "lon": 93.7272, "state": "Nagaland"},
    "Aizawl": {"lat": 23.7307, "lon": 92.7173, "state": "Mizoram"},
}


class Geocoder:
    """
    City name to coordinates resolver.

    Priority:
    1. Built-in dictionary (60+ Indian cities)
    2. Google Geocoding API (if API key configured)
    3. Rejection with clear error
    """

    def __init__(self):
        self.cache = {}
        self._db = {k.lower(): v for k, v in INDIAN_CITIES_DB.items()}

    def geocode(self, city_name: str) -> dict | None:
        """
        Convert city name to coordinates.

        Args:
            city_name: Name of the city

        Returns:
            Dict with 'name', 'lat', 'lon', 'state' or None if not found
        """
        # Check cache
        key = city_name.strip().lower()
        if key in self.cache:
            return self.cache[key]

        # Check built-in database
        if key in self._db:
            result = {
                "name": city_name.strip().title(),
                "lat": self._db[key]["lat"],
                "lon": self._db[key]["lon"],
                "state": self._db[key]["state"],
            }
            self.cache[key] = result
            logger.debug(f"Geocoded '{city_name}' from built-in DB")
            return result

        # Try Google API
        if USE_GOOGLE_GEOCODING and GOOGLE_API_KEY:
            result = self._google_geocode(city_name)
            if result:
                self.cache[key] = result
                return result

        logger.warning(f"Could not geocode city: '{city_name}'")
        return None

    def _google_geocode(self, city_name: str) -> dict | None:
        """
        Use Google Geocoding API to resolve city.

        Args:
            city_name: City name string

        Returns:
            Geocoded dict or None
        """
        try:
            url = "https://maps.googleapis.com/maps/api/geocode/json"
            params = {
                "address": f"{city_name}, India",
                "key": GOOGLE_API_KEY,
                "region": "in",
            }
            resp = requests.get(url, params=params, timeout=5)
            data = resp.json()

            if data["status"] == "OK" and data["results"]:
                location = data["results"][0]["geometry"]["location"]
                result = {
                    "name": city_name.strip().title(),
                    "lat": location["lat"],
                    "lon": location["lng"],
                    "state": "",
                }
                logger.info(f"Geocoded '{city_name}' via Google API")
                return result

        except Exception as e:
            logger.warning(f"Google Geocoding API error for '{city_name}': {e}")

        return None

    def geocode_many(self, city_names: list[str]) -> tuple[list[dict], list[str]]:
        """
        Geocode a list of city names.

        Args:
            city_names: List of city name strings

        Returns:
            Tuple of (geocoded_cities, failed_city_names)
        """
        geocoded = []
        failed = []

        for name in city_names:
            result = self.geocode(name)
            if result:
                geocoded.append(result)
            else:
                failed.append(name)

        logger.info(
            f"Geocoded {len(geocoded)}/{len(city_names)} cities. "
            f"{len(failed)} failed: {failed}"
        )
        return geocoded, failed

    def get_available_cities(self) -> list[str]:
        """Return list of all cities in built-in database."""
        return sorted(INDIAN_CITIES_DB.keys())
