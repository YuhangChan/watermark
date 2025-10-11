from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional, Tuple


class NamingRule(Enum):
    """Naming rules for exported files."""
    KEEP_ORIGINAL = "keep_original"
    ADD_PREFIX = "add_prefix"
    ADD_SUFFIX = "add_suffix"


class OutputFormat(Enum):
    """Supported output formats."""
    JPEG = "JPEG"
    PNG = "PNG"


class WatermarkPosition(Enum):
    """Watermark position options."""
    TOP_LEFT = "top-left"
    TOP_CENTER = "top-center"
    TOP_RIGHT = "top-right"
    MIDDLE_LEFT = "middle-left"
    CENTER = "center"
    MIDDLE_RIGHT = "middle-right"
    BOTTOM_LEFT = "bottom-left"
    BOTTOM_CENTER = "bottom-center"
    BOTTOM_RIGHT = "bottom-right"
    CUSTOM = "custom"  # For manual drag positioning


class ResizeMode(Enum):
    """Image resize mode options."""
    NONE = "none"
    BY_WIDTH = "by_width"
    BY_HEIGHT = "by_height"
    BY_PERCENTAGE = "by_percentage"


class WatermarkType(Enum):
    """Watermark type options."""
    TEXT = "text"
    IMAGE = "image"
    EXIF_DATE = "exif_date"


@dataclass
class ExportConfig:
    """Configuration for exporting watermarked images."""

    output_dir: Path
    naming_rule: NamingRule = NamingRule.ADD_SUFFIX
    custom_text: str = "_watermarked"
    output_format: OutputFormat = OutputFormat.JPEG

    # Watermark type
    watermark_type: WatermarkType = WatermarkType.EXIF_DATE

    # Text watermark settings
    watermark_text: str = ""  # Custom text for text watermark
    font_family: str = "Arial"
    font_size: int = 300
    font_bold: bool = False
    font_italic: bool = False
    font_color: str = "white"
    font_opacity: int = 100  # 0-100
    text_shadow: bool = False
    text_stroke: bool = False
    stroke_width: int = 2
    position: WatermarkPosition = WatermarkPosition.BOTTOM_RIGHT

    # Image watermark settings
    watermark_image_path: Optional[Path] = None
    watermark_image_scale: float = 1.0  # Scale factor for watermark image
    watermark_image_opacity: int = 100  # 0-100

    # JPEG quality control (0-100)
    jpeg_quality: int = 95

    # Image resize options
    resize_mode: ResizeMode = ResizeMode.NONE
    resize_value: Optional[int] = None  # Width, height, or percentage value

    # Rotation angle (0-360 degrees)
    rotation_angle: float = 0.0

    # Custom position (for manual drag positioning, as percentages of image size)
    custom_position_x: Optional[float] = None  # 0.0 to 1.0
    custom_position_y: Optional[float] = None  # 0.0 to 1.0

    def get_output_filename(self, original_path: Path) -> str:
        """Generate output filename based on naming rule."""
        stem = original_path.stem
        ext = ".jpg" if self.output_format == OutputFormat.JPEG else ".png"

        if self.naming_rule == NamingRule.KEEP_ORIGINAL:
            return f"{stem}{ext}"
        elif self.naming_rule == NamingRule.ADD_PREFIX:
            return f"{self.custom_text}{stem}{ext}"
        else:  # ADD_SUFFIX
            return f"{stem}{self.custom_text}{ext}"
