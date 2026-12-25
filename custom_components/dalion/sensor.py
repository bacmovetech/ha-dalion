"""Sensors of a DALION: light sensors (illuminance)."""

from __future__ import annotations

from pydalionapimqtt import DalionIlluminanceSensor

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import LIGHT_LUX
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DalionConfigEntry
from .entity import DalionBaseEntity, async_setup_dalion_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DalionConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the light sensors of the DALION."""
    async_setup_dalion_entities(
        entry, async_add_entities, DalionIlluminanceSensor, DalionIlluminanceEntity
    )


class DalionIlluminanceEntity(DalionBaseEntity[DalionIlluminanceSensor], SensorEntity):
    """A light sensor."""

    _attr_device_class = SensorDeviceClass.ILLUMINANCE
    _attr_native_unit_of_measurement = LIGHT_LUX
    _attr_state_class = SensorStateClass.MEASUREMENT

    def _has_state(self) -> bool:
        return self._item.illuminance is not None

    @property
    def native_value(self) -> int | None:
        """Illuminance in lux."""
        return self._item.illuminance
