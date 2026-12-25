# DALION for Home Assistant

Home Assistant integration for the [DALION](https://www.bacmove.com) DALI gateway
by Technologies BACMOVE Inc.

The DALION and Home Assistant use the same MQTT broker. The integration finds
each DALION by itself and adds its lamps, groups, sensors, push buttons and
commanders, with the names configured in the DALION. States are updated as
soon as they change.

The DALION user manual describes the complete setup with Home Assistant:
[English](https://docs.bacmove.com/docs/dalion/en/integration-home-assistant),
[français](https://docs.bacmove.com/docs/dalion/fr/integration-home-assistant).

## Requirements

- A DALION with firmware 2.65.0 or later, which has the **Discovery Mode**
  setting (**Settings, MQTT** in the DALION web interface).
- An MQTT broker, for example the Mosquitto broker app of Home Assistant.
- The [MQTT integration](https://www.home-assistant.io/integrations/mqtt/) of
  Home Assistant, connected to this broker.

## Setting up the DALION

In the DALION web interface, open **Settings, MQTT**:

1. Set **Enable**, then enter the **Broker**, **Broker Port**, **Username** and
   **Password** of the broker.
2. Set **Discovery Mode** to **DALION Integration**.
3. Leave **Base Topic** empty (`dalion/<serial number>`), or note it if you set
   one.
4. Save.

In the **DALION Integration** mode, the DALION publishes the description of its
entities under its own base topic (`<base>/config/<entity>`), for this
integration only. The **Home Assistant** mode is for Home Assistant without
this integration: the MQTT integration then creates the entities by itself.

## Installation

### Marketplace (Home Assistant 2026.11 and later)

1. Open **Settings, Marketplace**.
2. Select **Add from link** in the upper-right corner, enter
   `bacmovetech/ha-dalion`, then select **Add**. The Marketplace asks you to
   connect GitHub the first time.
3. Open **DALION** in the list, select **Install**, then restart Home Assistant.

Updates then appear in **Settings, Updates**. Once the integration is in the
Marketplace catalog, you can also find it by searching for DALION, without
**Add from link**.

### HACS (before Home Assistant 2026.11)

Add `https://github.com/bacmovetech/ha-dalion` as a custom repository of type
**Integration**, install **DALION**, then restart Home Assistant.

### Manual

Copy `custom_components/dalion` to the `custom_components` folder of the Home
Assistant configuration, then restart Home Assistant.

## Adding the DALION

A DALION connected to the broker is found automatically. Open **Settings,
Devices & services** and select **Add** on the discovered DALION.

To add it by hand, select **Add integration**, **DALION**, and enter its base
topic.

Each DALION is a device with its model, firmware version and a link to its web
interface.

## Entities

| DALION | Home Assistant |
| --- | --- |
| DALI lamps, groups, channels | Lights: on/off, brightness, colour temperature (DT8 Tc), DALI scenes as effects |
| Lamp failures | Binary sensors (problem, diagnostic) |
| Occupancy sensors | Binary sensors (occupancy) |
| Light sensors | Sensors (illuminance, lx) |
| Push buttons | Events: press, release, short press, long press start, long press stop |
| Commanders | Switches: on starts the commander, off stops it |

The entities follow the configuration of the DALION: a lamp or input added or
renamed in the DALION is added or renamed in Home Assistant. An entity removed
from the DALION becomes unavailable; delete it in **Settings, Entities** if it
is not used any more. When the DALION is disconnected from the broker, its
entities are unavailable.

## Moving from the Home Assistant Discovery Mode

A DALION used with the Discovery Mode **Home Assistant** has entities created
by the MQTT integration. To move to this integration:

1. Set the Discovery Mode of the DALION to **DALION Integration** and save.
2. Install this integration and add the DALION.

When the DALION is added, the integration deletes the descriptions left by the
previous mode on the broker. The MQTT integration then removes its entities, so
that there are no duplicates.

The entities of the integration are new entities. Their entity IDs can get a
suffix, for example `light.dalion_220_lamp_4_00_2`. Update the automations,
scripts and dashboards that used the previous entities, or rename the entity
IDs in **Settings, Entities**.

## License

MIT License
