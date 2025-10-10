from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional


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
    TOP_RIGHT = "top-right"
    BOTTOM_LEFT = "bottom-left"
    BOTTOM_RIGHT = "bottom-right"
    CENTER = "center"


class ResizeMode(Enum):
    """Image resize mode options."""
    NONE = "none"
    BY_WIDTH = "by_width"
    BY_HEIGHT = "by_height"
    BY_PERCENTAGE = "by_percentage"


@dataclass
class ExportConfig:
    """Configuration for exporting watermarked images."""

    output_dir: Path
    naming_rule: NamingRule = NamingRule.ADD_SUFFIX
    custom_text: str = "_watermarked"
    output_format: OutputFormat = OutputFormat.JPEG
    font_size: int = 36
    font_color: str = "white"
    position: WatermarkPosition = WatermarkPosition.BOTTOM_RIGHT

    # JPEG quality control (0-100)
    jpeg_quality: int = 95

    # Image resize options
    resize_mode: ResizeMode = ResizeMode.NONE
    resize_value: Optional[int] = None  # Width, height, or percentage value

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
