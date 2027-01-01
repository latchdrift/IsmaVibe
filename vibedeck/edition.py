"""Which IsmaVibe this is.

  full  the complete edition (GitHub / Obtainium, the PC): the four modes
  play  the Google Play edition: Sonos speakers with TIDAL only, no lyrics

The Android app tells the Python side through VIBEDECK_EDITION (set from the
app's build flavor before the server starts). Everything else is "full".
"""

from __future__ import annotations

import os

FULL_PLAYERS = ("sonos", "tidal", "ytmusic", "pear")
PLAY_PLAYERS = ("sonos",)


def edition() -> str:
    return "play" if os.environ.get("VIBEDECK_EDITION", "").strip().lower() == "play" else "full"


def is_play() -> bool:
    return edition() == "play"


def players() -> tuple:
    """The modes this edition offers."""
    return PLAY_PLAYERS if is_play() else FULL_PLAYERS
