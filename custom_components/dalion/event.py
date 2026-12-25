"""Events of a DALION: push buttons."""

from __future__ import annotations

from pydalionapimqtt import Dalion, DalionButton, DalionUpdate, UpdateType
from pydalionapimqtt.const import BUTTON_EVENT_TYPES

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DalionConfigEntry
from .entity import DalionBaseEntity, async_setup_dalion_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DalionConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the push buttons of the DALION."""
    async_setup_dalion_entities(entry, async_add_entities, DalionButton, DalionButtonEntity)


class DalionButtonEntity(DalionBaseEntity[DalionButton], EventEntity):
    """A push button instance: press, release, short press, long press start / stop."""

    _attr_device_class = EventDeviceClass.BUTTON

    def __init__(self, dalion: Dalion, item: DalionButton) -> None:
        """Initialize."""
        super().__init__(dalion, item)
        self._attr_event_types = list(BUTTON_EVENT_TYPES)

    @callback
    def _handle_update(self, update: DalionUpdate) -> None:
        if update.type is UpdateType.EVENT and update.value in BUTTON_EVENT_TYPES:
            self._trigger_event(update.value)
        self.async_write_ha_state()
