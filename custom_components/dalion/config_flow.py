"""Config flow of the DALION integration."""

from __future__ import annotations

import asyncio
import contextlib
from typing import Any

from pydalionapimqtt import DeviceInfo, PayloadError, base_topic_from_info_topic, parse_info
import voluptuous as vol

from homeassistant.components import mqtt
from homeassistant.components.mqtt import ReceiveMessage
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.core import callback
from homeassistant.helpers.service_info.mqtt import MqttServiceInfo

from .const import CONF_BASE_TOPIC, CONF_SERIAL_NUMBER, DOMAIN, INFO_TIMEOUT_S


class DalionConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for a DALION."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self._info: DeviceInfo | None = None
        self._base_topic: str | None = None

    async def async_step_mqtt(self, discovery_info: MqttServiceInfo) -> ConfigFlowResult:
        """Handle a DALION found by its ``<base>/info`` message."""
        base_topic = base_topic_from_info_topic(discovery_info.topic)
        if base_topic is None or not discovery_info.payload:
            return self.async_abort(reason="invalid_discovery_info")
        try:
            info = parse_info(discovery_info.payload)
        except PayloadError:
            return self.async_abort(reason="invalid_discovery_info")

        await self.async_set_unique_id(info.serial_number)
        self._abort_if_unique_id_configured(updates={CONF_BASE_TOPIC: base_topic})

        self._info = info
        self._base_topic = base_topic
        self.context["title_placeholders"] = {"name": info.hostname}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm a discovered DALION."""
        assert self._info is not None
        if user_input is not None:
            return self._async_create_entry()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={
                "name": self._info.hostname,
                "model": self._info.model,
                "serial_number": self._info.serial_number,
            },
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Add a DALION by its base topic."""
        try:
            if not mqtt.is_connected(self.hass):
                return self.async_abort(reason="mqtt_not_connected")
        except KeyError:
            return self.async_abort(reason="mqtt_not_configured")

        errors: dict[str, str] = {}
        if user_input is not None:
            base_topic = user_input[CONF_BASE_TOPIC].strip().rstrip("/")
            info = await self._async_read_info(base_topic) if base_topic else None
            if info is None:
                errors["base"] = "no_device"
            else:
                await self.async_set_unique_id(info.serial_number)
                self._abort_if_unique_id_configured(updates={CONF_BASE_TOPIC: base_topic})
                self._info = info
                self._base_topic = base_topic
                return self._async_create_entry()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_BASE_TOPIC, default="dalion/"): str}),
            errors=errors,
        )

    async def _async_read_info(self, base_topic: str) -> DeviceInfo | None:
        """Wait for the retained ``<base>/info`` message."""
        future: asyncio.Future[DeviceInfo] = self.hass.loop.create_future()

        @callback
        def message_received(msg: ReceiveMessage) -> None:
            if future.done():
                return
            with contextlib.suppress(PayloadError):
                future.set_result(parse_info(msg.payload))

        unsubscribe = await mqtt.async_subscribe(self.hass, f"{base_topic}/info", message_received)
        try:
            return await asyncio.wait_for(future, INFO_TIMEOUT_S)
        except TimeoutError:
            return None
        finally:
            unsubscribe()

    def _async_create_entry(self) -> ConfigFlowResult:
        assert self._info is not None and self._base_topic is not None
        return self.async_create_entry(
            title=self._info.hostname,
            data={
                CONF_BASE_TOPIC: self._base_topic,
                CONF_SERIAL_NUMBER: self._info.serial_number,
            },
        )
