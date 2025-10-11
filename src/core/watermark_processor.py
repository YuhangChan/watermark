from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from ..models.export_config import ExportConfig, OutputFormat, WatermarkPosition, ResizeMode, WatermarkType


class WatermarkProcessor:
    """Handles watermark application to images."""

    SUPPORTED_INPUT_FORMATS = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}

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
        """Load font from system with specified family and style."""
        font_paths = self._get_font_paths()

        for font_path in font_paths:
            try:
                return ImageFont.truetype(font_path, self.config.font_size)
            except IOError:
                continue

        # Fallback to default
        return ImageFont.load_default()

    def _get_font_paths(self) -> list:
        """Get font file paths based on font family and style."""
        font_family = self.config.font_family.lower()
        font_paths = []

        # Windows fonts directory
        windows_fonts = "C:/Windows/Fonts/"

        # Common font mappings
        font_map = {
            "arial": ["arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"],
            "times new roman": ["times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"],
            "courier new": ["cour.ttf", "courbd.ttf", "couri.ttf", "courbi.ttf"],
            "comic sans ms": ["comic.ttf", "comicbd.ttf", "comici.ttf"],
            "verdana": ["verdana.ttf", "verdanab.ttf", "verdanai.ttf", "verdanaz.ttf"],
            "georgia": ["georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf"],
            "calibri": ["calibri.ttf", "calibrib.ttf", "calibrii.ttf", "calibriz.ttf"],
        }

        font_files = font_map.get(font_family, ["arial.ttf"])

        # Select based on style
        if self.config.font_bold and self.config.font_italic:
            font_file = font_files[3] if len(font_files) > 3 else font_files[0]
        elif self.config.font_bold:
            font_file = font_files[1] if len(font_files) > 1 else font_files[0]
        elif self.config.font_italic:
            font_file = font_files[2] if len(font_files) > 2 else font_files[0]
        else:
            font_file = font_files[0]

        font_paths.append(windows_fonts + font_file)
        font_paths.append(font_file)

        # Linux fallback
        font_paths.append("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")

        return font_paths

    def add_watermark(
        self,
        image_path: Path,
        watermark_text: str
    ) -> Optional[Image.Image]:
        """
        Add watermark to an image.

        Args:
            image_path: Path to the source image.
            watermark_text: Text to use as watermark (EXIF date or custom text).

        Returns:
            Watermarked image or None if failed.
        """
        try:
            image = Image.open(image_path).convert("RGBA")

            # Resize image if needed
            if self.config.resize_mode != ResizeMode.NONE:
                image = self._resize_image(image)

            # Apply watermark based on type
            if self.config.watermark_type == WatermarkType.IMAGE:
                watermarked_image = self._add_image_watermark(image)
            else:  # TEXT or EXIF_DATE
                watermarked_image = self._add_text_watermark(image, watermark_text)

            return watermarked_image

        except Exception as e:
            print(f"Error adding watermark to {image_path.name}: {e}")
            return None

    def _add_text_watermark(self, image: Image.Image, text: str) -> Image.Image:
        """Add text watermark with advanced styling."""
        # Create text layer
        txt_layer = Image.new("RGBA", image.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(txt_layer)

        # Get text dimensions
        try:
            text_bbox = draw.textbbox((0, 0), text, font=self.font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]
        except AttributeError:
            text_width, text_height = draw.textsize(text, font=self.font)

        # Calculate position
        img_width, img_height = image.size
        text_position = self._calculate_position(
            img_width, img_height, text_width, text_height
        )

        # Convert color string to RGBA with opacity
        text_color = self._parse_color_with_opacity(
            self.config.font_color,
            self.config.font_opacity
        )

        # If rotation is needed, create a separate layer for text
        if self.config.rotation_angle != 0:
            # Create a larger temporary image to hold rotated text
            max_dim = int(max(text_width, text_height) * 2)
            temp_layer = Image.new("RGBA", (max_dim, max_dim), (255, 255, 255, 0))
            temp_draw = ImageDraw.Draw(temp_layer)

            # Center position for temporary layer
            temp_x = (max_dim - text_width) // 2
            temp_y = (max_dim - text_height) // 2

            # Draw shadow if enabled
            if self.config.text_shadow:
                shadow_offset = 2
                shadow_color = (0, 0, 0, int(255 * self.config.font_opacity / 100 * 0.5))
                shadow_pos = (temp_x + shadow_offset, temp_y + shadow_offset)
                temp_draw.text(shadow_pos, text, font=self.font, fill=shadow_color)

            # Draw stroke if enabled
            if self.config.text_stroke:
                stroke_color = (0, 0, 0, int(255 * self.config.font_opacity / 100))
                for adj_x in range(-self.config.stroke_width, self.config.stroke_width + 1):
                    for adj_y in range(-self.config.stroke_width, self.config.stroke_width + 1):
                        if adj_x != 0 or adj_y != 0:
                            stroke_pos = (temp_x + adj_x, temp_y + adj_y)
                            temp_draw.text(stroke_pos, text, font=self.font, fill=stroke_color)

            # Draw main text
            temp_draw.text((temp_x, temp_y), text, font=self.font, fill=text_color)

            # Rotate the temporary layer
            rotated = temp_layer.rotate(-self.config.rotation_angle, expand=True, resample=Image.BICUBIC)

            # Calculate paste position on main layer
            paste_x = int(text_position[0] - (rotated.width - text_width) / 2)
            paste_y = int(text_position[1] - (rotated.height - text_height) / 2)

            # Paste rotated text onto main layer
            txt_layer.paste(rotated, (paste_x, paste_y), rotated)
        else:
            # Draw shadow if enabled
            if self.config.text_shadow:
                shadow_offset = 2
                shadow_color = (0, 0, 0, int(255 * self.config.font_opacity / 100 * 0.5))
                shadow_pos = (text_position[0] + shadow_offset, text_position[1] + shadow_offset)
                draw.text(shadow_pos, text, font=self.font, fill=shadow_color)

            # Draw stroke if enabled
            if self.config.text_stroke:
                stroke_color = (0, 0, 0, int(255 * self.config.font_opacity / 100))
                for adj_x in range(-self.config.stroke_width, self.config.stroke_width + 1):
                    for adj_y in range(-self.config.stroke_width, self.config.stroke_width + 1):
                        if adj_x != 0 or adj_y != 0:
                            stroke_pos = (text_position[0] + adj_x, text_position[1] + adj_y)
                            draw.text(stroke_pos, text, font=self.font, fill=stroke_color)

            # Draw main text
            draw.text(text_position, text, font=self.font, fill=text_color)

        # Composite layers
        return Image.alpha_composite(image, txt_layer)

    def _add_image_watermark(self, image: Image.Image) -> Image.Image:
        """Add image watermark."""
        if not self.config.watermark_image_path or not self.config.watermark_image_path.exists():
            return image

        try:
            # Load watermark image
            watermark = Image.open(self.config.watermark_image_path).convert("RGBA")

            # Scale watermark
            if self.config.watermark_image_scale != 1.0:
                new_size = (
                    int(watermark.width * self.config.watermark_image_scale),
                    int(watermark.height * self.config.watermark_image_scale)
                )
                watermark = watermark.resize(new_size, Image.Resampling.LANCZOS)

            # Rotate watermark if needed
            if self.config.rotation_angle != 0:
                watermark = watermark.rotate(-self.config.rotation_angle, expand=True, resample=Image.BICUBIC)

            # Apply opacity
            if self.config.watermark_image_opacity < 100:
                alpha = watermark.split()[3]
                alpha = alpha.point(lambda p: int(p * self.config.watermark_image_opacity / 100))
                watermark.putalpha(alpha)

            # Calculate position
            img_width, img_height = image.size
            wm_width, wm_height = watermark.size
            position = self._calculate_position(img_width, img_height, wm_width, wm_height)

            # Create layer and paste watermark
            watermark_layer = Image.new("RGBA", image.size, (255, 255, 255, 0))
            watermark_layer.paste(watermark, (int(position[0]), int(position[1])), watermark)

            # Composite
            return Image.alpha_composite(image, watermark_layer)

        except Exception as e:
            print(f"Error adding image watermark: {e}")
            return image

    def _parse_color_with_opacity(self, color: str, opacity: int) -> tuple:
        """Parse color string and apply opacity."""
        color_map = {
            "white": (255, 255, 255),
            "black": (0, 0, 0),
            "red": (255, 0, 0),
            "green": (0, 255, 0),
            "blue": (0, 0, 255),
            "yellow": (255, 255, 0),
            "cyan": (0, 255, 255),
            "magenta": (255, 0, 255),
        }

        # Get RGB values
        if color.startswith("#"):
            # Hex color
            color = color.lstrip("#")
            rgb = tuple(int(color[i:i+2], 16) for i in (0, 2, 4))
        else:
            # Named color
            rgb = color_map.get(color.lower(), (255, 255, 255))

        # Add alpha channel
        alpha = int(255 * opacity / 100)
        return (*rgb, alpha)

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
        # Check if custom position is set
        if (self.config.position == WatermarkPosition.CUSTOM and
            self.config.custom_position_x is not None and
            self.config.custom_position_y is not None):
            # Convert percentage to pixel position
            x = self.config.custom_position_x * img_width
            y = self.config.custom_position_y * img_height
            return (x, y)

        margin = 10
        position_map = {
            WatermarkPosition.TOP_LEFT: (margin, margin),
            WatermarkPosition.TOP_CENTER: ((img_width - text_width) / 2, margin),
            WatermarkPosition.TOP_RIGHT: (img_width - text_width - margin, margin),
            WatermarkPosition.MIDDLE_LEFT: (margin, (img_height - text_height) / 2),
            WatermarkPosition.CENTER: ((img_width - text_width) / 2, (img_height - text_height) / 2),
            WatermarkPosition.MIDDLE_RIGHT: (img_width - text_width - margin, (img_height - text_height) / 2),
            WatermarkPosition.BOTTOM_LEFT: (margin, img_height - text_height - margin),
            WatermarkPosition.BOTTOM_CENTER: ((img_width - text_width) / 2, img_height - text_height - margin),
            WatermarkPosition.BOTTOM_RIGHT: (img_width - text_width - margin, img_height - text_height - margin)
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
