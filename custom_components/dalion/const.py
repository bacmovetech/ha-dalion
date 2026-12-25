"""Constants of the DALION integration."""

import logging
from typing import Final

DOMAIN: Final = "dalion"
LOGGER = logging.getLogger(__package__)

CONF_BASE_TOPIC: Final = "base_topic"
CONF_SERIAL_NUMBER: Final = "serial_number"

MANUFACTURER: Final = "BACMOVE"
GENERIC_DISCOVERY_PREFIX: Final = "homeassistant"
"""Prefix of the generic MQTT discovery configs removed at setup."""

INFO_TIMEOUT_S: Final = 5
GENERIC_DISCOVERY_COLLECT_S: Final = 3
