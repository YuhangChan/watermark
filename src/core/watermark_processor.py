from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw, ImageFont
from ..models.export_config import ExportConfig, OutputFormat, WatermarkPosition, ResizeMode


class WatermarkProcessor:
    """Handles watermark application to images."""

    SUPPORTED_INPUT_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
    DEFAULT_FONT_PATHS = [
        "arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]

    def __init__(self, config: ExportConfig):
        """
        Initialize watermark processor.

        Args:
            config: Export configuration.
        """
        self.config = config
        self._font: Optional[ImageFont.ImageFont] = None

    @property
    def font(self) -> ImageFont.ImageFont:
        """Get or load font."""
        if self._font is None:
            self._font = self._load_font()
        return self._font

    def _load_font(self) -> ImageFont.ImageFont:
        """Load font from system."""
        for font_path in self.DEFAULT_FONT_PATHS:
            try:
                return ImageFont.truetype(font_path, self.config.font_size)
            except IOError:
                continue
        return ImageFont.load_default()

    def add_watermark(
        self,
        image_path: Path,
        watermark_text: str
    ) -> Optional[Image.Image]:
        """
        Add watermark to an image.

        Args:
            image_path: Path to the source image.
            watermark_text: Text to use as watermark.

        Returns:
            Watermarked image or None if failed.
        """
        try:
            image = Image.open(image_path).convert("RGBA")

            # Resize image if needed
            if self.config.resize_mode != ResizeMode.NONE:
                image = self._resize_image(image)

            txt_layer = Image.new("RGBA", image.size, (255, 255, 255, 0))
            draw = ImageDraw.Draw(txt_layer)

            # Get text dimensions
            try:
                text_bbox = draw.textbbox((0, 0), watermark_text, font=self.font)
                text_width = text_bbox[2] - text_bbox[0]
                text_height = text_bbox[3] - text_bbox[1]
            except AttributeError:
                text_width, text_height = draw.textsize(watermark_text, font=self.font)

            # Calculate position
            img_width, img_height = image.size
            text_position = self._calculate_position(
                img_width, img_height, text_width, text_height
            )

            # Draw watermark
            draw.text(text_position, watermark_text, font=self.font, fill=self.config.font_color)

            # Composite layers
            watermarked_image = Image.alpha_composite(image, txt_layer)

            return watermarked_image

        except Exception as e:
            print(f"Error adding watermark to {image_path.name}: {e}")
            return None

    def _resize_image(self, image: Image.Image) -> Image.Image:
        """
        Resize image based on configuration.

        Args:
            image: Source image to resize.

        Returns:
            Resized image.
        """
        if self.config.resize_mode == ResizeMode.NONE or self.config.resize_value is None:
            return image

        width, height = image.size

        if self.config.resize_mode == ResizeMode.BY_WIDTH:
            new_width = self.config.resize_value
            new_height = int(height * (new_width / width))
        elif self.config.resize_mode == ResizeMode.BY_HEIGHT:
            new_height = self.config.resize_value
            new_width = int(width * (new_height / height))
        elif self.config.resize_mode == ResizeMode.BY_PERCENTAGE:
            scale = self.config.resize_value / 100.0
            new_width = int(width * scale)
            new_height = int(height * scale)
        else:
            return image

        return image.resize((new_width, new_height), Image.Resampling.LANCZOS)

    def _calculate_position(
        self,
        img_width: int,
        img_height: int,
        text_width: int,
        text_height: int
    ) -> tuple[float, float]:
        """Calculate watermark position based on configuration."""
        margin = 10
        position_map = {
            WatermarkPosition.TOP_LEFT: (margin, margin),
            WatermarkPosition.TOP_RIGHT: (img_width - text_width - margin, margin),
            WatermarkPosition.BOTTOM_LEFT: (margin, img_height - text_height - margin),
            WatermarkPosition.BOTTOM_RIGHT: (img_width - text_width - margin, img_height - text_height - margin),
            WatermarkPosition.CENTER: ((img_width - text_width) / 2, (img_height - text_height) / 2)
        }
        return position_map.get(self.config.position, position_map[WatermarkPosition.BOTTOM_RIGHT])

    def save_image(self, image: Image.Image, output_path: Path) -> bool:
        """
        Save watermarked image to file.

        Args:
            image: The image to save.
            output_path: Destination path.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Convert based on output format
            if self.config.output_format == OutputFormat.JPEG:
                output_image = image.convert("RGB")
                output_image.save(output_path, "JPEG", quality=self.config.jpeg_quality)
            else:  # PNG
                output_image = image.convert("RGBA")
                output_image.save(output_path, "PNG")
            return True
        except Exception as e:
            print(f"Error saving image to {output_path}: {e}")
            return False

    @classmethod
    def is_supported_format(cls, file_path: Path) -> bool:
        """Check if file format is supported."""
        return file_path.suffix.lower() in cls.SUPPORTED_INPUT_FORMATS
