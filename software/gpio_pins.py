# Copyright (C) 2026 thr-developer
# SPDX-License-Identifier: GPL-3.0-only
# Übernommen aus pi-gpio-dashboard (https://github.com/thr-developer/pi-gpio-dashboard), gekürzt.
"""Physische Pinnummern der Stiftleiste (1 bis 40) und ihre BCM-GPIO-Nummern."""

PIN_TO_GPIO = {
    3: 2, 5: 3, 7: 4, 8: 14, 10: 15, 11: 17, 12: 18, 13: 27, 15: 22, 16: 23,
    18: 24, 19: 10, 21: 9, 22: 25, 23: 11, 24: 8, 26: 7, 27: 0, 28: 1, 29: 5,
    31: 6, 32: 12, 33: 13, 35: 19, 36: 16, 37: 26, 38: 20, 40: 21
}
RESERVED_PINS = {27, 28}    # ID-EEPROM, nicht für eigene Geräte

USABLE_PINS = [p for p in sorted(PIN_TO_GPIO) if p not in RESERVED_PINS]


def gpio_of(pin):
    """BCM-Nummer zu einem physischen Pin. ValueError bei Strom-, Masse- oder reservierten Pins."""
    if pin not in USABLE_PINS:
        raise ValueError(f"Pin {pin} ist kein nutzbarer GPIO-Pin")
    return PIN_TO_GPIO[pin]
