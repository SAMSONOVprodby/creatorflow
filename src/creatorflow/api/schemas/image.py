from fastapi import UploadFile
from pydantic import BaseModel, Field

from creatorflow.domain.image import ImageFormat
from creatorflow.utils.colors import HEX_COLOR_PATTERN


class ImageConversionRequest(BaseModel):
    file: UploadFile = Field(description="Image file")
    target_format: ImageFormat = Field(
        description="Available formats for convert: jpeg, webp, png"
    )
    quality: int = Field(default=85, ge=1, le=100)
    background_color: str = Field(
        default="#FFFFFF",
        pattern=HEX_COLOR_PATTERN,
        min_length=7,
        max_length=7,
        description="Format of color: #RRGGBB",
    )
