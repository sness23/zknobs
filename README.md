# zknobs

Maps a DJ Tech Tools **Midi Fighter Twister** to the **smol6** molecular viewer via WebSocket.

## Requirements

- Python 3
- `python-rtmidi`, `websockets`
- smol6 running (WebSocket server on `ws://127.0.0.1:8889`)

```bash
pip install python-rtmidi websockets
```

## Usage

```bash
python zknobs.py
```

## Knob Layout

The Midi Fighter Twister has a 4x4 grid of knobs. The mapping uses 3 columns for X/Y/Z axes and 1 column for clip/fog:

```
 Row   | Col 1 (X)       | Col 2 (Y)       | Col 3 (Z)       | Col 4 (clip/fog)
-------|-----------------|-----------------|-----------------|------------------
 Top   | CC 3: RX coarse | CC 2: RY coarse | CC 1: RZ coarse | CC 0: (spare)
 Row 3 | CC 7: RX fine   | CC 6: RY fine   | CC 5: RZ fine   | CC 4: Fog
 Row 2 | CC 11: X coarse | CC 10: Y coarse | CC 9: Z coarse  | CC 8: Near clip
 Bot   | CC 15: X fine   | CC 14: Y fine   | CC 13: Z fine   | CC 12: Clip radius
```

### Motion Controls (relative/delta)

- **Fine translation** (CC 13-15): Scale 500 — precise positioning
- **Coarse translation** (CC 9-11): Scale 5000 — fast movement (10x fine)
- **Fine rotation** (CC 5-7): Scale 500 — precise rotation (rx=pitch, ry=yaw, rz=roll)
- **Coarse rotation** (CC 1-3): Scale 5000 — fast rotation

### Clip/Fog Controls (absolute, MIDI 0-127)

- **CC 12**: Clip radius (1–200)
- **CC 8**: Near clipping plane (0.1–50)
- **CC 4**: Fog intensity (0–100)
- **CC 0**: Spare/unmapped

## Architecture

```
Midi Fighter Twister (USB MIDI)
    ↓ (python-rtmidi)
zknobs.py
    ↓ (WebSocket JSON)
smol6 (Electron main.ts, port 8889)
    ↓ (Electron IPC)
smol6 renderer (index.html)
    ↓ (Mol* API)
3D molecular viewer
```

### Message Formats

**Motion event** (delta values):
```json
{"type": "motion", "x": 500, "y": 0, "z": 0, "rx": 0, "ry": 0, "rz": 0}
```

**Clip/fog event** (absolute MIDI value):
```json
{"type": "clipfog", "param": "clipRadius", "value": 64}
```

## Changes to smol6

The spacemouse event handler in `smol6/index.html` was modified:

- **Fixed rz rotation**: Added roll (rotation around forward/view axis) — was previously ignored
- **Fixed z-axis double-application**: Z translation was applied as both forward pan AND zoom; now only pans forward/back
- **Added clipfog handler**: New event type for controlling `cameraClipping` and `cameraFog` via `canvas3d.setProps()`
