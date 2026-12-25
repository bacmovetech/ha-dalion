"""Lights of a DALION: lamps, DALI groups and channels (broadcast)."""

from __future__ import annotations

from typing import Any

from pydalionapimqtt import Dalion, DalionLight, DalionUpdate, UpdateType

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DalionConfigEntry
from .const import DOMAIN

BRIGHTNESS_SCALE = 1000
SCENE_PREFIX = "Scene "


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DalionConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a light entity for every light with a description."""
    dalion = entry.runtime_data
    added: set[str] = set()

    @callback
    def add(lights: list[DalionLight]) -> None:
        new = [light for light in lights if light.key not in added and light.config]
        added.update(light.key for light in new)
        if new:
            async_add_entities(DalionLightEntity(dalion, light) for light in new)

    @callback
    def on_update(update: DalionUpdate) -> None:
        # entities are added with their description (configured name)
        if update.type is UpdateType.CONFIG:
            entity = dalion.get(update.ref) if update.ref is not None else None
            if isinstance(entity, DalionLight):
                add([entity])

    add(dalion.lights)
    entry.async_on_unload(dalion.add_listener(on_update))


def _to_ha_brightness(value: int) -> int:
    return round(value * 255 / BRIGHTNESS_SCALE)


def _to_dalion_brightness(value: int) -> int:
    return round(value * BRIGHTNESS_SCALE / 255)


def _kelvin_mireds(value: int) -> int:
    """Kelvin to mireds and mireds to kelvin."""
    return round(1_000_000 / value)


class DalionLightEntity(LightEntity):
    """A lamp, a DALI group or a channel of a DALION."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, dalion: Dalion, light: DalionLight) -> None:
        """Initialize."""
        self._dalion = dalion
        self._light = light
        self._attr_unique_id = light.unique_id
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, dalion.serial_number)})

    @property
    def name(self) -> str:
        """Configured name of the light."""
        return self._light.name

    @property
    def available(self) -> bool:
        """Return True when the DALION is online and the light state known."""
        return (
            self._light.available
            and self._light.state is not None
            and self._dalion.get(self._light.ref) is self._light
        )

    @property
    def supported_color_modes(self) -> set[ColorMode]:
        """Colour temperature for DT8 Tc lights, else brightness."""
        if self._light.supports_color_temp:
            return {ColorMode.COLOR_TEMP}
        return {ColorMode.BRIGHTNESS}

    @property
    def color_mode(self) -> ColorMode:
        """Current colour mode."""
        return next(iter(self.supported_color_modes))

    @property
    def supported_features(self) -> LightEntityFeature:
        """Scenes as effects."""
        return LightEntityFeature.EFFECT if self._light.scenes else LightEntityFeature(0)

    @property
    def effect_list(self) -> list[str] | None:
        """DALI scenes programmed in the light."""
        return [f"{SCENE_PREFIX}{scene}" for scene in self._light.scenes] or None

    @property
    def min_color_temp_kelvin(self) -> int:
        """Warmest colour temperature."""
        max_mireds = self._light.max_mireds
        return _kelvin_mireds(max_mireds) if max_mireds else super().min_color_temp_kelvin

    @property
    def max_color_temp_kelvin(self) -> int:
        """Coolest colour temperature."""
        min_mireds = self._light.min_mireds
        return _kelvin_mireds(min_mireds) if min_mireds else super().max_color_temp_kelvin

    @property
    def is_on(self) -> bool | None:
        """Return True when on."""
        return self._light.is_on

    @property
    def brightness(self) -> int | None:
        """Brightness, 0 to 255."""
        value = self._light.brightness
        return _to_ha_brightness(value) if value is not None else None

    @property
    def color_temp_kelvin(self) -> int | None:
        """Colour temperature of DT8 Tc lights."""
        mireds = self._light.color_temp
        return _kelvin_mireds(mireds) if mireds else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, set the brightness or the colour temperature, or recall a scene."""
        effect = kwargs.get(ATTR_EFFECT)
        if effect is not None and effect.startswith(SCENE_PREFIX):
            await self._light.async_recall_scene(int(effect.removeprefix(SCENE_PREFIX)))
            return
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        kelvin = kwargs.get(ATTR_COLOR_TEMP_KELVIN)
        await self._light.async_turn_on(
            brightness=_to_dalion_brightness(brightness) if brightness is not None else None,
            color_temp=_kelvin_mireds(kelvin) if kelvin else None,
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off."""
        await self._light.async_turn_off()

    async def async_added_to_hass(self) -> None:
        """Follow the changes of the light and of the DALION availability."""

        @callback
        def on_update(update: DalionUpdate) -> None:
            if update.type is UpdateType.AVAILABILITY or update.ref == self._light.ref:
                self.async_write_ha_state()

        self.async_on_remove(self._dalion.add_listener(on_update))
