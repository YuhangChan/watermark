from datetime import datetime
from pathlib import Path
from typing import Optional
from PIL import Image, ExifTags


def get_exif_date(image_path: Path) -> Optional[str]:
    """
    Extract shooting date from image EXIF information.

    Args:
        image_path: Path to the image file.

    Returns:
        Date string in 'YYYY-MM-DD' format, or None if not found.
    """
    try:
        img = Image.open(image_path)
        exif_data = img._getexif()
        if not exif_data:
            return None

        for tag_id, value in exif_data.items():
            tag = ExifTags.TAGS.get(tag_id, tag_id)
            if tag == 'DateTimeOriginal':
                date_obj = datetime.strptime(value, '%Y:%m:%d %H:%M:%S')
                return date_obj.strftime('%Y-%m-%d')

        return None

    except Exception as e:
        print(f"Error extracting EXIF from {image_path.name}: {e}")
        return None
