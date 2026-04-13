"""
GeocodingTool — converts location names to coordinates and geographic context
using OpenStreetMap Nominatim API.

Nominatim is completely free, no API key required.
API endpoint: https://nominatim.openstreetmap.org/search
"""

from typing import Any, Dict, Union
import requests

from neuro_san.interfaces.coded_tool import CodedTool


# Area classification keywords based on OSM place types and names
COASTAL_KEYWORDS = [
    "coast", "beach", "port", "harbour", "harbor", "bay", "gulf",
    "sea", "ocean", "delta", "estuary", "goa", "mumbai", "chennai",
    "kolkata", "visakhapatnam", "kochi", "mangalore", "surat",
    "odisha", "andhra"
]

MOUNTAINOUS_KEYWORDS = [
    "hill", "mountain", "peak", "range", "valley", "gorge",
    "manipur", "nagaland", "mizoram", "arunachal", "sikkim",
    "himachal", "uttarakhand", "jammu", "kashmir", "darjeeling",
    "wayanad", "coorg", "kodagu"
]

FLOOD_PLAIN_KEYWORDS = [
    "assam", "bihar", "uttar pradesh", "west bengal", "odisha",
    "brahmaputra", "ganga", "yamuna", "kosi", "flood", "plains",
    "guwahati", "patna", "varanasi"
]


class GeocodingTool(CodedTool):
    """
    Geocodes a location name and returns geographic context relevant
    to disaster response (area type, accessibility estimate, etc.)
    """

    async def async_invoke(
        self,
        args: Dict[str, Any],
        sly_data: Dict[str, Any]
    ) -> Union[Dict[str, Any], str]:
        """
        Geocode a location and return disaster-relevant geographic context.

        Args:
            args: Must contain 'location_name' (str)
            sly_data: Unused but required by interface

        Returns:
            Dict with geographic context, or error string
        """
        location_name = args.get("location_name", "").strip()
        if not location_name:
            return {"error": "No location_name provided"}

        try:
            # Query Nominatim (OpenStreetMap geocoding)
            url = "https://nominatim.openstreetmap.org/search"
            params = {
                "q": f"{location_name}, India",
                "format": "json",
                "limit": 1,
                "addressdetails": 1,
                "countrycodes": "IN",
                "accept-language": "en"
            }
            headers = {
                "User-Agent": "DARC-DisasterResponseSystem/1.0 (hackathon-project)"
            }

            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            results = response.json()

            if not results:
                # Try without restricting to India
                params.pop("countrycodes", None)
                params["q"] = location_name
                response = requests.get(url, params=params, headers=headers, timeout=10)
                results = response.json()
                
            if not results and "," in location_name:
                # Fallback: Trim by comma
                params["q"] = location_name.split(",")[0].strip()
                response = requests.get(url, params=params, headers=headers, timeout=10)
                results = response.json()

            if not results:
                return {
                    "error": f"Location '{location_name}' not found",
                    "fallback": "Using estimated geographic context",
                    "area_type": "Unknown",
                    "accessibility": "Unknown"
                }

            place = results[0]
            address = place.get("address", {})
            lat = float(place.get("lat", 0))
            lon = float(place.get("lon", 0))

            # Extract address components
            state = address.get("state", address.get("region", ""))
            district = address.get("county", address.get("district", address.get("city", "")))
            city = address.get("city", address.get("town", address.get("village", "")))
            place_type = place.get("type", "")
            place_class = place.get("class", "")

            # Classify area type
            area_type = self._classify_area_type(
                location_name.lower(), state.lower(),
                city.lower(), place_type, lat, lon
            )

            # Estimate accessibility based on area type
            accessibility = self._estimate_accessibility(area_type, state)

            # Estimate population range based on place type
            population_range = self._estimate_population(place_type, area_type)

            return {
                "location_resolved": {
                    "display_name": place.get("display_name", location_name),
                    "city": city,
                    "district": district,
                    "state": state,
                    "country": address.get("country", "India")
                },
                "coordinates": {"latitude": lat, "longitude": lon},
                "area_type": area_type,
                "place_classification": f"{place_class}/{place_type}",
                "accessibility": accessibility,
                "population_range": population_range,
                "disaster_risk_profile": self._get_risk_profile(
                    location_name.lower(), state.lower(), area_type
                ),
                "data_source": "OpenStreetMap Nominatim (live)"
            }

        except requests.exceptions.Timeout:
            return {
                "error": "Geocoding API timed out",
                "fallback": "Location details unavailable",
                "area_type": "Unknown"
            }
        except requests.exceptions.RequestException as e:
            return {"error": f"Geocoding API error: {str(e)}"}

    def _classify_area_type(
        self,
        name: str,
        state: str,
        city: str,
        place_type: str,
        lat: float,
        lon: float
    ) -> str:
        """Classify area as Urban/Rural/Coastal/Mountainous/Flood-prone."""
        combined = f"{name} {state} {city}"

        if any(k in combined for k in COASTAL_KEYWORDS):
            return "Coastal"
        elif any(k in combined for k in MOUNTAINOUS_KEYWORDS):
            return "Mountainous"
        elif any(k in combined for k in FLOOD_PLAIN_KEYWORDS):
            return "Flood-prone plains"
        elif place_type in ["city", "administrative"]:
            return "Urban"
        else:
            return "Rural"

    def _estimate_accessibility(self, area_type: str, state: str) -> str:
        """Estimate road/air accessibility for emergency response."""
        if area_type == "Mountainous":
            return "DIFFICULT — Roads may be narrow/washed out; helicopter access critical"
        elif area_type == "Coastal":
            return "MODERATE — Boat access available; road flooding possible"
        elif area_type == "Flood-prone plains":
            return "MODERATE-DIFFICULT — Road flooding likely; boats essential"
        elif area_type == "Urban":
            return "GOOD — Multiple access routes; traffic congestion possible"
        else:
            return "MODERATE — Rural roads may be limited; ground access primary"

    def _estimate_population(self, place_type: str, area_type: str) -> str:
        """Estimate population range based on place classification."""
        if place_type in ["city"]:
            return "500,000 — 5,000,000 (major city)"
        elif place_type in ["town"]:
            return "50,000 — 500,000 (town)"
        elif place_type in ["village"]:
            return "1,000 — 50,000 (village/small town)"
        elif area_type == "Urban":
            return "100,000 — 2,000,000"
        elif area_type in ["Rural", "Flood-prone plains"]:
            return "10,000 — 200,000 (per affected district)"
        else:
            return "50,000 — 500,000 (estimated)"

    def _get_risk_profile(self, name: str, state: str, area_type: str) -> str:
        """Return the primary disaster risk profile for the area."""
        combined = f"{name} {state}"

        if any(k in combined for k in ["assam", "brahmaputra", "guwahati", "bihar", "patna"]):
            return "FLOOD-PRONE: Annual flood risk; Brahmaputra/Ganga basin"
        elif any(k in combined for k in ["manipur", "nagaland", "mizoram", "sikkim", "arunachal"]):
            return "SEISMIC+LANDSLIDE: Northeast India — Zone V seismic, high landslide risk"
        elif any(k in combined for k in ["odisha", "andhra", "tamil"]):
            return "CYCLONE-PRONE: Bay of Bengal cyclone corridor"
        elif any(k in combined for k in ["gujarat", "kutch", "bhuj"]):
            return "SEISMIC: Historically high earthquake risk (Zone IV-V)"
        elif any(k in combined for k in ["kerala", "wayanad", "kodagu"]):
            return "LANDSLIDE+FLOOD: Western Ghats heavy monsoon rainfall"
        elif area_type == "Coastal":
            return "CYCLONE+TSUNAMI: Coastal hazard zone"
        elif area_type == "Mountainous":
            return "LANDSLIDE+EARTHQUAKE: Elevated terrain hazards"
        else:
            return f"MULTI-HAZARD: General risk profile for {area_type} area"
