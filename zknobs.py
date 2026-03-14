#!/usr/bin/env python3
"""zknobs - Map Midi Fighter Twister knobs to smol6 camera motion via WebSocket."""

import json
import asyncio
import websockets
import rtmidi

WS_URL = "ws://127.0.0.1:8889"

# Midi Fighter Twister CC mappings
# Fine row (bottom)
CC_X_FINE = 15
CC_Y_FINE = 14
CC_Z_FINE = 13
# Coarse row (above)
CC_X_COARSE = 11
CC_Y_COARSE = 10
CC_Z_COARSE = 9
# Rotation row (above coarse)
CC_RX = 7
CC_RY = 6
CC_RZ = 5
# Coarse rotation row (top)
CC_RX_COARSE = 3
CC_RY_COARSE = 2
CC_RZ_COARSE = 1
# Right column - clip/fog controls
CC_CLIP_RADIUS = 12
CC_MIN_NEAR = 8
CC_FOG = 4
CC_SPARE = 0

SCALE_FINE = 500
SCALE_COARSE = 5000
SCALE_ROTATE = 500
SCALE_ROTATE_COARSE = 5000

# Map each CC to its axis and scale (for motion knobs)
knob_config = {
    CC_X_FINE: ("x", SCALE_FINE),
    CC_Y_FINE: ("y", SCALE_FINE),
    CC_Z_FINE: ("z", SCALE_FINE),
    CC_X_COARSE: ("x", SCALE_COARSE),
    CC_Y_COARSE: ("y", SCALE_COARSE),
    CC_Z_COARSE: ("z", SCALE_COARSE),
    CC_RX: ("rx", SCALE_ROTATE),
    CC_RY: ("ry", SCALE_ROTATE),
    CC_RZ: ("rz", SCALE_ROTATE),
    CC_RX_COARSE: ("rx", SCALE_ROTATE_COARSE),
    CC_RY_COARSE: ("ry", SCALE_ROTATE_COARSE),
    CC_RZ_COARSE: ("rz", SCALE_ROTATE_COARSE),
}

# Clip/fog knobs (send absolute MIDI value 0-127)
clip_fog_knobs = {
    CC_CLIP_RADIUS: "clipRadius",
    CC_MIN_NEAR: "minNear",
    CC_FOG: "fog",
}

# Last known knob positions (None until first reading)
all_knobs = set(knob_config.keys()) | set(clip_fog_knobs.keys())
last_value = {cc: None for cc in all_knobs}


async def run():
    midi_in = rtmidi.MidiIn()

    # Find Midi Fighter Twister
    port = None
    for i in range(midi_in.get_port_count()):
        name = midi_in.get_port_name(i)
        if "Midi Fighter Twister" in name:
            port = i
            break

    if port is None:
        print("Midi Fighter Twister not found. Available ports:")
        for i in range(midi_in.get_port_count()):
            print(f"  {i}: {midi_in.get_port_name(i)}")
        return

    midi_in.open_port(port)
    print(f"Opened MIDI port: {midi_in.get_port_name(port)}")

    while True:
        try:
            async with websockets.connect(WS_URL) as ws:
                print(f"Connected to {WS_URL}")

                while True:
                    msg = midi_in.get_message()
                    if msg:
                        data, _dt = msg
                        status, cc, value = data
                        # CC messages on channel 0: status byte = 0xB0 (176)
                        if status == 0xB0 and cc in knob_config:
                            if last_value[cc] is not None:
                                axis, scale = knob_config[cc]
                                delta = (value - last_value[cc]) * scale
                                event = {
                                    "type": "motion",
                                    "x": delta if axis == "x" else 0,
                                    "y": delta if axis == "y" else 0,
                                    "z": delta if axis == "z" else 0,
                                    "rx": delta if axis == "rx" else 0,
                                    "ry": delta if axis == "ry" else 0,
                                    "rz": delta if axis == "rz" else 0,
                                }
                                payload = json.dumps(event)
                                await ws.send(payload)
                                labels = {SCALE_FINE: "fine  ", SCALE_COARSE: "COARSE", SCALE_ROTATE: "rotate", SCALE_ROTATE_COARSE: "ROT-CO"}
                                print(f"[{labels[scale]}] d{axis}={delta:+6d}")
                            last_value[cc] = value
                        elif status == 0xB0 and cc in clip_fog_knobs:
                            param = clip_fog_knobs[cc]
                            event = {
                                "type": "clipfog",
                                "param": param,
                                "value": value,
                            }
                            payload = json.dumps(event)
                            await ws.send(payload)
                            print(f"[clip  ] {param}={value}")
                            last_value[cc] = value

                    await asyncio.sleep(0.005)  # ~200Hz poll

        except (ConnectionRefusedError, websockets.exceptions.ConnectionClosed) as e:
            print(f"WebSocket connection lost ({e}), retrying in 2s...")
            await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(run())
