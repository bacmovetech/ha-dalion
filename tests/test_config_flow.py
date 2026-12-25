"""Tests of the config flow."""

import asyncio
from unittest.mock import MagicMock, patch

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
)

from custom_components.dalion.const import CONF_BASE_TOPIC, CONF_SERIAL_NUMBER, DOMAIN
from homeassistant.config_entries import SOURCE_MQTT, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.mqtt import MqttServiceInfo

from .const import BASE, INFO, SERIAL


def _discovery(topic: str = f"{BASE}/info", payload: str = INFO) -> MqttServiceInfo:
    return MqttServiceInfo(
        topic=topic,
        payload=payload,
        qos=0,
        retain=True,
        subscribed_topic="dalion/+/info",
        timestamp=None,  # type: ignore[arg-type]
    )


async def test_mqtt_discovery_creates_the_entry(hass: HomeAssistant) -> None:
    """A DALION found by its info message is added after confirmation."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_MQTT}, data=_discovery()
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"] == {
        "name": "DALION",
        "model": "DALION-4",
        "serial_number": SERIAL,
    }

    with patch("custom_components.dalion.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "DALION"
    assert result["data"] == {CONF_BASE_TOPIC: BASE, CONF_SERIAL_NUMBER: SERIAL}
    assert result["result"].unique_id == SERIAL


async def test_mqtt_discovery_rejects_invalid_messages(hass: HomeAssistant) -> None:
    """A message that is not a DALION info aborts."""
    for discovery in (_discovery(payload="not json"), _discovery(payload="")):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_MQTT}, data=discovery
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "invalid_discovery_info"


async def test_mqtt_discovery_updates_the_base_topic(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    """A configured DALION found on a new base topic keeps one entry."""
    config_entry.add_to_hass(hass)
    with patch("custom_components.dalion.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_MQTT}, data=_discovery(topic="site/a/info")
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert config_entry.data[CONF_BASE_TOPIC] == "site/a"


async def test_user_flow(hass: HomeAssistant, mqtt_mock: MagicMock) -> None:
    """A DALION with a custom base topic (not discovered) added by its base topic."""
    base = "site/building-a"
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    async def answer_later() -> None:
        await asyncio.sleep(0.2)
        async_fire_mqtt_message(hass, f"{base}/info", "not json")
        async_fire_mqtt_message(hass, f"{base}/info", INFO)
        async_fire_mqtt_message(hass, f"{base}/info", INFO)

    task = asyncio.create_task(answer_later())
    with patch("custom_components.dalion.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_BASE_TOPIC: f" {base}/ "}
        )
    await task
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "DALION"
    assert result["data"] == {CONF_BASE_TOPIC: base, CONF_SERIAL_NUMBER: SERIAL}


async def test_user_flow_without_answer(hass: HomeAssistant, mqtt_mock: MagicMock) -> None:
    """No DALION on the base topic: the form shows an error."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    with patch("custom_components.dalion.config_flow.INFO_TIMEOUT_S", 0.05):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_BASE_TOPIC: "dalion/0000000000"}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "no_device"}


async def test_user_flow_mqtt_not_connected(hass: HomeAssistant, mqtt_mock: MagicMock) -> None:
    """The MQTT integration is configured but not connected."""
    with patch("custom_components.dalion.config_flow.mqtt.is_connected", return_value=False):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "mqtt_not_connected"


async def test_user_flow_needs_mqtt(hass: HomeAssistant) -> None:
    """Without the MQTT integration, the user flow aborts."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "mqtt_not_configured"
