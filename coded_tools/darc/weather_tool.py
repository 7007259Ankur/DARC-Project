"""
WeatherTool — fetches live weather data using the Open-Meteo API.

Open-Meteo is completely free, no API key required.
Geocoding endpoint: https://geocoding-api.open-meteo.com/v1/search
Weather endpoint: https://api.open-meteo.com/v1/forecast
"""

from typing import Any, Dict, Union
import requests

from neuro_san.interfaces.coded_tool import CodedTool


# Mapping from WMO weather codes to human-readable descriptions
WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Icy fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Heavy drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snowfall", 73: "Moderate snowfall", 75: "Heavy snowfall",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
}


class WeatherTool(CodedTool):
    """
    Fetches live weather data for a location using the Open-Meteo API.
    No API key required.
    """

    async def async_invoke(
        self,
        args: Dict[str, Any],
        sly_data: Dict[str, Any]
    ) -> Union[Dict[str, Any], str]:
        """
        Fetch current weather for a location.

        Args:
            args: Must contain 'location_name' (str)
            sly_data: Unused but required by interface

        Returns:
            Dict with weather data, or error string
        """
        location_name = args.get("location_name", "").strip()
        if not location_name:
            return {"error": "No location_name provided"}

        try:
            # Step 1: Geocode the location using Open-Meteo's geocoding API
            geocoding_url = "https://geocoding-api.open-meteo.com/v1/search"
            geo_params = {
                "name": location_name,
                "count": 1,
                "language": "en",
                "format": "json"
            }
            geo_response = requests.get(geocoding_url, params=geo_params, timeout=10)
            geo_response.raise_for_status()
            geo_data = geo_response.json()

            if not geo_data.get("results") and "," in location_name:
                # Fallback: Trim by comma (e.g. "Imphal, Manipur" -> "Imphal")
                base_name = location_name.split(",")[0].strip()
                geo_params["name"] = base_name
                geo_response = requests.get(geocoding_url, params=geo_params, timeout=10)
                geo_response.raise_for_status()
                geo_data = geo_response.json()

            if not geo_data.get("results"):
                return {
                    "error": f"Location '{location_name}' not found in geocoding database",
                    "suggestion": "Try a more specific location name, e.g. 'Guwahati, Assam'"
                }

            result = geo_data["results"][0]
            lat = result["latitude"]
            lon = result["longitude"]
            resolved_name = result.get("name", location_name)
            country = result.get("country", "")
            admin1 = result.get("admin1", "")  # State/Province

            # Step 2: Fetch current weather from Open-Meteo
            weather_url = "https://api.open-meteo.com/v1/forecast"
            weather_params = {
                "latitude": lat,
                "longitude": lon,
                "current": [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "precipitation",
                    "rain",
                    "wind_speed_10m",
                    "wind_gusts_10m",
                    "weather_code",
                    "cloud_cover"
                ],
                "hourly": "precipitation",
                "forecast_hours": 6,  # Next 6 hours for trend
                "timezone": "Asia/Kolkata"
            }
            weather_response = requests.get(weather_url, params=weather_params, timeout=10)
            weather_response.raise_for_status()
            weather_data = weather_response.json()

            current = weather_data.get("current", {})
            hourly = weather_data.get("hourly", {})

            # Calculate upcoming precipitation trend
            upcoming_rain = hourly.get("precipitation", [0] * 6)[:6]
            total_upcoming_rain = sum(upcoming_rain)
            if total_upcoming_rain > 10:
                rain_trend = "WORSENING — Heavy rainfall expected in next 6 hours"
            elif total_upcoming_rain > 3:
                rain_trend = "MODERATE — Some rainfall expected in next 6 hours"
            elif total_upcoming_rain > 0:
                rain_trend = "IMPROVING — Light rainfall only in next 6 hours"
            else:
                rain_trend = "CLEARING — No significant rainfall in next 6 hours"

            weather_code = current.get("weather_code", 0)
            weather_description = WMO_CODES.get(weather_code, f"Code {weather_code}")

            return {
                "location_resolved": f"{resolved_name}, {admin1}, {country}",
                "coordinates": {"latitude": lat, "longitude": lon},
                "current_conditions": {
                    "temperature_celsius": current.get("temperature_2m"),
                    "humidity_percent": current.get("relative_humidity_2m"),
                    "current_rainfall_mm_per_hour": current.get("rain", 0),
                    "total_precipitation_mm": current.get("precipitation", 0),
                    "wind_speed_kmh": round((current.get("wind_speed_10m", 0) or 0) * 3.6, 1),
                    "wind_gusts_kmh": round((current.get("wind_gusts_10m", 0) or 0) * 3.6, 1),
                    "cloud_cover_percent": current.get("cloud_cover"),
                    "weather_condition": weather_description
                },
                "forecast_trend": rain_trend,
                "upcoming_6h_rainfall_mm": round(total_upcoming_rain, 1),
                "data_source": "Open-Meteo (live)",
                "disaster_relevance": self._assess_disaster_relevance(current)
            }

        except requests.exceptions.Timeout:
            return {"error": "Weather API timed out. Using estimated conditions."}
        except requests.exceptions.RequestException as e:
            return {"error": f"Weather API error: {str(e)}"}

    def _assess_disaster_relevance(self, current: Dict) -> str:
        """Assess how current weather affects disaster response."""
        wind = (current.get("wind_speed_10m", 0) or 0) * 3.6
        rain = current.get("rain", 0) or 0
        precip = current.get("precipitation", 0) or 0

        if wind > 80:
            return "CRITICAL: Wind speeds dangerous for helicopter/boat operations"
        elif rain > 5:
            return "HIGH: Active heavy rainfall — roads likely flooding, visibility poor"
        elif precip > 2:
            return "MODERATE: Ongoing rainfall — monitor road conditions"
        elif wind > 40:
            return "MODERATE: Strong winds — affect air operations"
        else:
            return "FAVORABLE: Conditions allow full response operations"
