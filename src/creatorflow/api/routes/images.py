from typing import Annotated

from fastapi import APIRouter, Form, Response, status
from starlette.concurrency import run_in_threadpool

from creatorflow.api.schemas.image import ImageConversionRequest
from creatorflow.domain.exceptions import ImageTooLargeError
from creatorflow.domain.image import ConversionOptions, ImageFormat
from creatorflow.services.image_converter import PillowImageConverter
from creatorflow.services.image_validator import MAX_IMAGE_SIZE_BYTES
from creatorflow.utils.colors import hex_to_rgb

router = APIRouter(prefix="/api/v1/images", tags=["images"])

FORMAT_EXTENSIONS = {
    ImageFormat.JPEG: "jpg",
    ImageFormat.PNG: "png",
    ImageFormat.WEBP: "webp",
}


@router.post("/convert", status_code=status.HTTP_200_OK)
async def convert_image(
    image: Annotated[ImageConversionRequest, Form(media_type="multipart/form-data")],
) -> Response:

    try:
        data = await image.file.read(MAX_IMAGE_SIZE_BYTES + 1)
    finally:
        await image.file.close()

    if len(data) > MAX_IMAGE_SIZE_BYTES:
        raise ImageTooLargeError

    background_color = hex_to_rgb(image.background_color)

    options = ConversionOptions(
        target_format=image.target_format,
        quality=image.quality,
        background_color=background_color,
    )

    converter = PillowImageConverter()
    result = await run_in_threadpool(converter.convert_image, data, options)

    return Response(
        content=result.data,
        media_type=result.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="converted.{FORMAT_EXTENSIONS[result.format]}"'
        },
    )
