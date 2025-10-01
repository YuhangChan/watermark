import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
from pathlib import Path
from typing import List, Optional
from PIL import Image, ImageTk

from ..models.image_file import ImageFile
from ..models.export_config import ExportConfig, NamingRule, OutputFormat, WatermarkPosition
from ..core.exif_handler import get_exif_date
from ..core.watermark_processor import WatermarkProcessor
from ..utils.file_manager import FileManager


class MainWindow:
    """Main application window."""

    def __init__(self, root: TkinterDnD.Tk):
        """Initialize main window."""
        self.root = root
        self.root.title("图片水印工具")
        self.root.geometry("1000x700")

        self.image_files: List[ImageFile] = []
        self.thumbnails = {}

        self._setup_ui()

    def _setup_ui(self):
        """Setup UI components."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # Left panel - Image list
        self._setup_image_list_panel(main_frame)

        # Right panel - Settings
        self._setup_settings_panel(main_frame)

        # Bottom panel - Actions
        self._setup_action_panel(main_frame)

        # Configure grid weights
        main_frame.columnconfigure(0, weight=2)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)

    def _setup_image_list_panel(self, parent):
        """Setup left panel with image list."""
        list_frame = ttk.LabelFrame(parent, text="图片列表", padding="10")
        list_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))

        # Buttons
        btn_frame = ttk.Frame(list_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(btn_frame, text="添加文件", command=self._add_files).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="添加文件夹", command=self._add_folder).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="清空列表", command=self._clear_list).pack(side=tk.LEFT, padx=2)

        # Drag & Drop area
        drop_label = ttk.Label(list_frame, text="拖拽图片或文件夹到此处",
                              relief=tk.GROOVE, padding=20)
        drop_label.pack(fill=tk.X, pady=(0, 10))
        drop_label.drop_target_register(DND_FILES)
        drop_label.dnd_bind('<<Drop>>', self._on_drop)

        # Image listbox with scrollbar
        list_container = ttk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.image_listbox = tk.Listbox(list_container, yscrollcommand=scrollbar.set, height=20)
        self.image_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.image_listbox.yview)

        # Status label
        self.status_label = ttk.Label(list_frame, text="未加载图片")
        self.status_label.pack(fill=tk.X, pady=(5, 0))

    def _setup_settings_panel(self, parent):
        """Setup right panel with settings."""
        settings_frame = ttk.LabelFrame(parent, text="水印设置", padding="10")
        settings_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))

        row = 0

        # Font size
        ttk.Label(settings_frame, text="字体大小:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.font_size_var = tk.IntVar(value=36)
        ttk.Spinbox(settings_frame, from_=10, to=200, textvariable=self.font_size_var, width=15).grid(
            row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        # Font color
        ttk.Label(settings_frame, text="字体颜色:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.font_color_var = tk.StringVar(value="white")
        color_combo = ttk.Combobox(settings_frame, textvariable=self.font_color_var, width=13)
        color_combo['values'] = ('white', 'black', 'red', 'blue', 'green', 'yellow')
        color_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        # Position
        ttk.Label(settings_frame, text="水印位置:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.position_var = tk.StringVar(value="bottom-right")
        position_combo = ttk.Combobox(settings_frame, textvariable=self.position_var, width=13)
        position_combo['values'] = ('top-left', 'top-right', 'bottom-left', 'bottom-right', 'center')
        position_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Output format
        ttk.Label(settings_frame, text="输出格式:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.output_format_var = tk.StringVar(value="JPEG")
        format_frame = ttk.Frame(settings_frame)
        format_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(format_frame, text="JPEG", variable=self.output_format_var,
                       value="JPEG").pack(side=tk.LEFT)
        ttk.Radiobutton(format_frame, text="PNG", variable=self.output_format_var,
                       value="PNG").pack(side=tk.LEFT)
        row += 1

        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Naming rule
        ttk.Label(settings_frame, text="文件命名:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.naming_rule_var = tk.StringVar(value="add_suffix")
        naming_frame = ttk.Frame(settings_frame)
        naming_frame.grid(row=row, column=1, sticky=tk.W, pady=5, columnspan=2)
        ttk.Radiobutton(naming_frame, text="保留原名", variable=self.naming_rule_var,
                       value="keep_original").pack(anchor=tk.W)
        ttk.Radiobutton(naming_frame, text="添加前缀", variable=self.naming_rule_var,
                       value="add_prefix").pack(anchor=tk.W)
        ttk.Radiobutton(naming_frame, text="添加后缀", variable=self.naming_rule_var,
                       value="add_suffix").pack(anchor=tk.W)
        row += 1

        # Custom text
        ttk.Label(settings_frame, text="自定义文本:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.custom_text_var = tk.StringVar(value="_watermarked")
        ttk.Entry(settings_frame, textvariable=self.custom_text_var, width=15).grid(
            row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Output directory
        ttk.Label(settings_frame, text="输出目录:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.output_dir_var = tk.StringVar(value="")
        ttk.Entry(settings_frame, textvariable=self.output_dir_var, width=15).grid(
            row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1

        ttk.Button(settings_frame, text="选择输出目录", command=self._select_output_dir).grid(
            row=row, column=0, columnspan=2, pady=10)

    def _setup_action_panel(self, parent):
        """Setup bottom action panel."""
        action_frame = ttk.Frame(parent, padding="10")
        action_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(action_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))

        btn_frame = ttk.Frame(action_frame)
        btn_frame.pack()

        ttk.Button(btn_frame, text="开始处理", command=self._process_images,
                  style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="退出", command=self.root.quit).pack(side=tk.LEFT, padx=5)

    def _add_files(self):
        """Add files via file dialog."""
        files = filedialog.askopenfilenames(
            title="选择图片文件",
            filetypes=[
                ("图片文件", "*.jpg *.jpeg *.png *.bmp *.tiff"),
                ("所有文件", "*.*")
            ]
        )
        if files:
            paths = [Path(f) for f in files]
            self._load_images(paths)

    def _add_folder(self):
        """Add folder via folder dialog."""
        folder = filedialog.askdirectory(title="选择文件夹")
        if folder:
            self._load_images([Path(folder)])

    def _on_drop(self, event):
        """Handle drag and drop."""
        files = self.root.tk.splitlist(event.data)
        paths = [Path(f) for f in files]
        self._load_images(paths)

    def _load_images(self, paths: List[Path]):
        """Load images from paths."""
        image_paths = FileManager.get_image_files(paths)

        for img_path in image_paths:
            # Avoid duplicates
            if any(img.path == img_path for img in self.image_files):
                continue

            exif_date = get_exif_date(img_path)
            image_file = ImageFile(path=img_path, exif_date=exif_date)
            self.image_files.append(image_file)

            display_text = f"{img_path.name}"
            if exif_date:
                display_text += f" (日期: {exif_date})"
            else:
                display_text += " (无EXIF日期)"

            self.image_listbox.insert(tk.END, display_text)

        self._update_status()

    def _clear_list(self):
        """Clear image list."""
        self.image_files.clear()
        self.image_listbox.delete(0, tk.END)
        self._update_status()

    def _update_status(self):
        """Update status label."""
        count = len(self.image_files)
        self.status_label.config(text=f"已加载 {count} 张图片")

    def _select_output_dir(self):
        """Select output directory."""
        directory = filedialog.askdirectory(title="选择输出目录")
        if directory:
            self.output_dir_var.set(directory)

    def _get_export_config(self) -> Optional[ExportConfig]:
        """Build export configuration from UI."""
        output_dir = self.output_dir_var.get()
        if not output_dir:
            messagebox.showerror("错误", "请选择输出目录")
            return None

        output_path = Path(output_dir)
        if not output_path.exists():
            try:
                output_path.mkdir(parents=True)
            except Exception as e:
                messagebox.showerror("错误", f"无法创建输出目录: {e}")
                return None

        # Map string values to enums
        naming_rule = NamingRule(self.naming_rule_var.get())
        output_format = OutputFormat[self.output_format_var.get()]
        position = WatermarkPosition(self.position_var.get())

        return ExportConfig(
            output_dir=output_path,
            naming_rule=naming_rule,
            custom_text=self.custom_text_var.get(),
            output_format=output_format,
            font_size=self.font_size_var.get(),
            font_color=self.font_color_var.get(),
            position=position
        )

    def _process_images(self):
        """Process all images with watermarks."""
        if not self.image_files:
            messagebox.showwarning("警告", "请先添加图片")
            return

        config = self._get_export_config()
        if not config:
            return

        processor = WatermarkProcessor(config)
        total = len(self.image_files)
        success_count = 0
        skip_count = 0
        overwrite_warnings = []

        self.progress_var.set(0)

        for i, img_file in enumerate(self.image_files):
            # Check if watermark text is available
            if not img_file.exif_date:
                skip_count += 1
                self.progress_var.set((i + 1) / total * 100)
                self.root.update_idletasks()
                continue

            # Check for overwrite
            output_filename = config.get_output_filename(img_file.path)
            if not FileManager.validate_output_directory(config.output_dir, output_filename, img_file.path):
                overwrite_warnings.append(img_file.path.name)

            # Process image
            watermarked = processor.add_watermark(img_file.path, img_file.exif_date)
            if watermarked:
                output_path = config.output_dir / output_filename
                if processor.save_image(watermarked, output_path):
                    success_count += 1

            # Update progress
            self.progress_var.set((i + 1) / total * 100)
            self.root.update_idletasks()

        # Show results
        message = f"处理完成!\n成功: {success_count}\n跳过(无日期): {skip_count}"
        if overwrite_warnings:
            message += f"\n\n警告: 以下文件可能覆盖原文件:\n" + "\n".join(overwrite_warnings[:5])
            if len(overwrite_warnings) > 5:
                message += f"\n... 及其他 {len(overwrite_warnings) - 5} 个文件"

        messagebox.showinfo("完成", message)
        self.progress_var.set(0)
