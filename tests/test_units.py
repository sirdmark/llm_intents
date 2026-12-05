"""Tests for the unit converter tool."""

from unittest.mock import MagicMock

import pytest
from homeassistant.helpers import llm

from custom_components.llm_intents.unit_converter import UnitConverterTool


@pytest.fixture
def mock_hass():
    """Return a mock Home Assistant instance."""
    hass = MagicMock()
    hass.config.country = "US"
    return hass


@pytest.fixture
def mock_context():
    """Return a mock LLM context."""
    return MagicMock(spec=llm.LLMContext)


@pytest.mark.asyncio
async def test_gb_imperial_volume_conversion(mock_hass, mock_context):
    """Test automatic GB/UK Imperial volume conversion when country is GB or UK."""
    tool = UnitConverterTool()

    for country_code in ("GB", "UK"):
        mock_hass.config.country = country_code
        tool_input = llm.ToolInput(
            tool_name="unit_convert",
            tool_args={"amount": "4", "from_unit": "pint", "to_unit": "litre"},
        )
        result = await tool.async_call(mock_hass, tool_input, mock_context)
        assert not result.error
        assert result.data["value"] == 2.273
        assert result.data["volume_standard"] == "GB/UK Imperial"


@pytest.mark.asyncio
async def test_us_volume_conversion(mock_hass, mock_context):
    """Test default US Customary volume conversion."""
    mock_hass.config.country = "US"
    tool = UnitConverterTool()
    tool_input = llm.ToolInput(
        tool_name="unit_convert",
        tool_args={"amount": "4", "from_unit": "pint", "to_unit": "liter"},
    )
    result = await tool.async_call(mock_hass, tool_input, mock_context)
    assert not result.error
    assert result.data["value"] == 1.8927
    assert result.data["volume_standard"] == "US Customary"


@pytest.mark.asyncio
async def test_explicit_imperial_and_us_units(mock_hass, mock_context):
    """Test converting explicitly between US and Imperial units."""
    mock_hass.config.country = "US"
    tool = UnitConverterTool()
    tool_input = llm.ToolInput(
        tool_name="unit_convert",
        tool_args={"amount": "1", "from_unit": "uk_pint", "to_unit": "us_pint"},
    )
    result = await tool.async_call(mock_hass, tool_input, mock_context)
    assert not result.error
    assert result.data["value"] == 1.2009


@pytest.mark.asyncio
async def test_length_conversion_and_aliases(mock_hass, mock_context):
    """Test length conversions and unit aliases."""
    tool = UnitConverterTool()
    tool_input = llm.ToolInput(
        tool_name="unit_convert",
        tool_args={"amount": "1 1/2", "from_unit": "miles", "to_unit": "km"},
    )
    result = await tool.async_call(mock_hass, tool_input, mock_context)
    assert not result.error
    assert result.data["value"] == 2.414
    assert result.data["volume_standard"] is None
