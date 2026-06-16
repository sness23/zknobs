# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

zknobs is a single-file Python script (`zknobs.py`) that maps a **Midi Fighter Twister** (USB MIDI controller) to the **smol6** molecular viewer via WebSocket at `ws://127.0.0.1:8889`. It translates MIDI CC messages into JSON `motion` and `clipfog` events.

There is no build system, no test suite, and no lint config — the project is one Python file plus a README.

## Running

```bash
pip install python-rtmidi websockets
python zknobs.py                                                 # default: ws://127.0.0.1:8889 (direct to smol6)
python zknobs.py --target broker://127.0.0.1:11001/input.knobs   # publish via local broker
```

Requires smol6 already running (its WebSocket server listens on port 8889) for the default direct mode, or the local broker at `~/data/dev/broker` running for broker mode. The script imports `broker_client` from `~/data/dev/broker/clients/python/` when `--target broker://...` is used.

Requires ALSA on Linux for MIDI; if running inside conda and MIDI fails to initialize, install `libasound2-plugins` or run outside conda. The script auto-reconnects every 2s on connection loss.

## Architecture

The script polls MIDI at ~200Hz (`asyncio.sleep(0.005)`) and dispatches by MIDI status byte:

- **`0xB0` (channel 0)** = knob turn. CC values are 0–127.
- **`0xB1` (channel 1)** = knob *button* press/release (only emitted by motion knobs in `knob_config`). `value == 127` means pressed.

There are two event types sent over WebSocket:

- **`motion`** — delta-based 6-DOF translation/rotation. Computed as `(value - last_value) * scale`. Holding the knob's button toggles the scale: `SCALE_NORMAL = 500` → `SCALE_FAST = 5000` (10×). Only the six motion CCs in `knob_config` (`CC_X/Y/Z/RX/RY/RZ`) emit motion events.
- **`clipfog`** — absolute parameter value (raw 0–127). Used for everything else: rendering knobs, lights, materials, debug toggles. The `param` key is the smol6-side property name (camelCase).

### Knob layout

The Midi Fighter Twister has 4 pages × 16 knobs (CC 0–63). The `CC_*` constants and the `knob_config` / `absolute_knobs` dicts are the source of truth — see `README.md` for the per-page table and the message-format examples.

### Page 3 has duplicate param mappings (intentional)

Page 3 deliberately remaps `rotateSpeed`, `zoomSpeed`, `panSpeed`, `resetDuration`, and `dpoit` to fresh CCs (`CC_*_P3`) so those parameters can be reached from page 3 without flipping back to page 2. Both pages send the same `param` name to smol6 — turning either knob has the same effect. Keep this in mind before "deduplicating": the duplication is the feature.

### Adding a new knob

1. Add a `CC_*` constant for the CC number.
2. Add an entry to `absolute_knobs` (most cases) or `knob_config` (only for 6-DOF motion).
3. The `param` string must match the property name smol6 expects on the receiving side.

No other registration is needed — `all_knobs` and `last_value` are derived from those two dicts.

## Related code outside this repo

The other half of the integration lives in `smol6/index.html` (sibling repo). The README documents the spacemouse-handler changes there: rz roll fix, z-axis double-application fix, and the `clipfog` handler that calls `canvas3d.setProps()` on `cameraClipping` / `cameraFog`. If a parameter doesn't respond, the receive side is the likely culprit, not zknobs.
