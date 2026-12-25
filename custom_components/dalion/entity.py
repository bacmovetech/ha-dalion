"""Common base of the DALION entities."""

from __future__ import annotations

from collections.abc import Callable

from pydalionapimqtt import Dalion, DalionEntity, DalionUpdate, UpdateType

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN


class DalionBaseEntity[ItemT: DalionEntity](Entity):
    """An entity of a DALION, linked to the DALION device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, dalion: Dalion, item: ItemT) -> None:
        """Initialize."""
        self._dalion = dalion
        self._item = item
        self._attr_unique_id = item.unique_id
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, dalion.serial_number)})

    @property
    def name(self) -> str:
        """Name configured in the DALION."""
        return self._item.name

    @property
    def available(self) -> bool:
        """Return True when the DALION is online, the entity present, its state known."""
        return (
            self._item.available
            and self._dalion.get(self._item.ref) is self._item
            and self._has_state()
        )

    def _has_state(self) -> bool:
        """Return True when the state of the entity is known."""
        return True

    async def async_added_to_hass(self) -> None:
        """Follow the changes of the entity and of the DALION availability."""

        @callback
        def on_update(update: DalionUpdate) -> None:
            if update.type is UpdateType.AVAILABILITY or update.ref == self._item.ref:
                self._handle_update(update)

        self.async_on_remove(self._dalion.add_listener(on_update))

    @callback
    def _handle_update(self, update: DalionUpdate) -> None:
        """Write the new state."""
        self.async_write_ha_state()


@callback
def async_setup_dalion_entities[ItemT: DalionEntity](
    entry: ConfigEntry[Dalion],
    async_add_entities: AddConfigEntryEntitiesCallback,
    item_type: type[ItemT],
    create: Callable[[Dalion, ItemT], Entity],
) -> None:
    """Add an entity for every DALION entity of item_type with a description.

    The entities are added with their description, so with their configured
    name, and when new ones are described later (commissioning).
    """
    dalion = entry.runtime_data
    added: set[str] = set()

    @callback
    def add(items: list[DalionEntity]) -> None:
        new = [
            item
            for item in items
            if isinstance(item, item_type) and item.key not in added and item.config
        ]
        added.update(item.key for item in new)
        if new:
            async_add_entities(create(dalion, item) for item in new)

    @callback
    def on_update(update: DalionUpdate) -> None:
        if update.type is UpdateType.CONFIG and update.ref is not None:
            item = dalion.get(update.ref)
            if item is not None:
                add([item])

    add([item for ref in dalion.entities if (item := dalion.get(ref)) is not None])
    entry.async_on_unload(dalion.add_listener(on_update))
