"""Binary sensors of a DALION: lamp failures and occupancy sensors."""

from __future__ import annotations

from pydalionapimqtt import Dalion, DalionBinarySensor, EntityKind

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DalionConfigEntry
from .entity import DalionBaseEntity, async_setup_dalion_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DalionConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the lamp failures and the occupancy sensors of the DALION."""
    async_setup_dalion_entities(
        entry, async_add_entities, DalionBinarySensor, DalionBinarySensorEntity
    )


class DalionBinarySensorEntity(DalionBaseEntity[DalionBinarySensor], BinarySensorEntity):
    """A lamp failure (problem) or an occupancy sensor."""

    def __init__(self, dalion: Dalion, item: DalionBinarySensor) -> None:
        """Initialize."""
        super().__init__(dalion, item)
        if item.ref.kind is EntityKind.LAMP_FAILURE:
            self._attr_device_class = BinarySensorDeviceClass.PROBLEM
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        else:
            self._attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    def _has_state(self) -> bool:
        return self._item.is_on is not None

    @property
    def is_on(self) -> bool | None:
        """Failure / occupied."""
        return self._item.is_on
