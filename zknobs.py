#!/usr/bin/env python3
"""zknobs - Map Midi Fighter Twister knobs to smol6 camera motion via WebSocket."""

import json
import asyncio
import websockets
import rtmidi

WS_URL = "ws://127.0.0.1:8889"

# Midi Fighter Twister CC mappings
# Row 4 (bottom): rotation
CC_RX = 15
CC_RY = 14
CC_RZ = 13
# Row 3: clip/fog + translation
CC_CLIP_RADIUS = 12
CC_X = 11
CC_Y = 10
CC_Z = 9
# Row 2: fog + lighting
CC_FOG = 4
CC_SCENE_RADIUS = 5
CC_LIGHT_INCLINATION = 6
CC_LIGHT_AZIMUTH = 7
# Row 1: rendering controls
CC_EXPOSURE = 0
CC_AMBIENT = 1
CC_LIGHT_INTENSITY = 2
CC_FOV = 3
# Left column - clip/fog controls
CC_MIN_NEAR = 8

# === PAGE 2 (CC 16-31) ===
# Row 1: surface/style
CC_INTERIOR_DARKENING = 16
CC_CEL_STEPS = 17
CC_XRAY_EDGE = 18
CC_ROTATE_SPEED = 19
# Row 2: control sensitivity
CC_ZOOM_SPEED = 20
CC_PAN_SPEED = 21
CC_EDGE_SCALE = 22
CC_GHOST_EDGE = 23
# Row 3: selection appearance
CC_HIGHLIGHT_STR = 24
CC_SELECT_STR = 25
CC_DIM_STR = 26
CC_RESET_DURATION = 27
# Row 4: misc
CC_INNER_EDGE = 28
CC_DPOIT = 29
CC_PICK_PADDING = 30
CC_HIGHLIGHT_EDGE_STR = 31

# === PAGE 3 (CC 32-47) — Global Illumination & Quality ===
# Row 1: GI core
CC_GI_ENABLE = 32
CC_GI_ITERATIONS = 33
CC_GI_BOUNCES = 34
CC_GI_STEPS = 35
# Row 2: GI shadows
CC_GI_RAY_DISTANCE = 36
CC_GI_SHADOW_ENABLE = 37
CC_GI_SHADOW_SOFTNESS = 38
CC_GI_SHADOW_THICKNESS = 39
# Row 3: GI detail + multisampling
CC_GI_GLOW = 40
CC_GI_FIRST_STEP = 41
CC_GI_REFINE_STEPS = 42
CC_GI_TARGET_FPS = 43
# Row 4: quality + controls
CC_MULTISAMPLE_LEVEL = 44
CC_INTERACTION_FPS = 45
CC_MOVE_SPEED = 46
CC_BOOST_FACTOR = 47

# === PAGE 4 (CC 48-63) — Second Light, Debug & Misc ===
# Row 1: second light
CC_LIGHT2_INCLINATION = 48
CC_LIGHT2_AZIMUTH = 49
CC_LIGHT2_INTENSITY = 50
CC_PICKING_ALPHA = 51
# Row 2: more rendering
CC_SELECT_EDGE_STR = 52
CC_TRANSPARENT_BG = 53
CC_INTERIOR_COLOR_FLAG = 54
CC_COLOR_MARKER = 55
# Row 3: toggles
CC_MARKING_ENABLED = 56
CC_FLY_MODE = 57
CC_HIZ_ENABLED = 58
CC_HIZ_FRAME_LAG = 59
# Row 4: debug
CC_DEBUG_SCENE_BOUNDS = 60
CC_DEBUG_OBJ_BOUNDS = 61
CC_USER_INTERACTION_MS = 62
CC_DEBUG_VISIBLE_BOUNDS = 63

SCALE_NORMAL = 500
SCALE_FAST = 5000

# Map each CC to its axis (scale determined by button state)
knob_config = {
    CC_RX: "rx",
    CC_RY: "ry",
    CC_RZ: "rz",
    CC_X: "x",
    CC_Y: "y",
    CC_Z: "z",
}

# Absolute knobs (send absolute MIDI value 0-127)
absolute_knobs = {
    CC_CLIP_RADIUS: "clipRadius",
    CC_MIN_NEAR: "minNear",
    CC_FOG: "fog",
    CC_EXPOSURE: "exposure",
    CC_AMBIENT: "ambient",
    CC_LIGHT_INTENSITY: "lightIntensity",
    CC_FOV: "fov",
    CC_SCENE_RADIUS: "sceneRadius",
    CC_LIGHT_INCLINATION: "lightInclination",
    CC_LIGHT_AZIMUTH: "lightAzimuth",
    # Page 2
    CC_INTERIOR_DARKENING: "interiorDarkening",
    CC_CEL_STEPS: "celSteps",
    CC_XRAY_EDGE: "xrayEdge",
    CC_ROTATE_SPEED: "rotateSpeed",
    CC_ZOOM_SPEED: "zoomSpeed",
    CC_PAN_SPEED: "panSpeed",
    CC_EDGE_SCALE: "edgeScale",
    CC_GHOST_EDGE: "ghostEdge",
    CC_HIGHLIGHT_STR: "highlightStrength",
    CC_SELECT_STR: "selectStrength",
    CC_DIM_STR: "dimStrength",
    CC_RESET_DURATION: "resetDuration",
    CC_INNER_EDGE: "innerEdge",
    CC_DPOIT: "dpoit",
    CC_PICK_PADDING: "pickPadding",
    CC_HIGHLIGHT_EDGE_STR: "highlightEdgeStrength",
    # Page 3 — Global Illumination & Quality
    CC_GI_ENABLE: "giEnable",
    CC_GI_ITERATIONS: "giIterations",
    CC_GI_BOUNCES: "giBounces",
    CC_GI_STEPS: "giSteps",
    CC_GI_RAY_DISTANCE: "giRayDistance",
    CC_GI_SHADOW_ENABLE: "giShadowEnable",
    CC_GI_SHADOW_SOFTNESS: "giShadowSoftness",
    CC_GI_SHADOW_THICKNESS: "giShadowThickness",
    CC_GI_GLOW: "giGlow",
    CC_GI_FIRST_STEP: "giFirstStep",
    CC_GI_REFINE_STEPS: "giRefineSteps",
    CC_GI_TARGET_FPS: "giTargetFps",
    CC_MULTISAMPLE_LEVEL: "multisampleLevel",
    CC_INTERACTION_FPS: "interactionFps",
    CC_MOVE_SPEED: "moveSpeed",
    CC_BOOST_FACTOR: "boostFactor",
    # Page 4 — Second Light, Debug & Misc
    CC_LIGHT2_INCLINATION: "light2Inclination",
    CC_LIGHT2_AZIMUTH: "light2Azimuth",
    CC_LIGHT2_INTENSITY: "light2Intensity",
    CC_PICKING_ALPHA: "pickingAlpha",
    CC_SELECT_EDGE_STR: "selectEdgeStrength",
    CC_TRANSPARENT_BG: "transparentBg",
    CC_INTERIOR_COLOR_FLAG: "interiorColorFlag",
    CC_COLOR_MARKER: "colorMarker",
    CC_MARKING_ENABLED: "markingEnabled",
    CC_FLY_MODE: "flyMode",
    CC_HIZ_ENABLED: "hizEnabled",
    CC_HIZ_FRAME_LAG: "hizFrameLag",
    CC_DEBUG_SCENE_BOUNDS: "debugSceneBounds",
    CC_DEBUG_OBJ_BOUNDS: "debugObjBounds",
    CC_USER_INTERACTION_MS: "userInteractionMs",
    CC_DEBUG_VISIBLE_BOUNDS: "debugVisibleBounds",
}

# Track button press state per knob (0xB1 ch1: 127=pressed, 0=released)
button_pressed = {cc: False for cc in knob_config}

# Last known knob positions (None until first reading)
all_knobs = set(knob_config.keys()) | set(absolute_knobs.keys())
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

                        # Button press/release on channel 1 (0xB1)
                        if status == 0xB1 and cc in knob_config:
                            button_pressed[cc] = (value == 127)
                            state = "PRESSED" if value == 127 else "released"
                            print(f"[button] CC {cc} {state}")

                        # Knob turn on channel 0 (0xB0) - motion knobs
                        elif status == 0xB0 and cc in knob_config:
                            if last_value[cc] is not None:
                                axis = knob_config[cc]
                                scale = SCALE_FAST if button_pressed.get(cc, False) else SCALE_NORMAL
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
                                label = "FAST  " if scale == SCALE_FAST else "normal"
                                print(f"[{label}] d{axis}={delta:+6d}")
                            last_value[cc] = value

                        # Knob turn on channel 0 (0xB0) - clip/fog knobs
                        elif status == 0xB0 and cc in absolute_knobs:
                            param = absolute_knobs[cc]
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
