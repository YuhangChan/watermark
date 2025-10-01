"""
Image Watermark Desktop Application

A Windows desktop application for adding EXIF date watermarks to images.
"""

import sys
from tkinterdnd2 import TkinterDnD
from src.ui import MainWindow


def main():
    """Application entry point."""
    root = TkinterDnD.Tk()
    app = MainWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
