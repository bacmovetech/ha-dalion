"""Messages of a DALION in the discovery mode DALION Integration."""

import json

SERIAL = "1234567890"
BASE = f"dalion/{SERIAL}"
NODE = f"dalion_{SERIAL}"

INFO = json.dumps(
    {
        "model": "DALION-4",
        "serial_number": SERIAL,
        "firmware": "2.64.2",
        "hostname": "DALION",
        "ip": "192.0.2.10",
    }
)


def _config(key: str, name: str, **extra: object) -> tuple[str, str]:
    return f"{BASE}/config/{key}", json.dumps({"name": name, **extra})


def _light_state(on: bool, brightness: int, mireds: int | None = None) -> str:
    state: dict[str, object] = {"state": "ON" if on else "OFF", "brightness": brightness}
    if mireds is not None:
        state |= {"color_mode": "color_temp", "color_temp": mireds}
    else:
        state["color_mode"] = "brightness"
    return json.dumps(state)


MESSAGES: list[tuple[str, str]] = [
    (f"{BASE}/status", "online"),
    (f"{BASE}/info", INFO),
    # DT8 Tc lamp with scenes, group, channel
    _config(
        "c4_lamp0",
        "Desk",
        min_mirs=153,
        max_mirs=370,
        effect=True,
        fx_list=["Scene 0", "Scene 2"],
    ),
    (f"{BASE}/c4/lamp/0/state", _light_state(True, 500, 250)),
    _config("c4_group1", "Corridor"),
    (f"{BASE}/c4/group/1/state", _light_state(False, 0)),
    _config("c4_all", "Channel 4"),
    (f"{BASE}/c4/all/state", _light_state(True, 500)),
    # inputs, commander
    _config("c4_lamp0_failure", "Desk Failure"),
    (f"{BASE}/c4/lamp/0/failure", "OFF"),
    _config("c4_input0_occupancy", "Room Occupancy"),
    (f"{BASE}/c4/input/0/occupancy", "ON"),
    _config("c4_input0_illuminance", "Room Illuminance"),
    (f"{BASE}/c4/input/0/illuminance", "350"),
    _config("c4_input2_button0", "Wall Button 0"),
    _config("commander9", "Evening"),
    (f"{BASE}/commander/9/state", "OFF"),
]
