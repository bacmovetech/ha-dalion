"""Lights of a DALION: lamps, DALI groups and channels (broadcast)."""

from __future__ import annotations

from typing import Any

from pydalionapimqtt import DalionLight

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_EFFECT,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DalionConfigEntry
from .entity import DalionBaseEntity, async_setup_dalion_entities

BRIGHTNESS_SCALE = 1000
SCENE_PREFIX = "Scene "


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DalionConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the lights of the DALION."""
    async_setup_dalion_entities(entry, async_add_entities, DalionLight, DalionLightEntity)


def _to_ha_brightness(value: int) -> int:
    return round(value * 255 / BRIGHTNESS_SCALE)


def _to_dalion_brightness(value: int) -> int:
    return round(value * BRIGHTNESS_SCALE / 255)


def _kelvin_mireds(value: int) -> int:
    """Kelvin to mireds and mireds to kelvin."""
    return round(1_000_000 / value)


class DalionLightEntity(DalionBaseEntity[DalionLight], LightEntity):
    """A lamp, a DALI group or a channel of a DALION."""

    def _has_state(self) -> bool:
        return self._item.state is not None

    @property
    def supported_color_modes(self) -> set[ColorMode]:
        """Colour temperature for DT8 Tc lights, else brightness."""
        if self._item.supports_color_temp:
            return {ColorMode.COLOR_TEMP}
        return {ColorMode.BRIGHTNESS}

    @property
    def color_mode(self) -> ColorMode:
        """Current colour mode."""
        return next(iter(self.supported_color_modes))

    @property
    def supported_features(self) -> LightEntityFeature:
        """Scenes as effects."""
        return LightEntityFeature.EFFECT if self._item.scenes else LightEntityFeature(0)

    @property
    def effect_list(self) -> list[str] | None:
        """DALI scenes programmed in the light."""
        return [f"{SCENE_PREFIX}{scene}" for scene in self._item.scenes] or None

    @property
    def min_color_temp_kelvin(self) -> int:
        """Warmest colour temperature."""
        max_mireds = self._item.max_mireds
        return _kelvin_mireds(max_mireds) if max_mireds else super().min_color_temp_kelvin

    @property
    def max_color_temp_kelvin(self) -> int:
        """Coolest colour temperature."""
        min_mireds = self._item.min_mireds
        return _kelvin_mireds(min_mireds) if min_mireds else super().max_color_temp_kelvin

    @property
    def is_on(self) -> bool | None:
        """Return True when on."""
        return self._item.is_on

    @property
    def brightness(self) -> int | None:
        """Brightness, 0 to 255."""
        value = self._item.brightness
        return _to_ha_brightness(value) if value is not None else None

    @property
    def color_temp_kelvin(self) -> int | None:
        """Colour temperature of DT8 Tc lights."""
        mireds = self._item.color_temp
        return _kelvin_mireds(mireds) if mireds else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on, set the brightness or the colour temperature, or recall a scene."""
        effect = kwargs.get(ATTR_EFFECT)
        if effect is not None and effect.startswith(SCENE_PREFIX):
            await self._item.async_recall_scene(int(effect.removeprefix(SCENE_PREFIX)))
            return
        brightness = kwargs.get(ATTR_BRIGHTNESS)
        kelvin = kwargs.get(ATTR_COLOR_TEMP_KELVIN)
        await self._item.async_turn_on(
            brightness=_to_dalion_brightness(brightness) if brightness is not None else None,
            color_temp=_kelvin_mireds(kelvin) if kelvin else None,
        )

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off."""
        await self._item.async_turn_off()
