import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from creatorflow.domain.exceptions import (
    ImageConversionError,
    ImageTooLargeError,
    InvalidConversionOptionsError,
    InvalidImageError,
    UnsupportedImageFormatError,
)

logger = logging.getLogger(__name__)

ERROR_MAPPING: dict[type[Exception], tuple[int, str]] = {
    InvalidImageError: (status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_image"),
    UnsupportedImageFormatError: (
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        "unsupported_image_format",
    ),
    ImageTooLargeError: (status.HTTP_413_CONTENT_TOO_LARGE, "image_too_large"),
    InvalidConversionOptionsError: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "invalid_conversion_options",
    ),
    ImageConversionError: (
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "image_conversion_failed",
    ),
}


async def image_error_handler(request: Request, exc: Exception) -> JSONResponse:

    status_code, error_code = ERROR_MAPPING.get(
        type(exc), ERROR_MAPPING[ImageConversionError]
    )

    message = (
        "Image conversion failed"
        if status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        else str(exc)
    )
    if message == "Image conversion failed":
        logger.error("Image conversion failed", exc_info=exc)

    return JSONResponse(
        status_code=status_code,
        content={"error": error_code, "message": message},
    )


def register_exception_handlers(app: FastAPI) -> None:
    for exception_class in ERROR_MAPPING:
        app.add_exception_handler(exception_class, image_error_handler)
