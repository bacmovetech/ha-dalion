"""Fixtures of the DALION tests."""

from collections.abc import AsyncGenerator
from unittest.mock import MagicMock, patch

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
)

from custom_components.dalion.const import CONF_BASE_TOPIC, CONF_SERIAL_NUMBER, DOMAIN
from homeassistant.core import HomeAssistant

from .const import BASE, MESSAGES, SERIAL

pytest_plugins = "pytest_homeassistant_custom_component"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load the custom integration in every test."""


@pytest.fixture
def expected_lingering_timers() -> bool:
    """The MQTT integration of Home Assistant keeps its periodic timer after the tests."""
    return True


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """A configured DALION."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="DALION",
        unique_id=SERIAL,
        data={CONF_BASE_TOPIC: BASE, CONF_SERIAL_NUMBER: SERIAL},
    )


@pytest.fixture
async def loaded_entry(
    hass: HomeAssistant, mqtt_mock: MagicMock, config_entry: MockConfigEntry
) -> AsyncGenerator[MockConfigEntry]:
    """A DALION set up, with its retained messages received."""
    config_entry.add_to_hass(hass)
    with patch("custom_components.dalion.GENERIC_DISCOVERY_COLLECT_S", 0):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()
    for topic, payload in MESSAGES:
        async_fire_mqtt_message(hass, topic, payload, retain=True)
    await hass.async_block_till_done()
    mqtt_mock.async_publish.reset_mock()
    yield config_entry
