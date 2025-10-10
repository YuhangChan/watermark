import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinterdnd2 import DND_FILES, TkinterDnD
from pathlib import Path
from typing import List, Optional, Dict, Any
from PIL import Image, ImageTk

from ..models.image_file import ImageFile
from ..models.export_config import ExportConfig, NamingRule, OutputFormat, WatermarkPosition, ResizeMode
from ..core.exif_handler import get_exif_date
from ..core.watermark_processor import WatermarkProcessor
from ..utils.file_manager import FileManager
from ..utils.template_manager import TemplateManager


class MainWindow:
    """Main application window."""

    def __init__(self, root: TkinterDnD.Tk):
        """Initialize main window."""
        self.root = root
        self.root.title("图片水印工具")
        self.root.geometry("1000x700")

        self.image_files: List[ImageFile] = []
        self.thumbnails = {}
        self.image_widgets = []  # Store references to image item widgets

        # Initialize template manager
        self.template_manager = TemplateManager()

        self._setup_ui()
        self._setup_menu()
        self._load_startup_config()

        # Save config on window close
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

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

    def _setup_menu(self):
        """Setup menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # Template menu
        template_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="模板", menu=template_menu)
        template_menu.add_command(label="保存当前配置为模板", command=self._save_template)
        template_menu.add_command(label="加载模板", command=self._load_template)
        template_menu.add_command(label="管理模板", command=self._manage_templates)
        template_menu.add_separator()
        template_menu.add_command(label="应用设置", command=self._show_app_settings)

    def _get_current_config_dict(self) -> Dict[str, Any]:
        """Get current configuration as dictionary."""
        resize_mode_map = {
            "不缩放": "none",
            "按宽度": "by_width",
            "按高度": "by_height",
            "按百分比": "by_percentage"
        }

        return {
            "font_size": self.font_size_var.get(),
            "font_color": self.font_color_var.get(),
            "position": self.position_var.get(),
            "output_format": self.output_format_var.get(),
            "jpeg_quality": self.jpeg_quality_var.get(),
            "resize_mode": resize_mode_map[self.resize_mode_var.get()],
            "resize_value": self.resize_value_var.get() if self.resize_mode_var.get() != "不缩放" else None,
            "naming_rule": self.naming_rule_var.get(),
            "custom_text": self.custom_text_var.get(),
            "output_dir": self.output_dir_var.get(),
            "allow_overwrite": self.allow_overwrite_var.get()
        }

    def _apply_config_dict(self, config_dict: Dict[str, Any]):
        """Apply configuration from dictionary."""
        resize_mode_reverse_map = {
            "none": "不缩放",
            "by_width": "按宽度",
            "by_height": "按高度",
            "by_percentage": "按百分比"
        }

        # Apply all configuration values
        if "font_size" in config_dict:
            self.font_size_var.set(config_dict["font_size"])
        if "font_color" in config_dict:
            self.font_color_var.set(config_dict["font_color"])
        if "position" in config_dict:
            self.position_var.set(config_dict["position"])
        if "output_format" in config_dict:
            self.output_format_var.set(config_dict["output_format"])
        if "jpeg_quality" in config_dict:
            self.jpeg_quality_var.set(config_dict["jpeg_quality"])
        if "resize_mode" in config_dict:
            resize_mode = resize_mode_reverse_map.get(config_dict["resize_mode"], "不缩放")
            self.resize_mode_var.set(resize_mode)
        if "resize_value" in config_dict and config_dict["resize_value"] is not None:
            self.resize_value_var.set(config_dict["resize_value"])
        if "naming_rule" in config_dict:
            self.naming_rule_var.set(config_dict["naming_rule"])
        if "custom_text" in config_dict:
            self.custom_text_var.set(config_dict["custom_text"])
        if "output_dir" in config_dict:
            self.output_dir_var.set(config_dict["output_dir"])
        if "allow_overwrite" in config_dict:
            self.allow_overwrite_var.set(config_dict["allow_overwrite"])

    def _load_startup_config(self):
        """Load configuration on startup."""
        config_dict = self.template_manager.get_startup_config()
        if config_dict:
            self._apply_config_dict(config_dict)

    def _on_closing(self):
        """Handle window closing event."""
        # Save current config as last used
        config_dict = self._get_current_config_dict()
        self.template_manager.save_last_config(config_dict)
        self.root.destroy()

    def _save_template(self):
        """Save current configuration as a template."""
        name = simpledialog.askstring("保存模板", "请输入模板名称:")
        if not name:
            return

        config_dict = self._get_current_config_dict()
        if self.template_manager.save_template(name, config_dict):
            messagebox.showinfo("成功", f"模板 '{name}' 已保存")
        else:
            messagebox.showerror("错误", "保存模板失败")

    def _load_template(self):
        """Load a configuration template."""
        templates = self.template_manager.list_templates()
        if not templates:
            messagebox.showinfo("提示", "没有可用的模板")
            return

        # Create selection dialog
        dialog = tk.Toplevel(self.root)
        dialog.title("加载模板")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="选择要加载的模板:", font=('', 10, 'bold')).pack(pady=10)

        # Template listbox
        list_frame = ttk.Frame(dialog)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        template_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
        template_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=template_listbox.yview)

        for template in templates:
            template_listbox.insert(tk.END, template["name"])

        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)

        def load_selected():
            selection = template_listbox.curselection()
            if not selection:
                messagebox.showwarning("警告", "请选择一个模板")
                return

            template_name = template_listbox.get(selection[0])
            config_dict = self.template_manager.load_template(template_name)
            if config_dict:
                self._apply_config_dict(config_dict)
                messagebox.showinfo("成功", f"已加载模板 '{template_name}'")
                dialog.destroy()
            else:
                messagebox.showerror("错误", "加载模板失败")

        ttk.Button(btn_frame, text="加载", command=load_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

    def _manage_templates(self):
        """Manage saved templates."""
        dialog = tk.Toplevel(self.root)
        dialog.title("管理模板")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(dialog, text="已保存的模板:", font=('', 10, 'bold')).pack(pady=10)

        # Template listbox
        list_frame = ttk.Frame(dialog)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        template_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set)
        template_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=template_listbox.yview)

        def refresh_list():
            template_listbox.delete(0, tk.END)
            templates = self.template_manager.list_templates()
            for template in templates:
                display_text = f"{template['name']} ({template.get('created_at', 'Unknown')[:10]})"
                template_listbox.insert(tk.END, display_text)
            return templates

        templates = refresh_list()

        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)

        def delete_selected():
            selection = template_listbox.curselection()
            if not selection:
                messagebox.showwarning("警告", "请选择一个模板")
                return

            idx = selection[0]
            if idx >= len(templates):
                return

            template_name = templates[idx]["name"]
            if messagebox.askyesno("确认", f"确定要删除模板 '{template_name}' 吗?"):
                if self.template_manager.delete_template(template_name):
                    messagebox.showinfo("成功", "模板已删除")
                    nonlocal templates
                    templates = refresh_list()
                else:
                    messagebox.showerror("错误", "删除模板失败")

        def preview_selected():
            selection = template_listbox.curselection()
            if not selection:
                messagebox.showwarning("警告", "请选择一个模板")
                return

            idx = selection[0]
            if idx >= len(templates):
                return

            template_name = templates[idx]["name"]
            config_dict = self.template_manager.load_template(template_name)
            if config_dict:
                preview_text = "\n".join([f"{k}: {v}" for k, v in config_dict.items()])
                messagebox.showinfo(f"模板预览: {template_name}", preview_text)
            else:
                messagebox.showerror("错误", "加载模板失败")

        ttk.Button(btn_frame, text="预览", command=preview_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除", command=delete_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="关闭", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

    def _show_app_settings(self):
        """Show application settings dialog."""
        dialog = tk.Toplevel(self.root)
        dialog.title("应用设置")
        dialog.geometry("450x250")
        dialog.transient(self.root)
        dialog.grab_set()

        # Load current settings
        settings = self.template_manager.load_app_settings()

        # Startup mode frame
        startup_frame = ttk.LabelFrame(dialog, text="启动行为", padding=10)
        startup_frame.pack(fill=tk.X, padx=10, pady=10)

        startup_mode_var = tk.StringVar(value=settings.get("startup_mode", "last_used"))

        ttk.Radiobutton(
            startup_frame,
            text="使用上次关闭时的配置",
            variable=startup_mode_var,
            value="last_used"
        ).pack(anchor=tk.W, pady=5)

        default_template_frame = ttk.Frame(startup_frame)
        default_template_frame.pack(anchor=tk.W, pady=5)

        ttk.Radiobutton(
            default_template_frame,
            text="使用指定默认模板:",
            variable=startup_mode_var,
            value="default_template"
        ).pack(side=tk.LEFT)

        default_template_var = tk.StringVar(value=settings.get("default_template", ""))
        template_combo = ttk.Combobox(default_template_frame, textvariable=default_template_var, width=20)
        templates = self.template_manager.list_templates()
        template_combo['values'] = [t["name"] for t in templates]
        template_combo.pack(side=tk.LEFT, padx=5)

        # Buttons
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)

        def save_settings():
            new_settings = {
                "startup_mode": startup_mode_var.get(),
                "default_template": default_template_var.get()
            }
            if self.template_manager.save_app_settings(new_settings):
                messagebox.showinfo("成功", "设置已保存")
                dialog.destroy()
            else:
                messagebox.showerror("错误", "保存设置失败")

        ttk.Button(btn_frame, text="保存", command=save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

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

        # Image list with thumbnails using Canvas
        list_container = ttk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.image_canvas = tk.Canvas(list_container, yscrollcommand=scrollbar.set)
        self.image_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.image_canvas.yview)

        # Frame inside canvas to hold image items
        self.image_list_frame = ttk.Frame(self.image_canvas)
        self.canvas_window = self.image_canvas.create_window((0, 0), window=self.image_list_frame, anchor=tk.NW)

        # Bind canvas resize event
        self.image_canvas.bind('<Configure>', self._on_canvas_configure)
        self.image_list_frame.bind('<Configure>', self._on_frame_configure)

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

        # JPEG quality slider (only visible when JPEG is selected)
        self.jpeg_quality_label = ttk.Label(settings_frame, text="JPEG质量:")
        self.jpeg_quality_label.grid(row=row, column=0, sticky=tk.W, pady=5)

        quality_frame = ttk.Frame(settings_frame)
        quality_frame.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5)

        self.jpeg_quality_var = tk.IntVar(value=95)
        self.jpeg_quality_slider = ttk.Scale(
            quality_frame,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            variable=self.jpeg_quality_var,
            command=self._on_quality_change
        )
        self.jpeg_quality_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.jpeg_quality_value_label = ttk.Label(quality_frame, text="95", width=3)
        self.jpeg_quality_value_label.pack(side=tk.LEFT, padx=(5, 0))
        row += 1

        # Bind output format change to show/hide quality slider
        self.output_format_var.trace_add('write', self._on_output_format_change)

        ttk.Separator(settings_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Image resize options
        ttk.Label(settings_frame, text="图片缩放:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.resize_mode_var = tk.StringVar(value="不缩放")
        resize_combo = ttk.Combobox(settings_frame, textvariable=self.resize_mode_var, width=13, state='readonly')
        resize_combo['values'] = ('不缩放', '按宽度', '按高度', '按百分比')
        resize_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        # Resize value input (only visible when resize mode is not "none")
        self.resize_value_label = ttk.Label(settings_frame, text="缩放值:")
        self.resize_value_label.grid(row=row, column=0, sticky=tk.W, pady=5)
        self.resize_value_label.grid_remove()  # Hide by default

        self.resize_value_var = tk.IntVar(value=1920)
        self.resize_value_entry = ttk.Entry(settings_frame, textvariable=self.resize_value_var, width=15)
        self.resize_value_entry.grid(row=row, column=1, sticky=tk.W, pady=5)
        self.resize_value_entry.grid_remove()  # Hide by default
        row += 1

        # Bind resize mode change to show/hide value input
        self.resize_mode_var.trace_add('write', self._on_resize_mode_change)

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

        # Allow overwrite checkbox (only visible when keep_original is selected)
        self.allow_overwrite_var = tk.BooleanVar(value=False)
        self.allow_overwrite_checkbox = ttk.Checkbutton(
            settings_frame,
            text="允许覆盖原文件",
            variable=self.allow_overwrite_var
        )
        self.allow_overwrite_checkbox.grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        self.allow_overwrite_checkbox.grid_remove()  # Hide by default
        row += 1

        # Bind naming rule change to show/hide checkbox
        self.naming_rule_var.trace_add('write', self._on_naming_rule_change)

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

    def _on_canvas_configure(self, event):
        """Handle canvas resize."""
        self.image_canvas.itemconfig(self.canvas_window, width=event.width)

    def _on_frame_configure(self, event):
        """Update canvas scroll region when frame changes."""
        self.image_canvas.configure(scrollregion=self.image_canvas.bbox("all"))

    def _create_thumbnail(self, img_path: Path) -> Optional[ImageTk.PhotoImage]:
        """Create a thumbnail for the image."""
        try:
            img = Image.open(img_path)
            img.thumbnail((60, 60), Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception:
            return None

    def _add_image_item(self, image_file: ImageFile):
        """Add an image item to the list with thumbnail and name."""
        item_frame = ttk.Frame(self.image_list_frame, relief=tk.RAISED, borderwidth=1)
        item_frame.pack(fill=tk.X, padx=5, pady=2)

        # Create thumbnail
        thumbnail = self._create_thumbnail(image_file.path)
        if thumbnail:
            self.thumbnails[image_file.path] = thumbnail  # Keep reference
            thumb_label = ttk.Label(item_frame, image=thumbnail)
            thumb_label.pack(side=tk.LEFT, padx=5, pady=5)

        # Create text frame
        text_frame = ttk.Frame(item_frame)
        text_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # File name
        name_label = ttk.Label(text_frame, text=image_file.path.name, font=('', 9, 'bold'))
        name_label.pack(anchor=tk.W)

        # EXIF date
        if image_file.exif_date:
            date_text = f"日期: {image_file.exif_date}"
        else:
            date_text = "无EXIF日期"
        date_label = ttk.Label(text_frame, text=date_text, font=('', 8), foreground='gray')
        date_label.pack(anchor=tk.W)

        self.image_widgets.append(item_frame)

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

            # Add to visual list
            self._add_image_item(image_file)

        self._update_status()

    def _clear_list(self):
        """Clear image list."""
        self.image_files.clear()
        self.thumbnails.clear()

        # Destroy all image widgets
        for widget in self.image_widgets:
            widget.destroy()
        self.image_widgets.clear()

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

    def _on_naming_rule_change(self, *args):
        """Show/hide the allow overwrite checkbox based on naming rule."""
        if self.naming_rule_var.get() == "keep_original":
            self.allow_overwrite_checkbox.grid()
        else:
            self.allow_overwrite_checkbox.grid_remove()
            self.allow_overwrite_var.set(False)  # Reset when hidden

    def _on_quality_change(self, value):
        """Update quality label when slider changes."""
        self.jpeg_quality_value_label.config(text=str(int(float(value))))

    def _on_output_format_change(self, *args):
        """Show/hide JPEG quality slider based on output format."""
        if self.output_format_var.get() == "JPEG":
            self.jpeg_quality_label.grid()
            self.jpeg_quality_slider.master.grid()
        else:
            self.jpeg_quality_label.grid_remove()
            self.jpeg_quality_slider.master.grid_remove()

    def _on_resize_mode_change(self, *args):
        """Show/hide resize value input based on resize mode."""
        mode = self.resize_mode_var.get()
        if mode != "不缩放":
            self.resize_value_label.grid()
            self.resize_value_entry.grid()
            # Update placeholder text based on mode
            if mode == "按宽度":
                self.resize_value_var.set(1920)
            elif mode == "按高度":
                self.resize_value_var.set(1080)
            elif mode == "按百分比":
                self.resize_value_var.set(80)
        else:
            self.resize_value_label.grid_remove()
            self.resize_value_entry.grid_remove()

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

        # Map resize mode from Chinese to enum
        resize_mode_map = {
            "不缩放": ResizeMode.NONE,
            "按宽度": ResizeMode.BY_WIDTH,
            "按高度": ResizeMode.BY_HEIGHT,
            "按百分比": ResizeMode.BY_PERCENTAGE
        }
        resize_mode = resize_mode_map[self.resize_mode_var.get()]
        resize_value = self.resize_value_var.get() if resize_mode != ResizeMode.NONE else None

        return ExportConfig(
            output_dir=output_path,
            naming_rule=naming_rule,
            custom_text=self.custom_text_var.get(),
            output_format=output_format,
            font_size=self.font_size_var.get(),
            font_color=self.font_color_var.get(),
            position=position,
            jpeg_quality=self.jpeg_quality_var.get(),
            resize_mode=resize_mode,
            resize_value=resize_value
        )

    def _process_images(self):
        """Process all images with watermarks."""
        if not self.image_files:
            messagebox.showwarning("警告", "请先添加图片")
            return

        config = self._get_export_config()
        if not config:
            return

        # Check for overwrite condition
        naming_rule = self.naming_rule_var.get()
        if naming_rule == "keep_original" and not self.allow_overwrite_var.get():
            # Check if output directory matches any input directory
            output_dir = Path(self.output_dir_var.get()).resolve()
            for img_file in self.image_files:
                input_dir = img_file.path.parent.resolve()
                if output_dir == input_dir:
                    messagebox.showerror(
                        "错误",
                        "选择了保留原名且输出目录与原目录相同,将会覆盖原文件!\n\n"
                        "请执行以下操作之一:\n"
                        "1. 选中\"允许覆盖原文件\"复选框\n"
                        "2. 更改输出目录\n"
                        "3. 选择其他命名规则(添加前缀或后缀)"
                    )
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
