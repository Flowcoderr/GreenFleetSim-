"""
GreenFleetSim – India Validator
================================
Enforces India-only geographic constraints.
Validates coordinates against India bounding box.
"""

import logging

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import INDIA_BOUNDING_BOX

logger = logging.getLogger(__name__)

# Indian states for optional filtering
INDIAN_STATES = {
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
    "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
    "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
}


class IndiaValidator:
    """
    Validates geographic data for India-only operations.

    Hard constraints:
    - Latitude:  6.5°N  to 37.5°N
    - Longitude: 68.0°E to 97.5°E
    """

    def __init__(self, bounding_box: dict = None):
        self.bbox = bounding_box or INDIA_BOUNDING_BOX

    def is_within_india(self, lat: float, lon: float) -> bool:
        """
        Check if coordinates fall within India's bounding box.

        Args:
            lat: Latitude in degrees
            lon: Longitude in degrees

        Returns:
            True if within India
        """
        return (
            self.bbox["lat_min"] <= lat <= self.bbox["lat_max"]
            and self.bbox["lon_min"] <= lon <= self.bbox["lon_max"]
        )

    def validate_city(self, city: dict) -> tuple[bool, str]:
        """
        Validate a single city dict.

        Args:
            city: Dict with 'name', 'lat', 'lon'

        Returns:
            Tuple of (is_valid, error_message)
        """
        name = city.get("name", "Unknown")
        lat = city.get("lat")
        lon = city.get("lon")

        if lat is None or lon is None:
            return False, f"City '{name}' has missing coordinates"

        try:
            lat = float(lat)
            lon = float(lon)
        except (ValueError, TypeError):
            return False, f"City '{name}' has invalid coordinates: ({lat}, {lon})"

        if not self.is_within_india(lat, lon):
            return False, (
                f"City '{name}' at ({lat:.4f}, {lon:.4f}) is outside India. "
                f"Valid range: lat [{self.bbox['lat_min']}–{self.bbox['lat_max']}], "
                f"lon [{self.bbox['lon_min']}–{self.bbox['lon_max']}]"
            )

        return True, ""

    def validate_cities(self, cities: list[dict]) -> tuple[list[dict], list[str]]:
        """
        Validate a list of cities, rejecting non-Indian ones.

        Args:
            cities: List of city dicts

        Returns:
            Tuple of (valid_cities, error_messages)
        """
        valid = []
        errors = []

        for city in cities:
            is_valid, error = self.validate_city(city)
            if is_valid:
                valid.append(city)
            else:
                errors.append(error)
                logger.warning(f"Rejected: {error}")

        logger.info(
            f"Validation: {len(valid)}/{len(cities)} cities are within India. "
            f"{len(errors)} rejected."
        )
        return valid, errors

    def filter_by_state(self, cities: list[dict], states: list[str]) -> list[dict]:
        """
        Optional state-level filtering.

        Args:
            cities: List of city dicts (must have 'state' key)
            states: List of state names to include

        Returns:
            Filtered list of cities
        """
        states_set = {s.strip().title() for s in states}
        return [c for c in cities if c.get("state", "").strip().title() in states_set]
