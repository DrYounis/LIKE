"""
TikTok LIVE Auto-Liker

Hotkeys:
  =   — Start / Stop auto-clicking
  -   — Calibrate: record current mouse position as click target
  ESC — Exit

Usage:
  python3 tiktok_liker.py                  # use saved or default position
  python3 tiktok_liker.py --x 1400 --y 950 # set position directly
"""

import argparse
import time
import random
import threading
import sys
import json
import os

from pynput import keyboard
import pyautogui

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "click_config.json")

DEFAULT_X = 1280
DEFAULT_Y = 900
CLICKS_PER_SECOND = 3
CLICK_JITTER = 0.03  # ± random jitter in seconds to look more natural

TOGGLE_KEY = keyboard.KeyCode.from_char("=")
CALIBRATE_KEY = keyboard.KeyCode.from_char("-")
EXIT_KEY = keyboard.Key.esc

# Virtual-key fallbacks for macOS where from_char comparisons can fail
TOGGLE_VK = 24   # kVK_ANSI_Equal
CALIBRATE_VK = 27  # kVK_ANSI_Minus

# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
running = False
click_x, click_y = DEFAULT_X, DEFAULT_Y


def load_config():
    global click_x, click_y
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE) as f:
                data = json.load(f)
                click_x = data.get("x", DEFAULT_X)
                click_y = data.get("y", DEFAULT_Y)
                print(f"✅ Loaded click position: ({click_x}, {click_y})")
                return
        except (json.JSONDecodeError, KeyError):
            pass
    print(f"⚠️  Using default click position: ({click_x}, {click_y})")
    print("   Press - (minus) while hovering over the heart to calibrate.")


def save_config():
    with open(CONFIG_FILE, "w") as f:
        json.dump({"x": click_x, "y": click_y}, f)
    print(f"💾 Saved click position: ({click_x}, {click_y})")


def calibrate():
    global click_x, click_y
    pos = pyautogui.position()
    click_x, click_y = pos.x, pos.y
    save_config()


def click_loop():
    """Background thread — clicks at the target position while running=True."""
    while True:
        if running:
            pyautogui.click(click_x, click_y)
            # Randomize delay to look human-like
            delay = 1.0 / CLICKS_PER_SECOND
            jitter = random.uniform(-CLICK_JITTER, CLICK_JITTER)
            time.sleep(max(0.01, delay + jitter))
        else:
            time.sleep(0.05)


def _char_or_vk(key, char, vk):
    """Match a key by its char attribute or virtual key code.
    macOS pynput often delivers keys with char=None, so we check both."""
    return getattr(key, "char", None) == char or getattr(key, "vk", None) == vk


def on_press(key):
    global running
    try:
        if _char_or_vk(key, "=", TOGGLE_VK):
            running = not running
            status = "🔥 LIKING" if running else "⏸️  PAUSED"
            print(f"\n{status}")
        elif _char_or_vk(key, "-", CALIBRATE_VK):
            calibrate()
        elif key == EXIT_KEY:
            print("\n👋 Exiting...")
            return False
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="TikTok LIVE Auto-Liker")
    parser.add_argument("--x", type=int, help="X coordinate for click target")
    parser.add_argument("--y", type=int, help="Y coordinate for click target")
    args = parser.parse_args()

    global click_x, click_y
    if args.x is not None and args.y is not None:
        click_x, click_y = args.x, args.y
        save_config()
    else:
        load_config()

    print("=" * 45)
    print("  TikTok LIVE Auto-Liker")
    print("=" * 45)
    print(f"  =           — Start / Stop clicking")
    print(f"  -           — Calibrate click position")
    print(f"  ESC         — Exit")
    print(f"  Position:     ({click_x}, {click_y})")
    print(f"  Speed:        ~{CLICKS_PER_SECOND} clicks/second")
    print("=" * 45)

    # Start the clicker thread (daemon so it dies with the main process)
    clicker = threading.Thread(target=click_loop, daemon=True)
    clicker.start()

    # Block on the keyboard listener
    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()

    print("Done.")


if __name__ == "__main__":
    main()
