import re

HEX_COLOR_PATTERN = r"^#[0-9a-fA-F]{6}$"


def hex_to_rgb(color_hex: str) -> tuple[int, int, int]:
    if re.fullmatch(HEX_COLOR_PATTERN, color_hex) is None:
        raise ValueError("Invalid HEX color. Expected #RRGGBB")

    r = int(color_hex[1:3], 16)
    g = int(color_hex[3:5], 16)
    b = int(color_hex[5:7], 16)

    return r, g, b
