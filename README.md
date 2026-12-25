# DALION for Home Assistant

Home Assistant integration for the [DALION](https://www.bacmove.com) DALI gateway
by Technologies BACMOVE Inc.

The DALION and Home Assistant use the same MQTT broker. The integration finds
each DALION by itself and adds, with the names configured in the DALION:

| DALION | Home Assistant |
| --- | --- |
| DALI lamps, groups, channels | Lights: on/off, brightness, colour temperature (DT8 Tc), DALI scenes as effects |
| Lamp failures | Binary sensors (problem, diagnostic) |
| Occupancy sensors | Binary sensors (occupancy) |
| Light sensors | Sensors (illuminance, lx) |
| Push buttons | Events: press, release, short press, long press start, long press stop |
| Commanders | Switches: on starts the commander, off stops it |

States are updated as soon as they change.

## Requirements

- The [MQTT integration](https://www.home-assistant.io/integrations/mqtt/) of
  Home Assistant, connected to a broker (for example the Mosquitto add-on).
- A DALION connected to the same broker (Settings, MQTT), with
  **Discovery Mode** set to **DALION Integration**.

## Installation

Copy `custom_components/dalion` to the `custom_components` folder of the Home
Assistant configuration, then restart Home Assistant.

## Setup

A DALION connected to the broker is found automatically: open **Settings,
Devices & services** and choose **Configure** on the discovered DALION. A
DALION can also be added with **Add integration, DALION** and its base topic
(`dalion/<serial number>` by default).

When a DALION was used before with the Discovery Mode **Home Assistant**, the
integration removes the entities created by the MQTT integration for it, to
avoid duplicates.

## License

MIT License
