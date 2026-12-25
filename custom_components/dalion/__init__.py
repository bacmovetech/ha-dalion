"""The DALION integration: DALI lights of a DALION through MQTT."""

from __future__ import annotations

import asyncio
from typing import Any

from pydalionapimqtt import Dalion, DalionUpdate, DeviceInfo, UpdateType

from homeassistant.components import mqtt
from homeassistant.components.mqtt import ReceiveMessage
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr

from .const import (
    CONF_BASE_TOPIC,
    CONF_SERIAL_NUMBER,
    DOMAIN,
    GENERIC_DISCOVERY_COLLECT_S,
    GENERIC_DISCOVERY_PREFIX,
    LOGGER,
    MANUFACTURER,
)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.EVENT,
    Platform.LIGHT,
    Platform.SENSOR,
    Platform.SWITCH,
]

type DalionConfigEntry = ConfigEntry[Dalion]


async def async_setup_entry(hass: HomeAssistant, entry: DalionConfigEntry) -> bool:
    """Set up a DALION from a config entry."""
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT integration not available")

    async def publish(topic: str, payload: str, qos: int, retain: bool) -> None:
        await mqtt.async_publish(hass, topic, payload, qos, retain)

    async def subscribe(topic: str, msg_callback: Any) -> Any:
        @callback
        def message_received(msg: ReceiveMessage) -> None:
            msg_callback(msg.topic, msg.payload)

        return await mqtt.async_subscribe(hass, topic, message_received)

    async def unsubscribe(handle: Any) -> None:
        handle()

    serial_number: str = entry.data[CONF_SERIAL_NUMBER]
    dalion = Dalion(entry.data[CONF_BASE_TOPIC], serial_number, publish, subscribe, unsubscribe)
    entry.runtime_data = dalion

    device_registry = dr.async_get(hass)
    device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, serial_number)},
        manufacturer=MANUFACTURER,
        name=entry.title,
        serial_number=serial_number,
    )

    @callback
    def update_device(update: DalionUpdate) -> None:
        """Model, firmware and address from ``<base>/info``."""
        if update.type is not UpdateType.INFO:
            return
        info: DeviceInfo = update.value
        device_registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, serial_number)},
            manufacturer=MANUFACTURER,
            model=info.model,
            sw_version=info.firmware,
            configuration_url=f"http://{info.ip}",
        )

    entry.async_on_unload(dalion.add_listener(update_device))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await dalion.start()
    entry.async_on_unload(dalion.stop)

    entry.async_create_background_task(
        hass,
        _async_remove_generic_discovery(hass, serial_number),
        f"{DOMAIN} remove generic discovery {serial_number}",
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: DalionConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_remove_generic_discovery(hass: HomeAssistant, serial_number: str) -> None:
    """Delete the generic MQTT discovery configs of this DALION.

    In its Home Assistant discovery mode, the DALION publishes retained
    configs under ``homeassistant/``, and the MQTT integration creates
    entities from them. With this integration (discovery mode DALION
    Integration) they would duplicate the entities: delete those left by a
    previous mode.
    """
    topics: set[str] = set()

    @callback
    def message_received(msg: ReceiveMessage) -> None:
        if msg.retain and msg.payload:
            topics.add(msg.topic)

    unsubscribe = await mqtt.async_subscribe(
        hass,
        f"{GENERIC_DISCOVERY_PREFIX}/+/dalion_{serial_number}/+/config",
        message_received,
    )
    await asyncio.sleep(GENERIC_DISCOVERY_COLLECT_S)
    unsubscribe()

    for topic in sorted(topics):
        await mqtt.async_publish(hass, topic, "", 0, True)
    if topics:
        LOGGER.info(
            "Removed %d generic MQTT discovery configs of DALION %s; set its Discovery "
            "Mode to DALION Integration so that they are not published again",
            len(topics),
            serial_number,
        )
