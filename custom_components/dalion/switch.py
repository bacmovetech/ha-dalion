"""Switches of a DALION: commanders."""

from __future__ import annotations

from typing import Any

from pydalionapimqtt import DalionCommander

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DalionConfigEntry
from .entity import DalionBaseEntity, async_setup_dalion_entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DalionConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the commanders of the DALION."""
    async_setup_dalion_entities(entry, async_add_entities, DalionCommander, DalionCommanderEntity)


class DalionCommanderEntity(DalionBaseEntity[DalionCommander], SwitchEntity):
    """A commander: on while it runs; turning on starts it, off stops it."""

    _attr_icon = "mdi:script-text-play-outline"

    def _has_state(self) -> bool:
        return self._item.is_running is not None

    @property
    def is_on(self) -> bool | None:
        """Return True while the commander runs."""
        return self._item.is_running

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start the commander (nothing if it already runs)."""
        await self._item.async_start()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the commander."""
        await self._item.async_stop()
