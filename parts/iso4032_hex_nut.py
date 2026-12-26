"""ISO 4032 hex nut (build123d-mcp part library component).

Built during the m8-hex-nut pilot (runs/m8-hex-nut/); validated against
ISO 4032 / DIN 934 dimension tables. Requires bd_warehouse.
"""
PART_INFO = {
    "description": "ISO 4032 (DIN 934) hex nut with real ISO thread geometry",
    "tags": ["fastener", "nut", "iso4032", "metric"],
    "parameters": {
        "size": {
            "type": "string",
            "default": "M8-1.25",
            "description": "metric size and pitch, e.g. M8-1.25",
        },
        "simple": {
            "type": "boolean",
            "default": False,
            "description": "False = real helical thread (slower), True = plain bore",
        },
    },
}

from bd_warehouse.fastener import HexNut


def make(size="M8-1.25", simple=False):
    return HexNut(size=size, fastener_type="iso4032", hand="right", simple=simple)
