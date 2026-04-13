"""
SeverityCalculatorTool — pure Python calculations for disaster impact estimation.

No external API calls. Uses parameterized models based on:
- NDMA India historical disaster data
- Census of India 2011 population density averages
- Standard emergency management resource allocation formulas
"""

from typing import Any, Dict, Union
import math

from neuro_san.interfaces.coded_tool import CodedTool


# Base affected population by severity level (before multipliers)
BASE_AFFECTED = {
    "district": 50_000,
    "state": 500_000,
    "national": 2_000_000
}

# Multipliers by disaster type (impact spread)
DISASTER_MULTIPLIERS = {
    "flood": 2.5,
    "earthquake": 1.8,
    "cyclone": 3.0,
    "landslide": 0.4,
    "drought": 5.0,
    "fire": 0.2,
    "tsunami": 2.0,
    "heatwave": 4.0,
    "other": 1.0
}

# Area density multipliers
DENSITY_MULTIPLIERS = {
    "high": 3.0,    # Dense urban (Mumbai, Delhi level)
    "medium": 1.5,  # Mixed urban/suburban
    "low": 0.7      # Rural/sparse
}

# Displacement rate by disaster type (what fraction needs to evacuate)
DISPLACEMENT_RATES = {
    "flood": 0.35,
    "earthquake": 0.25,
    "cyclone": 0.40,
    "landslide": 0.60,
    "drought": 0.10,
    "fire": 0.50,
    "tsunami": 0.55,
    "heatwave": 0.05,
    "other": 0.20
}

# Casualty rate ranges (per 10,000 affected) based on NDMA records
CASUALTY_RATES = {
    "flood": (0.5, 2.0),
    "earthquake": (5.0, 50.0),
    "cyclone": (1.0, 5.0),
    "landslide": (10.0, 40.0),
    "drought": (0.1, 0.5),
    "fire": (2.0, 10.0),
    "tsunami": (20.0, 100.0),
    "heatwave": (0.5, 3.0),
    "other": (1.0, 5.0)
}

# NDRF team deployment standards (teams per 100,000 affected)
NDRF_RATIO = 0.5   # 1 team per 200,000 affected (minimum 1)

# Relief camp capacity standard (persons per camp)
CAMP_CAPACITY = 5_000

# Medical team deployment (teams per 50,000 affected)
MEDICAL_RATIO = 2.0

# Emergency food packets per person per day
FOOD_PACKETS_PER_PERSON = 3

# Water (liters per person per day)
WATER_PER_PERSON = 15


class SeverityCalculatorTool(CodedTool):
    """
    Calculates disaster impact estimates and resource requirements
    using deterministic models based on Indian NDMA standards.
    """

    async def async_invoke(
        self,
        args: Dict[str, Any],
        sly_data: Dict[str, Any]
    ) -> Union[Dict[str, Any], str]:
        """
        Calculate disaster impact and resource needs.

        Args:
            args: Contains disaster_type, severity_level, area_type, population_density
            sly_data: Unused

        Returns:
            Dict with population estimates and resource requirements
        """
        disaster_type = args.get("disaster_type", "other").lower().strip()
        severity_level = args.get("severity_level", "district").lower().strip()
        area_type = args.get("area_type", "rural").lower().strip()
        population_density = args.get("population_density", "medium").lower().strip()

        # Normalize inputs
        disaster_type = self._normalize_disaster_type(disaster_type)
        severity_level = self._normalize_severity(severity_level)
        population_density = self._normalize_density(population_density)

        # Calculate affected population
        base = BASE_AFFECTED.get(severity_level, BASE_AFFECTED["district"])
        disaster_mult = DISASTER_MULTIPLIERS.get(disaster_type, 1.0)
        density_mult = DENSITY_MULTIPLIERS.get(population_density, 1.5)

        # Area type modifier
        area_mult = 1.0
        if "coastal" in area_type:
            area_mult = 1.3
        elif "urban" in area_type:
            area_mult = 1.8
        elif "mountain" in area_type:
            area_mult = 0.6

        affected_population = int(base * disaster_mult * density_mult * area_mult)

        # Calculate displaced population
        displacement_rate = DISPLACEMENT_RATES.get(disaster_type, 0.20)
        displaced = int(affected_population * displacement_rate)

        # Casualty estimates
        casualty_range = CASUALTY_RATES.get(disaster_type, (1.0, 5.0))
        low_casualties = int(affected_population * casualty_range[0] / 10_000)
        high_casualties = int(affected_population * casualty_range[1] / 10_000)
        low_casualties = max(1, low_casualties)
        high_casualties = max(low_casualties + 2, high_casualties)

        # Resource calculations
        ndrf_teams = max(1, math.ceil(affected_population * NDRF_RATIO / 100_000))
        relief_camps = max(1, math.ceil(displaced / CAMP_CAPACITY))
        medical_teams = max(2, math.ceil(affected_population * MEDICAL_RATIO / 50_000))

        # Disaster-specific resources
        boats_helicopters = 0
        if disaster_type in ["flood", "cyclone", "tsunami"] or "coastal" in area_type:
            boats_helicopters = max(5, math.ceil(displaced / 5_000))

        # Food and water (7 day planning horizon)
        planning_days = 7
        food_packets = displaced * FOOD_PACKETS_PER_PERSON * planning_days
        water_liters = displaced * WATER_PER_PERSON * planning_days

        # Cost estimate (INR) — rough based on NDMA historical data
        cost_per_displaced = {
            "flood": 5_000,
            "earthquake": 15_000,
            "cyclone": 8_000,
            "landslide": 12_000,
            "drought": 3_000,
            "other": 6_000
        }.get(disaster_type, 6_000)
        estimated_cost_inr = displaced * cost_per_displaced
        cost_crore = round(estimated_cost_inr / 10_000_000, 1)

        return {
            "calculation_inputs": {
                "disaster_type": disaster_type,
                "severity_level": severity_level,
                "area_type": area_type,
                "population_density": population_density
            },
            "population_estimates": {
                "total_affected": f"{affected_population:,}",
                "displaced_requiring_shelter": f"{displaced:,}",
                "estimated_casualties": f"{low_casualties} — {high_casualties} (potential)"
            },
            "resource_requirements": {
                "ndrf_teams": ndrf_teams,
                "relief_camps": f"{relief_camps} camps × {CAMP_CAPACITY:,} capacity",
                "medical_teams": medical_teams,
                "boats_or_helicopters": boats_helicopters if boats_helicopters else "Not required",
                "emergency_food_packets_7day": f"{food_packets:,}",
                "drinking_water_liters_7day": f"{water_liters:,}",
                "emergency_blankets": f"{displaced:,}",
                "tarpaulins": f"{int(displaced / 5):,}"
            },
            "financial_estimate": {
                "estimated_relief_cost_INR": f"₹{cost_crore} Crore",
                "sdrf_threshold_exceeded": cost_crore > 10,
                "ndrf_activation_warranted": affected_population > 100_000
            },
            "model_note": "Estimates based on NDMA India historical data. Actual needs may vary ±30%."
        }

    def _normalize_disaster_type(self, raw: str) -> str:
        """Map various input forms to canonical disaster type."""
        mappings = {
            "flood": "flood", "flooding": "flood", "floods": "flood",
            "earthquake": "earthquake", "quake": "earthquake", "tremor": "earthquake",
            "cyclone": "cyclone", "hurricane": "cyclone", "typhoon": "cyclone",
            "storm": "cyclone", "tropical storm": "cyclone",
            "landslide": "landslide", "mudslide": "landslide", "rockslide": "landslide",
            "drought": "drought", "dry": "drought",
            "fire": "fire", "wildfire": "fire", "forest fire": "fire",
            "tsunami": "tsunami", "tidal wave": "tsunami",
            "heatwave": "heatwave", "heat wave": "heatwave", "extreme heat": "heatwave"
        }
        for key, value in mappings.items():
            if key in raw:
                return value
        return "other"

    def _normalize_severity(self, raw: str) -> str:
        """Normalize severity level input."""
        if any(k in raw for k in ["national", "multi-state", "extreme", "major"]):
            return "national"
        elif any(k in raw for k in ["state", "regional", "severe", "large"]):
            return "state"
        else:
            return "district"

    def _normalize_density(self, raw: str) -> str:
        """Normalize population density input."""
        if any(k in raw for k in ["high", "dense", "urban", "city"]):
            return "high"
        elif any(k in raw for k in ["low", "sparse", "remote", "rural"]):
            return "low"
        else:
            return "medium"
