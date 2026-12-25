"""Tests of the setup and of the entities."""

import asyncio
from unittest.mock import MagicMock, patch

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_mqtt_message,
)

from custom_components.dalion.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import BASE, NODE, SERIAL


def _published(mqtt_mock: MagicMock) -> list[tuple[object, ...]]:
    """Topic, payload, QoS and retain of the published messages."""
    return [c.args for c in mqtt_mock.async_publish.call_args_list]


def _entity_id(hass: HomeAssistant, domain: str, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(domain, DOMAIN, f"{NODE}_{key}")
    assert entity_id is not None, key
    return entity_id


async def test_device(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """One device per DALION, with the information of <base>/info."""
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, SERIAL), loaded_entry.entry_id
    )
    assert device is not None
    assert device.manufacturer == "BACMOVE"
    assert device.model == "DALION-4"
    assert device.sw_version == "2.64.2"
    assert device.serial_number == SERIAL
    assert device.configuration_url == "http://192.0.2.10"


async def test_lights(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """Lamp (DT8 Tc, scenes), group and channel."""
    lamp = hass.states.get(_entity_id(hass, "light", "c4_lamp0"))
    assert lamp is not None
    assert lamp.state == STATE_ON
    assert lamp.name == "DALION Desk"
    assert lamp.attributes["brightness"] == 128  # 500 / 1000
    assert lamp.attributes["color_temp_kelvin"] == 4000  # 250 mireds
    assert lamp.attributes["min_color_temp_kelvin"] == 2703  # 370 mireds
    assert lamp.attributes["max_color_temp_kelvin"] == 6536  # 153 mireds
    assert lamp.attributes["supported_color_modes"] == ["color_temp"]
    assert lamp.attributes["effect_list"] == ["Scene 0", "Scene 2"]

    group = hass.states.get(_entity_id(hass, "light", "c4_group1"))
    assert group is not None
    assert group.state == STATE_OFF
    assert group.attributes["supported_color_modes"] == ["brightness"]
    assert "effect_list" not in group.attributes

    channel = hass.states.get(_entity_id(hass, "light", "c4_all"))
    assert channel is not None
    assert channel.state == STATE_ON


async def test_light_commands(
    hass: HomeAssistant, mqtt_mock: MagicMock, loaded_entry: MockConfigEntry
) -> None:
    """Brightness 0-255 to 0-1000, kelvin to mireds, scenes as effects."""
    entity_id = _entity_id(hass, "light", "c4_lamp0")
    topic = f"{BASE}/c4/lamp/0/set"

    await hass.services.async_call(
        "light",
        "turn_on",
        {"entity_id": entity_id, "brightness": 128, "color_temp_kelvin": 4000},
        blocking=True,
    )
    await hass.services.async_call(
        "light", "turn_on", {"entity_id": entity_id, "effect": "Scene 2"}, blocking=True
    )
    await hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)
    assert _published(mqtt_mock) == [
        (topic, '{"state":"ON","brightness":502,"color_temp":250}', 0, False),
        (topic, '{"effect":"Scene 2"}', 0, False),
        (topic, '{"state":"OFF"}', 0, False),
    ]


async def test_light_state_updates(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """A new state of the DALION updates the light."""
    entity_id = _entity_id(hass, "light", "c4_group1")
    async_fire_mqtt_message(hass, f"{BASE}/c4/group/1/state", '{"state":"ON","brightness":1000}')
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes["brightness"] == 255


async def test_binary_sensors_and_sensor(
    hass: HomeAssistant, loaded_entry: MockConfigEntry
) -> None:
    """Lamp failure, occupancy and illuminance."""
    failure = hass.states.get(_entity_id(hass, "binary_sensor", "c4_lamp0_failure"))
    assert failure is not None
    assert failure.state == STATE_OFF
    assert failure.attributes["device_class"] == "problem"
    entry = er.async_get(hass).async_get(failure.entity_id)
    assert entry is not None
    assert entry.entity_category == "diagnostic"

    occupancy = hass.states.get(_entity_id(hass, "binary_sensor", "c4_input0_occupancy"))
    assert occupancy is not None
    assert occupancy.state == STATE_ON
    assert occupancy.attributes["device_class"] == "occupancy"

    illuminance = hass.states.get(_entity_id(hass, "sensor", "c4_input0_illuminance"))
    assert illuminance is not None
    assert illuminance.state == "350"
    assert illuminance.attributes["unit_of_measurement"] == "lx"
    assert illuminance.attributes["device_class"] == "illuminance"


async def test_button_events(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """A push button event of the DALION fires the event entity."""
    entity_id = _entity_id(hass, "event", "c4_input2_button0")
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNKNOWN
    assert state.attributes["event_types"] == [
        "press",
        "release",
        "short_press",
        "long_press_start",
        "long_press_stop",
    ]

    async_fire_mqtt_message(
        hass, f"{BASE}/c4/input/2/button/0/event", '{"event_type":"short_press"}'
    )
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state != STATE_UNKNOWN
    assert state.attributes["event_type"] == "short_press"


async def test_commander(
    hass: HomeAssistant, mqtt_mock: MagicMock, loaded_entry: MockConfigEntry
) -> None:
    """A commander as a switch."""
    entity_id = _entity_id(hass, "switch", "commander9")
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_OFF

    await hass.services.async_call("switch", "turn_on", {"entity_id": entity_id}, blocking=True)
    await hass.services.async_call("switch", "turn_off", {"entity_id": entity_id}, blocking=True)
    assert _published(mqtt_mock) == [
        (f"{BASE}/commander/9/set", "ON", 0, False),
        (f"{BASE}/commander/9/set", "OFF", 0, False),
    ]

    async_fire_mqtt_message(hass, f"{BASE}/commander/9/state", "ON")
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_ON


async def test_availability(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """Entities are unavailable while the DALION is offline."""
    entity_id = _entity_id(hass, "light", "c4_lamp0")
    async_fire_mqtt_message(hass, f"{BASE}/status", "offline")
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    async_fire_mqtt_message(hass, f"{BASE}/status", "online")
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_ON


async def test_new_entity_at_runtime(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """A lamp commissioned later is added with its description."""
    async_fire_mqtt_message(hass, f"{BASE}/c4/lamp/7/state", '{"state":"ON","brightness":100}')
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get_entity_id("light", DOMAIN, f"{NODE}_c4_lamp7") is None

    async_fire_mqtt_message(hass, f"{BASE}/config/c4_lamp7", '{"name":"Hall"}')
    await hass.async_block_till_done()
    state = hass.states.get(_entity_id(hass, "light", "c4_lamp7"))
    assert state is not None
    assert state.name == "DALION Hall"
    assert state.state == STATE_ON


async def test_generic_discovery_is_removed(
    hass: HomeAssistant, mqtt_mock: MagicMock, config_entry: MockConfigEntry
) -> None:
    """Retained Home Assistant discovery configs of the DALION are deleted."""
    config_entry.add_to_hass(hass)
    with patch("custom_components.dalion.GENERIC_DISCOVERY_COLLECT_S", 0.05):
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()
        topic = f"homeassistant/light/{NODE}/c4_lamp0/config"
        async_fire_mqtt_message(hass, topic, '{"name":"Desk"}', retain=True)
        async_fire_mqtt_message(
            hass, f"homeassistant/light/{NODE}/c4_lamp1/config", "", retain=True
        )
        await asyncio.sleep(0.2)
        await hass.async_block_till_done()
    assert _published(mqtt_mock) == [(topic, "", 0, True)]


async def test_setup_waits_for_mqtt(
    hass: HomeAssistant, mqtt_mock: MagicMock, config_entry: MockConfigEntry
) -> None:
    """Without a connected MQTT client, the setup is retried later."""
    config_entry.add_to_hass(hass)
    with patch("custom_components.dalion.mqtt.async_wait_for_mqtt_client", return_value=False):
        await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload(hass: HomeAssistant, loaded_entry: MockConfigEntry) -> None:
    """The entry unloads."""
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    await hass.async_block_till_done()
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
