"""Unit converter tool for volume, weight, length, and temperature conversions."""

import enum
import logging

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.helpers import llm
from homeassistant.helpers.llm import ToolResult

from .base_tool import BaseTool

_LOGGER = logging.getLogger(__name__)

GB_COUNTRY_CODES = {"GB", "UK"}

US_UNIT_TO_ML: dict[str, float] = {
    "pint": 473.176473,
    "quart": 946.352946,
    "cup": 236.588237,
    "tablespoon": 14.78676478,
    "teaspoon": 4.92892159375,
    "ml": 1.0,
    "dl": 100.0,
    "liter": 1000.0,
    "gallon": 3785.411784,
    "fluid_ounce": 29.5735295625,
    "us_pint": 473.176473,
    "us_quart": 946.352946,
    "us_gallon": 3785.411784,
    "us_fluid_ounce": 29.5735295625,
    "us_cup": 236.588237,
    "us_tablespoon": 14.78676478,
    "us_teaspoon": 4.92892159375,
    "imperial_pint": 568.26125,
    "imperial_quart": 1136.5225,
    "imperial_gallon": 4546.09,
    "imperial_fluid_ounce": 28.4130625,
    "imperial_cup": 284.130625,
    "imperial_tablespoon": 17.7581640625,
    "imperial_teaspoon": 5.91938802083,
}

GB_VOLUME_OVERRIDES: dict[str, float] = {
    "pint": 568.26125,
    "quart": 1136.5225,
    "gallon": 4546.09,
    "fluid_ounce": 28.4130625,
    "cup": 284.130625,
    "tablespoon": 17.7581640625,
    "teaspoon": 5.91938802083,
}

UNIT_TO_GRAMS: dict[str, float] = {
    "kilogram": 1000.0,
    "gram": 1.0,
    "milligram": 0.001,
    "pound": 453.59237,
    "ounce": 28.349523125,
    "stone": 6350.29318,
}

UNIT_TO_MM: dict[str, float] = {
    "millimetre": 1.0,
    "centimetre": 10.0,
    "metre": 1000.0,
    "kilometre": 1_000_000.0,
    "inch": 25.4,
    "foot": 304.8,
    "yard": 914.4,
    "mile": 1_609_344.0,
}

UNIT_ALIASES: dict[str, str] = {
    "pints": "pint", "pt": "pint", "pts": "pint",
    "uk_pint": "imperial_pint", "uk_pints": "imperial_pint",
    "gb_pint": "imperial_pint", "gb_pints": "imperial_pint",
    "imperial_pints": "imperial_pint", "us_pints": "us_pint",
    "quarts": "quart", "qt": "quart",
    "uk_quart": "imperial_quart", "uk_quarts": "imperial_quart",
    "gb_quart": "imperial_quart", "gb_quarts": "imperial_quart",
    "imperial_quarts": "imperial_quart", "us_quarts": "us_quart",
    "cups": "cup",
    "uk_cup": "imperial_cup", "uk_cups": "imperial_cup",
    "gb_cup": "imperial_cup", "gb_cups": "imperial_cup",
    "imperial_cups": "imperial_cup", "us_cups": "us_cup",
    "tablespoons": "tablespoon", "tbsp": "tablespoon",
    "uk_tablespoon": "imperial_tablespoon", "uk_tablespoons": "imperial_tablespoon",
    "gb_tablespoon": "imperial_tablespoon", "gb_tablespoons": "imperial_tablespoon",
    "imperial_tablespoons": "imperial_tablespoon", "us_tablespoons": "us_tablespoon",
    "teaspoons": "teaspoon", "tsp": "teaspoon",
    "uk_teaspoon": "imperial_teaspoon", "uk_teaspoons": "imperial_teaspoon",
    "gb_teaspoon": "imperial_teaspoon", "gb_teaspoons": "imperial_teaspoon",
    "imperial_teaspoons": "imperial_teaspoon", "us_teaspoons": "us_teaspoon",
    "milliliter": "ml", "milliliters": "ml",
    "millilitre": "ml", "millilitres": "ml",
    "deciliter": "dl", "decilitre": "dl",
    "litre": "liter", "litres": "liter", "liters": "liter", "l": "liter",
    "gallons": "gallon", "gal": "gallon",
    "uk_gallon": "imperial_gallon", "uk_gallons": "imperial_gallon",
    "gb_gallon": "imperial_gallon", "gb_gallons": "imperial_gallon",
    "imperial_gallons": "imperial_gallon", "us_gallons": "us_gallon",
    "fluid_ounces": "fluid_ounce", "fl_oz": "fluid_ounce", "fl oz": "fluid_ounce",
    "uk_fluid_ounce": "imperial_fluid_ounce", "uk_fluid_ounces": "imperial_fluid_ounce",
    "gb_fluid_ounce": "imperial_fluid_ounce", "gb_fluid_ounces": "imperial_fluid_ounce",
    "imperial_fluid_ounces": "imperial_fluid_ounce", "us_fluid_ounces": "us_fluid_ounce",
    "kilograms": "kilogram", "kg": "kilogram",
    "grams": "gram", "g": "gram",
    "milligrams": "milligram", "mg": "milligram",
    "pounds": "pound", "lb": "pound", "lbs": "pound",
    "ounces": "ounce", "oz": "ounce",
    "stones": "stone", "st": "stone",
    "millimeter": "millimetre", "millimeters": "millimetre",
    "millimetres": "millimetre", "mm": "millimetre",
    "centimeter": "centimetre", "centimeters": "centimetre",
    "centimetres": "centimetre", "cm": "centimetre",
    "meter": "metre", "meters": "metre", "metres": "metre", "m": "metre",
    "kilometer": "kilometre", "kilometers": "kilometre",
    "kilometres": "kilometre", "km": "kilometre",
    "inches": "inch", "in": "inch",
    "feet": "foot", "ft": "foot",
    "yards": "yard", "yd": "yard",
    "miles": "mile", "mi": "mile",
    "c": "celsius", "deg_c": "celsius",
    "f": "fahrenheit", "deg_f": "fahrenheit",
}

VOLUME_UNITS = list(US_UNIT_TO_ML.keys())
WEIGHT_UNITS = list(UNIT_TO_GRAMS.keys())
LENGTH_UNITS = list(UNIT_TO_MM.keys())
TEMPERATURE_UNITS = ["celsius", "fahrenheit"]
ALLOWED_UNITS = VOLUME_UNITS + WEIGHT_UNITS + LENGTH_UNITS + TEMPERATURE_UNITS


class UnitDomain(enum.Enum):
    """Allowed domains of units that can be converted."""

    WEIGHT = "weight"
    VOLUME = "volume"
    LENGTH = "length"
    TEMPERATURE = "temperature"


def _normalize_unit(unit: str) -> str:
    cleaned = unit.strip().lower()
    return UNIT_ALIASES.get(cleaned, cleaned)


def _get_unit_domain(unit: str) -> UnitDomain | None:
    if unit in WEIGHT_UNITS:
        return UnitDomain.WEIGHT
    if unit in VOLUME_UNITS:
        return UnitDomain.VOLUME
    if unit in LENGTH_UNITS:
        return UnitDomain.LENGTH
    if unit in TEMPERATURE_UNITS:
        return UnitDomain.TEMPERATURE
    return None


def _parse_amount(amount: str) -> float:
    """Parse a fractional or decimal amount string to a float."""
    amount = amount.strip()
    if " " in amount:
        whole_part, frac_part = amount.split(" ", 1)
        num, den = frac_part.split("/")
        return float(whole_part) + float(num) / float(den)
    if "/" in amount:
        num, den = amount.split("/")
        return float(num) / float(den)
    return float(amount)


class UnitConverterTool(BaseTool):
    """Tool for converting quantities between common volume, weight, length, and temperature units."""

    name = "unit_convert"
    description = (
        "Convert quantities between volume units (ml, dl, litre/liter, pint, quart, gallon, "
        "fluid_ounce, cup, tablespoon, teaspoon), weight units (milligram, gram, kilogram, "
        "ounce, pound, stone), length units (millimetre, centimetre, metre, kilometre, "
        "inch, foot, yard, mile), and temperature units (celsius, fahrenheit). "
        "Automatically uses GB/UK Imperial volume units when Home Assistant is configured for GB/UK. "
        "Supports fractional amounts like '1/8' or '1 1/2'. "
        "Always use this tool for unit conversions instead of calculating manually."
    )
    prompt_description = None

    parameters = vol.Schema(
        {
            vol.Required(
                "amount",
                description="The quantity to convert. Can be a number or fraction, e.g. '1/8', '2.5', or '1 1/2'.",
            ): str,
            vol.Required(
                "from_unit",
                description=(
                    "Unit to convert from. Volume: ml, dl, litre, pint, quart, gallon, "
                    "fluid_ounce, cup, tablespoon, teaspoon (also supports us_pint, imperial_pint, etc.). "
                    "Weight: milligram, gram, kilogram, ounce, pound, stone. "
                    "Length: millimetre, centimetre, metre, kilometre, inch, foot, yard, mile. "
                    "Temperature: celsius, fahrenheit."
                ),
            ): str,
            vol.Required(
                "to_unit",
                description=(
                    "Unit to convert to. Volume: ml, dl, litre, pint, quart, gallon, "
                    "fluid_ounce, cup, tablespoon, teaspoon. "
                    "Weight: milligram, gram, kilogram, ounce, pound, stone. "
                    "Length: millimetre, centimetre, metre, kilometre, inch, foot, yard, mile. "
                    "Temperature: celsius, fahrenheit."
                ),
            ): str,
        },
    )

    annotations = llm.ToolAnnotations(
        read_only=True,
        destructive=False,
        idempotent=True,
        open_world=False,
    )

    async def async_call(
        self,
        hass: HomeAssistant,
        tool_input: llm.ToolInput,
        llm_context: llm.LLMContext,
    ) -> ToolResult:
        """Execute the unit conversion and return the result."""
        amount_str = str(tool_input.tool_args["amount"])
        from_unit = _normalize_unit(tool_input.tool_args["from_unit"])
        to_unit = _normalize_unit(tool_input.tool_args["to_unit"])

        _LOGGER.debug("Unit converter: %s %s -> %s", amount_str, from_unit, to_unit)

        try:
            amount = _parse_amount(amount_str)
        except (ValueError, ZeroDivisionError):
            return ToolResult(
                data={
                    "error": (
                        f"Could not parse amount '{amount_str}'. "
                        "Use a number or fraction like '1/8', '2.5', or '1 1/2'."
                    ),
                },
                error=True,
            )

        from_domain = _get_unit_domain(from_unit)
        to_domain = _get_unit_domain(to_unit)

        if not from_domain:
            return ToolResult(
                data={"error": f"Unknown unit '{from_unit}'. Allowed: {', '.join(ALLOWED_UNITS)}."},
                error=True,
            )
        if not to_domain:
            return ToolResult(
                data={"error": f"Unknown unit '{to_unit}'. Allowed: {', '.join(ALLOWED_UNITS)}."},
                error=True,
            )

        if to_domain != from_domain:
            return ToolResult(
                data={
                    "error": (
                        f"Cannot convert between '{from_unit}' and '{to_unit}'. "
                        "Both units must be the same type."
                    ),
                },
                error=True,
            )

        is_gb = (hass.config.country or "").upper() in GB_COUNTRY_CODES

        if from_unit == to_unit:
            result = amount
        elif from_domain == UnitDomain.VOLUME:
            volume_table = {**US_UNIT_TO_ML, **(GB_VOLUME_OVERRIDES if is_gb else {})}
            base_value = amount * volume_table[from_unit]
            result = base_value / volume_table[to_unit]
        elif from_domain == UnitDomain.WEIGHT:
            base_value = amount * UNIT_TO_GRAMS[from_unit]
            result = base_value / UNIT_TO_GRAMS[to_unit]
        elif from_domain == UnitDomain.LENGTH:
            base_value = amount * UNIT_TO_MM[from_unit]
            result = base_value / UNIT_TO_MM[to_unit]
        elif from_domain == UnitDomain.TEMPERATURE:
            if from_unit == "celsius" and to_unit == "fahrenheit":
                result = (amount * 9 / 5) + 32
            else:
                result = (amount - 32) * 5 / 9
        else:
            result = amount

        return ToolResult(
            data={
                "value": round(result, 4),
                "from_unit": from_unit,
                "to_unit": to_unit,
                "volume_standard": (
                    "GB/UK Imperial"
                    if (from_domain == UnitDomain.VOLUME and is_gb)
                    else "US Customary"
                    if from_domain == UnitDomain.VOLUME
                    else None
                ),
            }
        )
