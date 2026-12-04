import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from creatorflow.domain.exceptions import (
    ImageConversionError,
    InvalidConversionOptionsError,
)
from creatorflow.domain.image import (
    ConversionOptions,
    ConversionResult,
)
from creatorflow.services.image_converter import PillowImageConverter


@pytest.mark.parametrize(
    ("target_format", "expected_content_type", "expected_filename", "expected_format"),
    [
        ("png", "image/png", "converted.png", "PNG"),
        ("jpeg", "image/jpeg", "converted.jpg", "JPEG"),
        ("webp", "image/webp", "converted.webp", "WEBP"),
    ],
)
def test_convert_image(
    client: TestClient,
    valid_png_bytes: bytes,
    target_format: str,
    expected_content_type: str,
    expected_filename: str,
    expected_format: str,
) -> None:

    response = client.post(
        "/api/v1/images/convert",
        files={
            "file": (
                "example.png",
                valid_png_bytes,
                "image/png",
            )
        },
        data={
            "target_format": target_format,
            "quality": 85,
            "background_color": "#111111",
        },
    )

    assert response.status_code == 200, response.text

    assert response.headers["content-type"] == expected_content_type

    assert response.headers["content-disposition"] == (
        f'attachment; filename="{expected_filename}"'
    )

    assert response.content

    with io.BytesIO(response.content) as buffer:
        with Image.open(buffer) as image:
            image.load()
            assert image.format == expected_format
            assert image.size == (8, 8)


def test_convert_with_background_color(
    client: TestClient, transparent_png_bytes: bytes
) -> None:
    data = {
        "target_format": "jpeg",
        "quality": 100,
        "background_color": "#00FF00",
    }

    response = client.post(
        "/api/v1/images/convert",
        files={
            "file": (
                "example.png",
                transparent_png_bytes,
                "image/png",
            )
        },
        data=data,
    )

    assert response.status_code == 200, response.text

    with io.BytesIO(response.content) as buffer:
        with Image.open(buffer) as image:
            image.load()
            assert image.getpixel((0, 0)) == pytest.approx(
                (0, 255, 0),
                abs=3,
            )
            assert image.format == "JPEG"
            assert image.mode == "RGB"


def test_convert_with_default_options(
    client: TestClient, transparent_png_bytes: bytes
) -> None:
    data = {
        "target_format": "jpeg",
    }

    response = client.post(
        "/api/v1/images/convert",
        files={
            "file": (
                "example.png",
                transparent_png_bytes,
                "image/png",
            )
        },
        data=data,
    )

    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "image/jpeg"

    with io.BytesIO(response.content) as buffer:
        with Image.open(buffer) as image:
            image.load()
            assert image.getpixel((0, 0)) == pytest.approx(
                (255, 255, 255),
                abs=3,
            )
            assert image.format == "JPEG"
            assert image.mode == "RGB"


@pytest.mark.parametrize("target_format", ["png", "webp"])
def test_convert_preserves_transparency(
    client: TestClient, transparent_png_bytes: bytes, target_format: str
) -> None:

    response = client.post(
        "/api/v1/images/convert",
        files={
            "file": (
                "example.png",
                transparent_png_bytes,
                "image/png",
            )
        },
        data={"target_format": target_format},
    )

    assert response.status_code == 200, response.text

    with io.BytesIO(response.content) as buffer:
        with Image.open(buffer) as image:
            image.load()

            assert image.format == target_format.upper()
            assert image.mode == "RGBA"
            with image.getchannel("A") as alpha:
                assert alpha.getpixel((0, 0)) == 0


@pytest.mark.parametrize(
    ("field", "invalid_value"),
    [
        ("target_format", "gif"),
        ("target_format", "jpg"),
        ("target_format", ""),
        ("quality", 0),
        ("quality", -1),
        ("quality", 101),
        ("quality", "abc"),
        ("background_color", "#FFF"),
        ("background_color", "#GGGGGG"),
        ("background_color", "FFFFFF"),
        ("background_color", "#FFFFFFF"),
    ],
)
def test_convert_invalid_options(
    client: TestClient,
    valid_png_bytes: bytes,
    field: str,
    invalid_value: str | int,
) -> None:
    data: dict[str, str | int] = {
        "target_format": "jpeg",
        "quality": 85,
        "background_color": "#FFFFFF",
    }
    data[field] = invalid_value
    file = {
        "file": (
            "example.png",
            valid_png_bytes,
            "image/png",
        )
    }

    response = client.post(
        "/api/v1/images/convert",
        files=file,
        data=data,
    )

    assert response.status_code == 422, response.text
    assert response.headers["content-type"] == "application/json"
    errors = response.json()["detail"]

    assert any(error["loc"][-1] == field for error in errors), response.text


def test_convert_missing_file(client: TestClient) -> None:
    response = client.post(
        "/api/v1/images/convert",
        files={
            "target_format": (None, "jpeg"),
        },
    )
    assert response.status_code == 422, response.text
    assert response.headers["content-type"] == "application/json"

    errors = response.json()["detail"]

    assert any(
        error["loc"][-1] == "file" and error["type"] == "missing" for error in errors
    ), response.text


def test_convert_missing_target_format(
    client: TestClient, valid_png_bytes: bytes
) -> None:
    data: dict[str, str | int] = {"quality": 85, "background_color": "#FFFFFF"}
    file = {
        "file": (
            "example.png",
            valid_png_bytes,
            "image/png",
        )
    }

    response = client.post("/api/v1/images/convert", files=file, data=data)

    assert response.status_code == 422, response.text
    assert response.headers["content-type"] == "application/json"

    errors = response.json()["detail"]

    assert any(
        error["loc"][-1] == "target_format" and error["type"] == "missing"
        for error in errors
    ), response.text


@pytest.mark.parametrize(
    ("filename", "file_content", "content_type"),
    [
        ("empty.png", b"", "image/png"),
        ("example.txt", b"Hello world", "text/plain"),
        ("corrupted.png", b"\x89PNG\r\n\x1a\n", "image/png"),
    ],
    ids=["empty", "text", "corrupted"],
)
def test_convert_invalid_image(
    client: TestClient,
    filename: str,
    file_content: bytes,
    content_type: str,
) -> None:

    response = client.post(
        "/api/v1/images/convert",
        files={
            "file": (filename, file_content, content_type),
        },
        data={
            "target_format": "jpeg",
        },
    )

    assert response.status_code == 422, response.text
    assert response.headers["content-type"] == "application/json"

    assert response.json() == {
        "error": "invalid_image",
        "message": "Corrupted image or invalid data",
    }


def test_convert_unsupported_image_format(
    client: TestClient, valid_gif_bytes: bytes
) -> None:

    response = client.post(
        "/api/v1/images/convert",
        files={
            "file": ("example.gif", valid_gif_bytes, "image/gif"),
        },
        data={
            "target_format": "jpeg",
        },
    )

    assert response.status_code == 415, response.text
    assert response.headers["content-type"] == "application/json"

    assert response.json() == {
        "error": "unsupported_image_format",
        "message": "The original format is not supported",
    }


def test_convert_image_too_large(client: TestClient) -> None:

    oversized_data = b"\x00" * (10 * 1024 * 1024 + 1)

    response = client.post(
        "/api/v1/images/convert",
        files={"file": ("example.jpeg", oversized_data, "image/jpeg")},
        data={
            "target_format": "jpeg",
        },
    )

    assert response.status_code == 413, response.text
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "error": "image_too_large",
        "message": "Size limits exceeded",
    }


@pytest.mark.parametrize(
    ("exception", "expected_status", "expected_error", "expected_message"),
    [
        (
            ImageConversionError("Internal Pillow error: sensitive details"),
            500,
            "image_conversion_failed",
            "Image conversion failed",
        ),
        (
            InvalidConversionOptionsError(),
            422,
            "invalid_conversion_options",
            "Incorrect conversion parameters",
        ),
    ],
    ids=["internal_error", "invalid_options"],
)
def test_convert_domain_error(
    client: TestClient,
    valid_png_bytes: bytes,
    monkeypatch: pytest.MonkeyPatch,
    exception: ImageConversionError,
    expected_status: int,
    expected_error: str,
    expected_message: str,
) -> None:
    def fake_convert_image(
        self: PillowImageConverter, data: bytes, options: ConversionOptions
    ) -> ConversionResult:
        raise exception

    monkeypatch.setattr(
        PillowImageConverter,
        "convert_image",
        fake_convert_image,
    )

    response = client.post(
        "/api/v1/images/convert",
        files={"file": ("example.png", valid_png_bytes, "image/png")},
        data={
            "target_format": "jpeg",
        },
    )

    assert response.status_code == expected_status, response.text
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"error": expected_error, "message": expected_message}
    assert "sensitive details" not in response.text
