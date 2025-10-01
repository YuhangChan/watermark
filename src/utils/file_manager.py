from pathlib import Path
from typing import List
from ..models.image_file import ImageFile
from ..core.watermark_processor import WatermarkProcessor


class FileManager:
    """Manages file operations for images."""

    @staticmethod
    def scan_directory(directory: Path) -> List[Path]:
        """
        Recursively scan directory for supported image files.

        Args:
            directory: Directory to scan.

        Returns:
            List of image file paths.
        """
        image_files = []
        if not directory.exists() or not directory.is_dir():
            return image_files

        for file_path in directory.rglob('*'):
            if file_path.is_file() and WatermarkProcessor.is_supported_format(file_path):
                image_files.append(file_path)

        return sorted(image_files)

    @staticmethod
    def get_image_files(paths: List[Path]) -> List[Path]:
        """
        Filter paths to only include supported image files.

        Args:
            paths: List of file/directory paths.

        Returns:
            List of valid image file paths.
        """
        image_files = []
        for path in paths:
            if path.is_file() and WatermarkProcessor.is_supported_format(path):
                image_files.append(path)
            elif path.is_dir():
                image_files.extend(FileManager.scan_directory(path))

        return image_files

    @staticmethod
    def validate_output_directory(
        output_dir: Path,
        output_filename: str,
        source_path: Path
    ) -> bool:
        """
        Check if output will overwrite source file.

        Args:
            output_dir: Output directory.
            output_filename: Output filename.
            source_path: Source file path.

        Returns:
            True if safe, False if will overwrite.
        """
        output_path = output_dir / output_filename
        return output_path.resolve() != source_path.resolve()
