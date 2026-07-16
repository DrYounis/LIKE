# TikTok LIVE Auto-Liker — Full Flow

## Overview

A Python desktop automation tool that automatically clicks the **Like (heart)** button on TikTok LIVE streams at a configurable rate, with human-like jitter to avoid detection.

| | |
|---|---|
| **Language** | Python 3 |
| **Dependencies** | `pyautogui` (mouse control), `pynput` (keyboard hooks) |
| **Entry point** | `tiktok_liker.py` |
| **Config file** | `click_config.json` |

---

## Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        STARTUP                              │
│  python3 tiktok_liker.py [--x N --y N]                      │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │  Parse CLI args │
              └───────┬────────┘
                      │
          ┌───────────┴───────────┐
          │                       │
     --x & --y               no args
     provided                provided
          │                       │
          ▼                       ▼
   ┌──────────────┐      ┌────────────────┐
   │ Set position  │      │ load_config()  │
   │ from args     │      │ read JSON file │
   │ save to JSON  │      │ or use defaults│
   └──────┬────────┘      └───────┬────────┘
          │                       │
          └───────────┬───────────┘
                      │
                      ▼
              ┌────────────────┐
              │ Print UI banner │
              │ (hotkeys, pos,  │
              │  speed)         │
              └───────┬────────┘
                      │
                      ▼
              ┌────────────────┐
              │ Start 2 threads │
              └───────┬────────┘
                      │
          ┌───────────┴───────────┐
          │                       │
          ▼                       ▼
┌──────────────────┐    ┌──────────────────┐
│  CLICKER THREAD  │    │  LISTENER THREAD │
│  (daemon)        │    │  (blocks main)   │
└──────────────────┘    └──────────────────┘
```

---

## Thread Architecture

### 1. Clicker Thread (daemon, background)

```
┌─────────────────────────────────────┐
│           click_loop()              │
│                                     │
│   ┌─── while True ──────────────┐   │
│   │                              │   │
│   │  running == True?            │   │
│   │     │                        │   │
│   │     ▼ YES                    │   │
│   │  ┌──────────────────┐       │   │
│   │  │ pyautogui.click() │       │   │
│   │  │   at (x, y)       │       │   │
│   │  └────────┬─────────┘       │   │
│   │           ▼                  │   │
│   │  ┌──────────────────┐       │   │
│   │  │ sleep(delay ±    │       │   │
│   │  │   random jitter)  │       │   │
│   │  └────────┬─────────┘       │   │
│   │           │                  │   │
│   │  running == False?          │   │
│   │     │                        │   │
│   │     ▼ NO                     │   │
│   │  sleep(0.05s)  ← idle poll │   │
│   │                              │   │
│   └──────────────────────────────┘   │
└─────────────────────────────────────┘

Config:
  CLICKS_PER_SECOND = 3   →  ~333ms base delay
  CLICK_JITTER       = 0.03 →  ±30ms random variation

Effective delay per click:  ~303ms – 363ms (≈ 2.75–3.3 clicks/s)
```

### 2. Listener Thread (blocks main, via `pynput.keyboard.Listener`)

```
┌──────────────────────────────────────────────────┐
│               on_press(key)                       │
│                                                   │
│   key pressed?                                    │
│     │                                             │
│     ├── = (equals) or VK 24 ──► Toggle running   │
│     │   running = not running                     │
│     │   Print "🔥 LIKING" or "⏸️ PAUSED"          │
│     │                                             │
│     ├── - (minus) or VK 27 ──► calibrate()       │
│     │   Read current mouse position               │
│     │   Save to click_config.json                 │
│     │                                             │
│     └── ESC ──► return False → listener stops     │
│                  → main exits → daemon dies       │
└──────────────────────────────────────────────────┘

Why char + VK fallback:
  macOS pynput often delivers keys with char=None,
  so we also match by virtual key code (VK).
```

---

## Calibration Flow (`calibrate()`)

```
User hovers mouse over TikTok heart button
         │
         ▼
   Presses "-" key
         │
         ▼
   pyautogui.position()
   → captures current (x, y)
         │
         ▼
   save_config()
   → writes {"x": N, "y": N} to click_config.json
         │
         ▼
   Terminal: "💾 Saved click position: (N, N)"
```

**Note:** The saved coordinates are **absolute screen coordinates**, not relative to any window. The TikTok browser window must be in the same position as when calibrated.

---

## Config File: `click_config.json`

```json
{"x": 623, "y": 560}
```

| Key | Purpose | Default |
|-----|---------|---------|
| `x` | Horizontal screen coordinate of the heart button | `1280` |
| `y` | Vertical screen coordinate of the heart button | `900` |

Persistence lifecycle:
- **Read** at startup via `load_config()`
- **Written** via `save_config()` on calibration (`-` key) or `--x`/`--y` CLI args
- File is sibling to `tiktok_liker.py` (`os.path.dirname(__file__)`)

---

## CLI Usage

```bash
# Use saved or default position
python3 tiktok_liker.py

# Set position directly (also saves to JSON)
python3 tiktok_liker.py --x 1400 --y 950
```

---

## Runtime Hotkeys

| Key | Action |
|-----|--------|
| `=` | Toggle auto-clicking on/off |
| `-` | Calibrate: set click target to current mouse position |
| `ESC` | Exit the program |

---

## State Machine

```
                    ┌──────────┐
                    │  IDLE    │    running = False
                    │ (paused) │
                    └────┬─────┘
                         │  Press "="
                         ▼
                    ┌──────────┐
              ┌────▶│  LIKING  │   running = True
              │     └────┬─────┘
              │          │  Press "="
              │          ▼
              │     ┌──────────┐
              └─────│  IDLE    │
                    │ (paused) │
                    └────┬─────┘
                         │  Press ESC
                         ▼
                    ┌──────────┐
                    │   EXIT   │   listener returns False
                    └──────────┘   daemon thread dies with main
```

---

## Anti-Detection Measures

| Measure | Implementation |
|---------|---------------|
| Random click jitter | `±30ms` variation per click (`CLICK_JITTER = 0.03`) |
| Fixed click position | Always clicks exactly on the heart — avoids wild mouse movement |
| No cursor movement | `pyautogui.click(x, y)` clicks without moving the visible cursor |

**⚠️ Disclaimer:** This tool is for educational purposes only. Automated engagement may violate TikTok's Terms of Service. Use at your own risk.

---

## File Structure

```
LIKE/
├── tiktok_liker.py      # Main script (entry point)
├── click_config.json    # Persisted click coordinates
├── requirements.txt     # Python dependencies
├── FLOW.md              # This document
└── .gitignore
```

---

## Dependencies (`requirements.txt`)

| Package | Version | Purpose |
|---------|---------|---------|
| `pyautogui` | ≥0.9.54 | Mouse click automation |
| `pynput` | ≥1.7.6 | Global keyboard hook listener |
