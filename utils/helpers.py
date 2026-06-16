"""
utils/helpers.py
────────────────
Shared utility functions used across the application.
Handles path resolution (dev vs .exe) and phone number normalization.
"""

import os
import sys
import re


# ─── Path Utilities ────────────────────────────────────────────────────────────

def get_app_root() -> str:
    """
    Return the root directory of the application.
    Works correctly both in development and when packaged as a .exe.
    """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(relative: str) -> str:
    """
    Resolve the absolute path to a bundled resource file.
    PyInstaller extracts resources to a temp folder (_MEIPASS);
    this function abstracts that so code works in both modes.
    """
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


# ─── Phone Number Utilities ────────────────────────────────────────────────────

def clean_phone_number(raw: str, country_code: str = "92") -> str | None:
    """
    Normalize a raw phone number string for use with WhatsApp Web.

    Steps performed:
      1. Strip whitespace and remove formatting characters (spaces, dashes, parentheses)
      2. Remove a leading '+'
      3. Strip leading zeros
      4. Prepend the country code if not already present
      5. Validate total digit length (10–15 digits for E.164 standard)

    Args:
        raw:          The raw phone number string (e.g. "0301 234-5678").
        country_code: The numeric country code to prepend (e.g. "92" for Pakistan).

    Returns:
        A clean digit string suitable for WhatsApp (e.g. "923012345678"),
        or None if the number is invalid.
    """
    if not raw or not isinstance(raw, str):
        return None

    raw = raw.strip()

    # Remove all characters that are NOT digits or '+'
    number = re.sub(r"[^\d+]", "", raw)

    # Strip a leading '+' sign
    if number.startswith("+"):
        number = number[1:]

    # Remove leading zeros (e.g. 0923... → 923...)
    number = number.lstrip("0")

    if not number:
        return None

    # Prepend country code if the number doesn't already start with it
    if not number.startswith(country_code):
        number = country_code + number

    # E.164 validation: total digits must be between 10 and 15
    if not number.isdigit() or not (10 <= len(number) <= 16):
        return None

    return number


def human_readable_size(size_bytes: int) -> str:
    """Convert a byte count into a human-readable string (KB, MB, GB)."""
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"
