from dataclasses import dataclass
from typing import Optional
from pathlib import Path


@dataclass
class ImageFile:
    """Represents an image file with its metadata."""

    path: Path
    exif_date: Optional[str] = None
    thumbnail: Optional[any] = None

    @property
    def filename(self) -> str:
        """Returns the filename."""
        return self.path.name

    @property
    def size(self) -> int:
        """Returns the file size in bytes."""
        return self.path.stat().st_size if self.path.exists() else 0

    def __str__(self) -> str:
        return f"{self.filename} ({self.format_size()})"

    def format_size(self) -> str:
        """Format file size in human-readable format."""
        size = self.size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
