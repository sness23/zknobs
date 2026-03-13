#!/usr/bin/env python3
"""zknobs - Map Midi Fighter Twister knobs to smol6 camera motion via WebSocket."""

import json
import asyncio
import websockets
import rtmidi

WS_URL = "ws://127.0.0.1:8889"

# Midi Fighter Twister CC mappings
CC_X = 15  # controller 15 -> x
CC_Y = 14  # controller 14 -> y
CC_Z = 13  # controller 13 -> z

# Current knob positions (0-127 MIDI range)
knob_state = {CC_X: 64, CC_Y: 64, CC_Z: 64}

# Scale factor: convert MIDI delta to motion value
SCALE = 50


def midi_to_motion(value):
    """Convert MIDI CC value (0-127) to signed motion. Center is 64 = no motion."""
    return (value - 64) * SCALE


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
                        if status == 0xB0 and cc in knob_state:
                            knob_state[cc] = value
                            event = {
                                "type": "motion",
                                "x": midi_to_motion(knob_state[CC_X]),
                                "y": midi_to_motion(knob_state[CC_Y]),
                                "z": midi_to_motion(knob_state[CC_Z]),
                                "rx": 0,
                                "ry": 0,
                                "rz": 0,
                            }
                            payload = json.dumps(event)
                            await ws.send(payload)
                            print(f"x={event['x']:+5d} y={event['y']:+5d} z={event['z']:+5d}")

                    await asyncio.sleep(0.005)  # ~200Hz poll

        except (ConnectionRefusedError, websockets.exceptions.ConnectionClosed) as e:
            print(f"WebSocket connection lost ({e}), retrying in 2s...")
            await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(run())
