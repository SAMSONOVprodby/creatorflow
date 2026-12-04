import pytest

from creatorflow.utils.colors import hex_to_rgb


@pytest.mark.parametrize(
    ("color_hex", "expected_rgb"),
    [
        ("#FFFFFF", (255, 255, 255)),
        ("#000000", (0, 0, 0)),
        ("#FF0000", (255, 0, 0)),
        ("#00FF00", (0, 255, 0)),
        ("#0000FF", (0, 0, 255)),
        ("#FF5733", (255, 87, 51)),
        ("#ff5733", (255, 87, 51)),
        ("#fF573a", (255, 87, 58)),
    ],
)
def test_valid_color_hex_to_rgb(color_hex, expected_rgb) -> None:
    result = hex_to_rgb(color_hex)
    assert result == expected_rgb


@pytest.mark.parametrize(
    ("color_hex"),
    [
        "FFFFFF",
        "#FFF",
        "#GGGGGG",
        "#FFFFFFFF",
        "",
        "red",
        " #FFFFFF",
        "XFFFFFF",
        "#-1FFFF",
        "# 1FFFF",
        " FF5733",
        "#+1FFFF",
    ],
)
def test_invalid_color_hex(color_hex) -> None:
    with pytest.raises(ValueError):
        hex_to_rgb(color_hex)
