import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinterdnd2 import DND_FILES, TkinterDnD
from pathlib import Path
from typing import List, Optional, Dict, Any
from PIL import Image, ImageTk

from ..models.image_file import ImageFile
from ..models.export_config import ExportConfig, NamingRule, OutputFormat, WatermarkPosition, ResizeMode, WatermarkType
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
        self.root.geometry("1200x800")

        self.image_files: List[ImageFile] = []
        self.thumbnails = {}
        self.image_widgets = []  # Store references to image item widgets

        # Preview related
        self.current_preview_index: Optional[int] = None
        self.preview_image: Optional[Image.Image] = None
        self.preview_photo: Optional[ImageTk.PhotoImage] = None
        self.preview_scale: float = 1.0
        self.dragging_watermark: bool = False
        self.drag_start_x: int = 0
        self.drag_start_y: int = 0
        self.custom_position_x: Optional[float] = None
        self.custom_position_y: Optional[float] = None
        self.original_width: int = 0
        self.original_height: int = 0
        self.preview_update_pending: bool = False
        self.preview_update_id: Optional[str] = None
        self.display_to_original_scale: float = 1.0  # Scale factor from display to original

        # Initialize template manager
        self.template_manager = TemplateManager()

        self._setup_ui()
        self._setup_menu()

        # Initialize default center position for all watermark types
        self._set_position("center")
        self._set_image_position("center")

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
            # Watermark type
            "watermark_type": self.watermark_type_var.get(),
            # Text watermark settings
            "watermark_text": self.watermark_text_var.get(),
            "font_family": self.font_family_var.get(),
            "font_size": self.font_size_var.get(),
            "font_bold": self.font_bold_var.get(),
            "font_italic": self.font_italic_var.get(),
            "font_color": self.font_color_var.get(),
            "font_opacity": self.font_opacity_var.get(),
            "text_shadow": self.text_shadow_var.get(),
            "text_stroke": self.text_stroke_var.get(),
            "stroke_width": self.stroke_width_var.get(),
            "position": self.position_var.get(),
            # Image watermark settings
            "watermark_image_path": self.watermark_image_path_var.get(),
            "watermark_image_scale": self.watermark_image_scale_var.get(),
            "watermark_image_opacity": self.watermark_image_opacity_var.get(),
            "image_position": self.image_position_var.get(),
            # Output settings
            "output_format": self.output_format_var.get(),
            "jpeg_quality": self.jpeg_quality_var.get(),
            "resize_mode": resize_mode_map[self.resize_mode_var.get()],
            "resize_value": self.resize_value_var.get() if self.resize_mode_var.get() != "不缩放" else None,
            "naming_rule": self.naming_rule_var.get(),
            "custom_text": self.custom_text_var.get(),
            "output_dir": self.output_dir_var.get(),
            "allow_overwrite": self.allow_overwrite_var.get(),
            # Rotation
            "rotation_angle": self.rotation_angle_var.get()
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
        if "watermark_type" in config_dict:
            self.watermark_type_var.set(config_dict["watermark_type"])
        if "watermark_text" in config_dict:
            self.watermark_text_var.set(config_dict["watermark_text"])
        if "font_family" in config_dict:
            self.font_family_var.set(config_dict["font_family"])
        if "font_size" in config_dict:
            self.font_size_var.set(config_dict["font_size"])
        if "font_bold" in config_dict:
            self.font_bold_var.set(config_dict["font_bold"])
        if "font_italic" in config_dict:
            self.font_italic_var.set(config_dict["font_italic"])
        if "font_color" in config_dict:
            self.font_color_var.set(config_dict["font_color"])
        if "font_opacity" in config_dict:
            self.font_opacity_var.set(config_dict["font_opacity"])
        if "text_shadow" in config_dict:
            self.text_shadow_var.set(config_dict["text_shadow"])
        if "text_stroke" in config_dict:
            self.text_stroke_var.set(config_dict["text_stroke"])
        if "stroke_width" in config_dict:
            self.stroke_width_var.set(config_dict["stroke_width"])
        if "position" in config_dict:
            self.position_var.set(config_dict["position"])
        if "watermark_image_path" in config_dict:
            self.watermark_image_path_var.set(config_dict["watermark_image_path"])
        if "watermark_image_scale" in config_dict:
            self.watermark_image_scale_var.set(config_dict["watermark_image_scale"])
        if "watermark_image_opacity" in config_dict:
            self.watermark_image_opacity_var.set(config_dict["watermark_image_opacity"])
        if "image_position" in config_dict:
            self.image_position_var.set(config_dict["image_position"])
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
        if "rotation_angle" in config_dict:
            self.rotation_angle_var.set(config_dict["rotation_angle"])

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
            nonlocal templates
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
        """Setup left panel with image list and preview."""
        list_frame = ttk.LabelFrame(parent, text="图片列表与预览", padding="10")
        list_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))

        # Preview area
        preview_frame = ttk.LabelFrame(list_frame, text="实时预览", padding="5")
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Preview canvas
        self.preview_canvas = tk.Canvas(preview_frame, bg='gray', width=500, height=350)
        self.preview_canvas.pack(fill=tk.BOTH, expand=True)

        # Bind mouse events for dragging watermark
        self.preview_canvas.bind('<Button-1>', self._on_preview_click)
        self.preview_canvas.bind('<B1-Motion>', self._on_preview_drag)
        self.preview_canvas.bind('<ButtonRelease-1>', self._on_preview_release)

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

        self.image_canvas = tk.Canvas(list_container, yscrollcommand=scrollbar.set, height=200)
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

        # Create a canvas with scrollbar for settings
        canvas = tk.Canvas(settings_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(settings_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Use scrollable_frame as the parent for all settings
        row = 0

        # Watermark Type Selection
        ttk.Label(scrollable_frame, text="水印类型:", font=('', 10, 'bold')).grid(
            row=row, column=0, sticky=tk.W, pady=5)
        self.watermark_type_var = tk.StringVar(value="exif_date")
        type_frame = ttk.Frame(scrollable_frame)
        type_frame.grid(row=row, column=1, sticky=tk.W, pady=5, columnspan=2)
        ttk.Radiobutton(type_frame, text="EXIF日期", variable=self.watermark_type_var,
                       value="exif_date", command=self._on_watermark_type_change).pack(anchor=tk.W)
        ttk.Radiobutton(type_frame, text="文本水印", variable=self.watermark_type_var,
                       value="text", command=self._on_watermark_type_change).pack(anchor=tk.W)
        ttk.Radiobutton(type_frame, text="图片水印", variable=self.watermark_type_var,
                       value="image", command=self._on_watermark_type_change).pack(anchor=tk.W)
        row += 1

        ttk.Separator(scrollable_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # === TEXT WATERMARK SETTINGS ===
        self.text_settings_frame = ttk.LabelFrame(scrollable_frame, text="文本水印设置", padding="5")
        self.text_settings_frame.grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        row += 1

        text_row = 0

        # Custom text input (only for text watermark)
        ttk.Label(self.text_settings_frame, text="水印文本:").grid(
            row=text_row, column=0, sticky=tk.W, pady=5)
        self.watermark_text_var = tk.StringVar(value="Watermark")
        self.watermark_text_var.trace_add('write', lambda *args: self._update_preview())
        self.watermark_text_entry = ttk.Entry(
            self.text_settings_frame, textvariable=self.watermark_text_var, width=15)
        self.watermark_text_entry.grid(row=text_row, column=1, sticky=tk.W, pady=5)
        text_row += 1

        # Font family
        ttk.Label(self.text_settings_frame, text="字体:").grid(row=text_row, column=0, sticky=tk.W, pady=5)
        self.font_family_var = tk.StringVar(value="Arial")
        self.font_family_var.trace_add('write', lambda *args: self._update_preview())
        font_combo = ttk.Combobox(self.text_settings_frame, textvariable=self.font_family_var, width=13)
        font_combo['values'] = ('Arial', 'Times New Roman', 'Courier New', 'Comic Sans MS',
                                'Verdana', 'Georgia', 'Calibri')
        font_combo.grid(row=text_row, column=1, sticky=tk.W, pady=5)
        text_row += 1

        # Font size
        ttk.Label(self.text_settings_frame, text="字体大小:").grid(row=text_row, column=0, sticky=tk.W, pady=5)
        self.font_size_var = tk.IntVar(value=300)
        self.font_size_var.trace_add('write', lambda *args: self._update_preview())
        ttk.Spinbox(self.text_settings_frame, from_=10, to=200, textvariable=self.font_size_var, width=15).grid(
            row=text_row, column=1, sticky=tk.W, pady=5)
        text_row += 1

        # Font style (Bold & Italic)
        ttk.Label(self.text_settings_frame, text="字体样式:").grid(row=text_row, column=0, sticky=tk.W, pady=5)
        style_frame = ttk.Frame(self.text_settings_frame)
        style_frame.grid(row=text_row, column=1, sticky=tk.W, pady=5)
        self.font_bold_var = tk.BooleanVar(value=False)
        self.font_bold_var.trace_add('write', lambda *args: self._update_preview())
        self.font_italic_var = tk.BooleanVar(value=False)
        self.font_italic_var.trace_add('write', lambda *args: self._update_preview())
        ttk.Checkbutton(style_frame, text="粗体", variable=self.font_bold_var).pack(side=tk.LEFT)
        ttk.Checkbutton(style_frame, text="斜体", variable=self.font_italic_var).pack(side=tk.LEFT)
        text_row += 1

        # Font color with color picker button
        ttk.Label(self.text_settings_frame, text="字体颜色:").grid(row=text_row, column=0, sticky=tk.W, pady=5)
        color_frame = ttk.Frame(self.text_settings_frame)
        color_frame.grid(row=text_row, column=1, sticky=tk.W, pady=5)

        self.font_color_var = tk.StringVar(value="white")
        self.font_color_var.trace_add('write', lambda *args: self._update_preview())
        self.color_combo = ttk.Combobox(color_frame, textvariable=self.font_color_var, width=10)
        self.color_combo['values'] = ('white', 'black', 'red', 'blue', 'green', 'yellow', 'cyan', 'magenta')
        self.color_combo.pack(side=tk.LEFT, padx=(0, 5))

        # Color preview box
        self.color_preview = tk.Canvas(color_frame, width=20, height=20, bg='white', relief=tk.SUNKEN)
        self.color_preview.pack(side=tk.LEFT, padx=(0, 5))
        self.font_color_var.trace_add('write', self._update_color_preview)

        ttk.Button(color_frame, text="调色板", command=self._choose_color, width=8).pack(side=tk.LEFT)
        text_row += 1

        # Font opacity
        ttk.Label(self.text_settings_frame, text="透明度:").grid(row=text_row, column=0, sticky=tk.W, pady=5)
        opacity_frame = ttk.Frame(self.text_settings_frame)
        opacity_frame.grid(row=text_row, column=1, sticky=(tk.W, tk.E), pady=5)

        self.font_opacity_var = tk.IntVar(value=100)
        self.font_opacity_slider = ttk.Scale(
            opacity_frame, from_=0, to=100, orient=tk.HORIZONTAL,
            variable=self.font_opacity_var, command=self._on_opacity_change
        )
        self.font_opacity_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.font_opacity_value_label = ttk.Label(opacity_frame, text="100%", width=5)
        self.font_opacity_value_label.pack(side=tk.LEFT, padx=(5, 0))
        text_row += 1

        # Text shadow
        self.text_shadow_var = tk.BooleanVar(value=False)
        self.text_shadow_var.trace_add('write', lambda *args: self._update_preview())
        ttk.Checkbutton(self.text_settings_frame, text="添加阴影效果",
                       variable=self.text_shadow_var).grid(
            row=text_row, column=0, columnspan=2, sticky=tk.W, pady=5)
        text_row += 1

        # Text stroke
        self.text_stroke_var = tk.BooleanVar(value=False)
        self.text_stroke_var.trace_add('write', lambda *args: self._update_preview())
        stroke_frame = ttk.Frame(self.text_settings_frame)
        stroke_frame.grid(row=text_row, column=0, columnspan=2, sticky=tk.W, pady=5)
        ttk.Checkbutton(stroke_frame, text="添加描边效果  宽度:",
                       variable=self.text_stroke_var).pack(side=tk.LEFT)
        self.stroke_width_var = tk.IntVar(value=2)
        self.stroke_width_var.trace_add('write', lambda *args: self._update_preview())
        ttk.Spinbox(stroke_frame, from_=1, to=10, textvariable=self.stroke_width_var, width=5).pack(side=tk.LEFT)
        text_row += 1

        # Position (common for both text and image)
        ttk.Label(self.text_settings_frame, text="水印位置:").grid(row=text_row, column=0, sticky=tk.W, pady=5)

        # Nine-grid position buttons
        position_grid_frame = ttk.Frame(self.text_settings_frame)
        position_grid_frame.grid(row=text_row, column=1, sticky=tk.W, pady=5)

        self.position_var = tk.StringVar(value="center")

        # Create 3x3 grid buttons
        position_buttons_map = [
            ["top-left", "top-center", "top-right"],
            ["middle-left", "center", "middle-right"],
            ["bottom-left", "bottom-center", "bottom-right"]
        ]

        button_labels = [
            ["↖", "↑", "↗"],
            ["←", "●", "→"],
            ["↙", "↓", "↘"]
        ]

        for i, row_positions in enumerate(position_buttons_map):
            for j, pos in enumerate(row_positions):
                btn = ttk.Button(
                    position_grid_frame,
                    text=button_labels[i][j],
                    width=3,
                    command=lambda p=pos: self._set_position(p)
                )
                btn.grid(row=i, column=j, padx=1, pady=1)

        text_row += 1

        # Rotation angle
        ttk.Label(self.text_settings_frame, text="旋转角度:").grid(row=text_row, column=0, sticky=tk.W, pady=5)
        rotation_frame = ttk.Frame(self.text_settings_frame)
        rotation_frame.grid(row=text_row, column=1, sticky=(tk.W, tk.E), pady=5)

        self.rotation_angle_var = tk.DoubleVar(value=0.0)
        self.rotation_slider = ttk.Scale(
            rotation_frame, from_=0, to=360, orient=tk.HORIZONTAL,
            variable=self.rotation_angle_var, command=self._on_rotation_change
        )
        self.rotation_slider.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.rotation_value_label = ttk.Label(rotation_frame, text="0°", width=5)
        self.rotation_value_label.pack(side=tk.LEFT, padx=(5, 0))
        text_row += 1

        # === IMAGE WATERMARK SETTINGS ===
        self.image_settings_frame = ttk.LabelFrame(scrollable_frame, text="图片水印设置", padding="5")
        self.image_settings_frame.grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        self.image_settings_frame.grid_remove()  # Hidden by default
        row += 1

        image_row = 0

        # Watermark image selection
        ttk.Label(self.image_settings_frame, text="水印图片:").grid(
            row=image_row, column=0, sticky=tk.W, pady=5)
        image_select_frame = ttk.Frame(self.image_settings_frame)
        image_select_frame.grid(row=image_row, column=1, sticky=(tk.W, tk.E), pady=5)

        self.watermark_image_path_var = tk.StringVar(value="")
        self.watermark_image_entry = ttk.Entry(
            image_select_frame, textvariable=self.watermark_image_path_var, width=12, state='readonly')
        self.watermark_image_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(image_select_frame, text="选择", command=self._select_watermark_image, width=6).pack(
            side=tk.LEFT, padx=(5, 0))
        image_row += 1

        # Watermark image scale
        ttk.Label(self.image_settings_frame, text="缩放比例:").grid(
            row=image_row, column=0, sticky=tk.W, pady=5)
        scale_frame = ttk.Frame(self.image_settings_frame)
        scale_frame.grid(row=image_row, column=1, sticky=(tk.W, tk.E), pady=5)

        self.watermark_image_scale_var = tk.DoubleVar(value=1.0)
        ttk.Scale(
            scale_frame, from_=0.1, to=3.0, orient=tk.HORIZONTAL,
            variable=self.watermark_image_scale_var, command=self._on_image_scale_change
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.watermark_image_scale_label = ttk.Label(scale_frame, text="100%", width=5)
        self.watermark_image_scale_label.pack(side=tk.LEFT, padx=(5, 0))
        image_row += 1

        # Watermark image opacity
        ttk.Label(self.image_settings_frame, text="透明度:").grid(
            row=image_row, column=0, sticky=tk.W, pady=5)
        image_opacity_frame = ttk.Frame(self.image_settings_frame)
        image_opacity_frame.grid(row=image_row, column=1, sticky=(tk.W, tk.E), pady=5)

        self.watermark_image_opacity_var = tk.IntVar(value=100)
        ttk.Scale(
            image_opacity_frame, from_=0, to=100, orient=tk.HORIZONTAL,
            variable=self.watermark_image_opacity_var, command=self._on_image_opacity_change
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.watermark_image_opacity_label = ttk.Label(image_opacity_frame, text="100%", width=5)
        self.watermark_image_opacity_label.pack(side=tk.LEFT, padx=(5, 0))
        image_row += 1

        # Position (same as text)
        ttk.Label(self.image_settings_frame, text="水印位置:").grid(
            row=image_row, column=0, sticky=tk.W, pady=5)

        # Nine-grid position buttons
        image_position_grid_frame = ttk.Frame(self.image_settings_frame)
        image_position_grid_frame.grid(row=image_row, column=1, sticky=tk.W, pady=5)

        self.image_position_var = tk.StringVar(value="center")

        # Create 3x3 grid buttons for image watermark
        for i, row_positions in enumerate(position_buttons_map):
            for j, pos in enumerate(row_positions):
                btn = ttk.Button(
                    image_position_grid_frame,
                    text=button_labels[i][j],
                    width=3,
                    command=lambda p=pos: self._set_image_position(p)
                )
                btn.grid(row=i, column=j, padx=1, pady=1)

        image_row += 1

        # Rotation angle for image watermark
        ttk.Label(self.image_settings_frame, text="旋转角度:").grid(
            row=image_row, column=0, sticky=tk.W, pady=5)
        image_rotation_frame = ttk.Frame(self.image_settings_frame)
        image_rotation_frame.grid(row=image_row, column=1, sticky=(tk.W, tk.E), pady=5)

        # Note: rotation_angle_var is shared between text and image watermarks
        ttk.Scale(
            image_rotation_frame, from_=0, to=360, orient=tk.HORIZONTAL,
            variable=self.rotation_angle_var, command=self._on_rotation_change
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        image_rotation_value_label = ttk.Label(image_rotation_frame, text="0°", width=5)
        image_rotation_value_label.pack(side=tk.LEFT, padx=(5, 0))
        self.image_rotation_value_label = image_rotation_value_label
        image_row += 1

        # === OUTPUT SETTINGS ===
        ttk.Separator(scrollable_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Output format
        ttk.Label(scrollable_frame, text="输出格式:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.output_format_var = tk.StringVar(value="JPEG")
        format_frame = ttk.Frame(scrollable_frame)
        format_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        ttk.Radiobutton(format_frame, text="JPEG", variable=self.output_format_var,
                       value="JPEG").pack(side=tk.LEFT)
        ttk.Radiobutton(format_frame, text="PNG", variable=self.output_format_var,
                       value="PNG").pack(side=tk.LEFT)
        row += 1

        # JPEG quality slider (only visible when JPEG is selected)
        self.jpeg_quality_label = ttk.Label(scrollable_frame, text="JPEG质量:")
        self.jpeg_quality_label.grid(row=row, column=0, sticky=tk.W, pady=5)

        quality_frame = ttk.Frame(scrollable_frame)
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

        ttk.Separator(scrollable_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Image resize options
        ttk.Label(scrollable_frame, text="图片缩放:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.resize_mode_var = tk.StringVar(value="不缩放")
        resize_combo = ttk.Combobox(scrollable_frame, textvariable=self.resize_mode_var, width=13, state='readonly')
        resize_combo['values'] = ('不缩放', '按宽度', '按高度', '按百分比')
        resize_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        # Resize value input (only visible when resize mode is not "none")
        self.resize_value_label = ttk.Label(scrollable_frame, text="缩放值:")
        self.resize_value_label.grid(row=row, column=0, sticky=tk.W, pady=5)
        self.resize_value_label.grid_remove()  # Hide by default

        self.resize_value_var = tk.IntVar(value=1920)
        self.resize_value_entry = ttk.Entry(scrollable_frame, textvariable=self.resize_value_var, width=15)
        self.resize_value_entry.grid(row=row, column=1, sticky=tk.W, pady=5)
        self.resize_value_entry.grid_remove()  # Hide by default
        row += 1

        # Bind resize mode change to show/hide value input
        self.resize_mode_var.trace_add('write', self._on_resize_mode_change)

        ttk.Separator(scrollable_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Naming rule
        ttk.Label(scrollable_frame, text="文件命名:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.naming_rule_var = tk.StringVar(value="add_suffix")
        naming_frame = ttk.Frame(scrollable_frame)
        naming_frame.grid(row=row, column=1, sticky=tk.W, pady=5, columnspan=2)
        ttk.Radiobutton(naming_frame, text="保留原名", variable=self.naming_rule_var,
                       value="keep_original").pack(anchor=tk.W)
        ttk.Radiobutton(naming_frame, text="添加前缀", variable=self.naming_rule_var,
                       value="add_prefix").pack(anchor=tk.W)
        ttk.Radiobutton(naming_frame, text="添加后缀", variable=self.naming_rule_var,
                       value="add_suffix").pack(anchor=tk.W)
        row += 1

        # Custom text
        ttk.Label(scrollable_frame, text="自定义文本:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.custom_text_var = tk.StringVar(value="_watermarked")
        ttk.Entry(scrollable_frame, textvariable=self.custom_text_var, width=15).grid(
            row=row, column=1, sticky=tk.W, pady=5)
        row += 1

        # Allow overwrite checkbox (only visible when keep_original is selected)
        self.allow_overwrite_var = tk.BooleanVar(value=False)
        self.allow_overwrite_checkbox = ttk.Checkbutton(
            scrollable_frame,
            text="允许覆盖原文件",
            variable=self.allow_overwrite_var
        )
        self.allow_overwrite_checkbox.grid(row=row, column=0, columnspan=2, sticky=tk.W, pady=5)
        self.allow_overwrite_checkbox.grid_remove()  # Hide by default
        row += 1

        # Bind naming rule change to show/hide checkbox
        self.naming_rule_var.trace_add('write', self._on_naming_rule_change)

        ttk.Separator(scrollable_frame, orient=tk.HORIZONTAL).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        row += 1

        # Output directory
        ttk.Label(scrollable_frame, text="输出目录:").grid(row=row, column=0, sticky=tk.W, pady=5)
        self.output_dir_var = tk.StringVar(value="")
        ttk.Entry(scrollable_frame, textvariable=self.output_dir_var, width=15).grid(
            row=row, column=1, sticky=(tk.W, tk.E), pady=5)
        row += 1

        ttk.Button(scrollable_frame, text="选择输出目录", command=self._select_output_dir).grid(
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

        # Store index for this item
        item_index = len(self.image_widgets)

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

        # Make item clickable to show preview
        item_frame.bind('<Button-1>', lambda e, idx=item_index: self._show_preview(idx))
        if thumbnail:
            thumb_label.bind('<Button-1>', lambda e, idx=item_index: self._show_preview(idx))
        name_label.bind('<Button-1>', lambda e, idx=item_index: self._show_preview(idx))
        date_label.bind('<Button-1>', lambda e, idx=item_index: self._show_preview(idx))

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

        # Auto-select first image for preview
        if self.image_files and self.current_preview_index is None:
            self._show_preview(0)

    def _clear_list(self):
        """Clear image list."""
        self.image_files.clear()
        self.thumbnails.clear()

        # Destroy all image widgets
        for widget in self.image_widgets:
            widget.destroy()
        self.image_widgets.clear()

        # Clear preview
        self.current_preview_index = None
        self.preview_image = None
        self.preview_photo = None
        self.preview_canvas.delete("all")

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

    def _on_watermark_type_change(self):
        """Show/hide watermark settings based on type."""
        wm_type = self.watermark_type_var.get()
        if wm_type == "image":
            self.text_settings_frame.grid_remove()
            self.image_settings_frame.grid()
        else:  # text or exif_date
            self.image_settings_frame.grid_remove()
            self.text_settings_frame.grid()

            # Disable text input for EXIF date mode
            if wm_type == "exif_date":
                self.watermark_text_entry.config(state='disabled')
            else:
                self.watermark_text_entry.config(state='normal')

        # Update preview
        self._update_preview()

    def _set_position(self, position: str):
        """Set text watermark position and update preview."""
        self.position_var.set(position)
        # Clear custom position when using preset
        if position != "custom":
            self.custom_position_x = None
            self.custom_position_y = None
        self._update_preview()

    def _set_image_position(self, position: str):
        """Set image watermark position and update preview."""
        self.image_position_var.set(position)
        # Clear custom position when using preset
        if position != "custom":
            self.custom_position_x = None
            self.custom_position_y = None
        self._update_preview()

    def _on_rotation_change(self, value):
        """Update rotation label and preview when slider changes."""
        angle = int(float(value))
        self.rotation_value_label.config(text=f"{angle}°")
        if hasattr(self, 'image_rotation_value_label'):
            self.image_rotation_value_label.config(text=f"{angle}°")
        self._update_preview()

    def _update_color_preview(self, *args):
        """Update color preview box."""
        color = self.font_color_var.get()
        color_map = {
            "white": "#FFFFFF",
            "black": "#000000",
            "red": "#FF0000",
            "blue": "#0000FF",
            "green": "#00FF00",
            "yellow": "#FFFF00",
            "cyan": "#00FFFF",
            "magenta": "#FF00FF"
        }

        # If it's a named color, convert to hex
        if color in color_map:
            hex_color = color_map[color]
        elif color.startswith("#"):
            hex_color = color
        else:
            hex_color = "#FFFFFF"

        self.color_preview.config(bg=hex_color)

    def _choose_color(self):
        """Open color chooser dialog."""
        from tkinter import colorchooser
        color = colorchooser.askcolor(title="选择颜色")
        if color[1]:  # color[1] is the hex code
            self.font_color_var.set(color[1])

    def _on_opacity_change(self, value):
        """Update opacity label when slider changes."""
        self.font_opacity_value_label.config(text=f"{int(float(value))}%")
        self._update_preview()

    def _on_image_scale_change(self, value):
        """Update image scale label when slider changes."""
        self.watermark_image_scale_label.config(text=f"{int(float(value) * 100)}%")
        self._update_preview()

    def _on_image_opacity_change(self, value):
        """Update image opacity label when slider changes."""
        self.watermark_image_opacity_label.config(text=f"{int(float(value))}%")
        self._update_preview()

    def _select_watermark_image(self):
        """Select watermark image file."""
        file_path = filedialog.askopenfilename(
            title="选择水印图片",
            filetypes=[
                ("图片文件", "*.png *.jpg *.jpeg *.bmp"),
                ("所有文件", "*.*")
            ]
        )
        if file_path:
            self.watermark_image_path_var.set(file_path)
            self._update_preview()

    def _check_font_compatibility(self, text: str, font_family: str, font_size: int,
                                   font_bold: bool, font_italic: bool) -> tuple[bool, list]:
        """
        Check if the selected font can display all characters in the text.

        Returns:
            tuple: (is_compatible, unsupported_chars)
        """
        try:
            from fontTools.ttLib import TTFont
        except ImportError:
            # If fontTools is not available, use fallback method
            return self._check_font_compatibility_fallback(text, font_family, font_size,
                                                           font_bold, font_italic)

        # Get font file path
        font_paths = self._get_font_file_paths(font_family, font_bold, font_italic)

        # Try to load font file
        font_file = None
        for font_path in font_paths:
            try:
                if Path(font_path).exists():
                    font_file = font_path
                    break
            except Exception:
                continue

        if font_file is None:
            # If can't find font file, assume compatible
            return True, []

        try:
            # Load font using fontTools
            ttfont = TTFont(font_file)

            # Get the cmap (character map) table
            cmap = ttfont.getBestCmap()
            if cmap is None:
                # No cmap available, assume compatible
                return True, []

            # Check each unique character in the text
            unsupported_chars = []
            unique_chars = set(text)

            for char in unique_chars:
                # Skip whitespace characters
                if char.isspace():
                    continue

                # Check if character's Unicode code point is in the cmap
                char_code = ord(char)
                if char_code not in cmap:
                    unsupported_chars.append(char)

            ttfont.close()

            is_compatible = len(unsupported_chars) == 0
            return is_compatible, unsupported_chars

        except Exception as e:
            # If any error occurs, use fallback method
            print(f"Error checking font with fontTools: {e}")
            return self._check_font_compatibility_fallback(text, font_family, font_size,
                                                           font_bold, font_italic)

    def _check_font_compatibility_fallback(self, text: str, font_family: str, font_size: int,
                                           font_bold: bool, font_italic: bool) -> tuple[bool, list]:
        """
        Fallback method to check font compatibility using PIL rendering comparison.

        This method compares the rendered glyphs of different characters.
        If they render identically, they're likely both using .notdef glyph.
        """
        from PIL import ImageFont, ImageDraw, Image
        import numpy as np

        # Get font file path
        font_paths = self._get_font_file_paths(font_family, font_bold, font_italic)

        # Try to load font
        font = None
        for font_path in font_paths:
            try:
                font = ImageFont.truetype(font_path, font_size)
                break
            except (IOError, OSError):
                continue

        if font is None:
            # If can't load font, assume compatible
            return True, []

        # Render a known unsupported character (or use a rare Unicode character)
        # to get the .notdef glyph appearance
        test_char = '\uffff'  # A character unlikely to be in any font
        reference_img = Image.new('L', (100, 100), 0)
        reference_draw = ImageDraw.Draw(reference_img)

        try:
            reference_draw.text((10, 10), test_char, font=font, fill=255)
            reference_array = np.array(reference_img)
        except Exception:
            # If we can't render the reference, assume compatible
            return True, []

        # Check each unique character in the text
        unsupported_chars = []
        unique_chars = set(text)

        for char in unique_chars:
            # Skip whitespace characters
            if char.isspace():
                continue

            try:
                # Render the character
                test_img = Image.new('L', (100, 100), 0)
                test_draw = ImageDraw.Draw(test_img)
                test_draw.text((10, 10), char, font=font, fill=255)
                test_array = np.array(test_img)

                # Compare with reference .notdef glyph
                # If they're very similar, the character is not supported
                if test_array.shape == reference_array.shape:
                    # Calculate similarity
                    diff = np.abs(test_array.astype(int) - reference_array.astype(int))
                    similarity = 1.0 - (np.sum(diff) / (test_array.size * 255))

                    # If similarity is very high (>0.95), likely the same .notdef glyph
                    if similarity > 0.95:
                        unsupported_chars.append(char)

            except Exception:
                # If any error occurs, assume the character might be unsupported
                unsupported_chars.append(char)

        is_compatible = len(unsupported_chars) == 0
        return is_compatible, unsupported_chars

    def _get_font_file_paths(self, font_family: str, font_bold: bool, font_italic: bool) -> list:
        """Get font file paths based on font family and style."""
        font_family_lower = font_family.lower()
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

        font_files = font_map.get(font_family_lower, ["arial.ttf"])

        # Select based on style
        if font_bold and font_italic:
            font_file = font_files[3] if len(font_files) > 3 else font_files[0]
        elif font_bold:
            font_file = font_files[1] if len(font_files) > 1 else font_files[0]
        elif font_italic:
            font_file = font_files[2] if len(font_files) > 2 else font_files[0]
        else:
            font_file = font_files[0]

        paths = [windows_fonts + font_file, font_file]
        # Linux fallback
        paths.append("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")

        return paths

    def _show_preview(self, index: int):
        """Show preview of the selected image."""
        if 0 <= index < len(self.image_files):
            self.current_preview_index = index
            # Use immediate update for image switching (no debounce)
            self._update_preview_now()

            # Highlight selected item
            for i, widget in enumerate(self.image_widgets):
                if i == index:
                    widget.config(relief=tk.SUNKEN, borderwidth=2)
                else:
                    widget.config(relief=tk.RAISED, borderwidth=1)

    def _update_preview(self):
        """Schedule a preview update with debouncing."""
        # Cancel any pending update
        if self.preview_update_id:
            self.root.after_cancel(self.preview_update_id)

        # Schedule new update after a short delay (100ms debounce)
        self.preview_update_id = self.root.after(100, self._update_preview_now)

    def _update_preview_now(self):
        """Update preview immediately with current watermark settings."""
        self.preview_update_id = None

        if self.current_preview_index is None or not self.image_files:
            return

        try:
            img_file = self.image_files[self.current_preview_index]

            # Load original image
            original_image = Image.open(img_file.path).convert("RGBA")

            # Store original dimensions
            self.original_width = original_image.width
            self.original_height = original_image.height

            # For preview display, resize to fit canvas (500x350)
            # But keep aspect ratio
            preview_width, preview_height = 500, 350
            img_ratio = original_image.width / original_image.height
            canvas_ratio = preview_width / preview_height

            if img_ratio > canvas_ratio:
                # Image is wider
                display_width = preview_width
                display_height = int(preview_width / img_ratio)
            else:
                # Image is taller
                display_height = preview_height
                display_width = int(preview_height * img_ratio)

            # Calculate the scale factor from original to display
            self.display_to_original_scale = original_image.width / display_width

            # For accurate preview: Generate watermark at ORIGINAL resolution
            # then scale down the entire image (preserves relative watermark size)
            watermarked_original = self._generate_preview_with_watermark(original_image)

            # Now scale down the watermarked image to display resolution
            watermarked = watermarked_original.resize((display_width, display_height), Image.Resampling.LANCZOS)

            # Convert to PhotoImage for display
            self.preview_photo = ImageTk.PhotoImage(watermarked)

            # Display on canvas (centered)
            self.preview_canvas.delete("all")
            x = (preview_width - display_width) // 2
            y = (preview_height - display_height) // 2
            self.preview_canvas.create_image(x, y, anchor=tk.NW, image=self.preview_photo)

        except Exception as e:
            print(f"Error updating preview: {e}")
            import traceback
            traceback.print_exc()

    def _generate_preview_with_watermark(self, image: Image.Image) -> Image.Image:
        """Generate watermarked preview image."""
        try:
            # Build temporary config for preview
            config = self._get_preview_config(image.size)
            if not config:
                return image

            processor = WatermarkProcessor(config)

            # Determine watermark text based on type
            if config.watermark_type == WatermarkType.EXIF_DATE:
                img_file = self.image_files[self.current_preview_index]
                watermark_text = img_file.exif_date if img_file.exif_date else "No Date"
            elif config.watermark_type == WatermarkType.TEXT:
                watermark_text = config.watermark_text
            else:  # IMAGE
                watermark_text = ""

            # IMPORTANT: Apply resize BEFORE adding watermark (matching add_watermark behavior)
            # This ensures watermark size matches the final output
            if config.resize_mode != ResizeMode.NONE:
                image = processor._resize_image(image)

            # Apply watermark based on type
            if config.watermark_type == WatermarkType.IMAGE:
                watermarked_image = processor._add_image_watermark(image)
            else:  # TEXT or EXIF_DATE
                watermarked_image = processor._add_text_watermark(image, watermark_text)

            return watermarked_image

        except Exception as e:
            print(f"Error generating watermarked preview: {e}")
            import traceback
            traceback.print_exc()
            return image

    def _get_preview_config(self, image_size: tuple) -> Optional[ExportConfig]:
        """Build export config for preview at display resolution."""
        try:
            # Map string values to enums
            watermark_type_map = {
                "text": WatermarkType.TEXT,
                "image": WatermarkType.IMAGE,
                "exif_date": WatermarkType.EXIF_DATE
            }
            watermark_type = watermark_type_map[self.watermark_type_var.get()]

            # Get position based on watermark type
            if watermark_type == WatermarkType.IMAGE:
                position = WatermarkPosition(self.image_position_var.get())
            else:
                position = WatermarkPosition(self.position_var.get())

            # Get watermark image path if applicable
            watermark_image_path = None
            if watermark_type == WatermarkType.IMAGE and self.watermark_image_path_var.get():
                watermark_image_path = Path(self.watermark_image_path_var.get())

            # Get custom position if set
            custom_x = getattr(self, 'custom_position_x', None)
            custom_y = getattr(self, 'custom_position_y', None)

            # Get resize settings from UI
            resize_mode_map = {
                "不缩放": ResizeMode.NONE,
                "按宽度": ResizeMode.BY_WIDTH,
                "按高度": ResizeMode.BY_HEIGHT,
                "按百分比": ResizeMode.BY_PERCENTAGE
            }
            resize_mode = resize_mode_map[self.resize_mode_var.get()]
            resize_value = self.resize_value_var.get() if resize_mode != ResizeMode.NONE else None

            # For preview: use the ORIGINAL font size and ALL user settings
            # Apply user's resize settings to match final output
            # This ensures preview shows exactly what will be exported
            return ExportConfig(
                output_dir=Path("."),
                naming_rule=NamingRule.ADD_SUFFIX,
                custom_text="_watermarked",
                output_format=OutputFormat.PNG,
                # Watermark type
                watermark_type=watermark_type,
                # Text watermark settings (use original values)
                watermark_text=self.watermark_text_var.get(),
                font_family=self.font_family_var.get(),
                font_size=self.font_size_var.get(),
                font_bold=self.font_bold_var.get(),
                font_italic=self.font_italic_var.get(),
                font_color=self.font_color_var.get(),
                font_opacity=self.font_opacity_var.get(),
                text_shadow=self.text_shadow_var.get(),
                text_stroke=self.text_stroke_var.get(),
                stroke_width=self.stroke_width_var.get(),
                position=position,
                # Image watermark settings (use original values)
                watermark_image_path=watermark_image_path,
                watermark_image_scale=self.watermark_image_scale_var.get(),
                watermark_image_opacity=self.watermark_image_opacity_var.get(),
                # Apply user's resize settings for accurate preview
                resize_mode=resize_mode,
                resize_value=resize_value,
                # Rotation
                rotation_angle=self.rotation_angle_var.get(),
                # Custom position
                custom_position_x=custom_x,
                custom_position_y=custom_y
            )

        except Exception as e:
            print(f"Error building preview config: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _on_preview_click(self, event):
        """Handle mouse click on preview canvas."""
        if self.current_preview_index is None:
            return

        self.dragging_watermark = True
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def _on_preview_drag(self, event):
        """Handle mouse drag on preview canvas."""
        if not self.dragging_watermark or self.current_preview_index is None:
            return

        # Don't update preview during drag, just store the position
        # Preview will be updated on release
        pass

    def _on_preview_release(self, event):
        """Handle mouse release on preview canvas."""
        if not self.dragging_watermark or self.current_preview_index is None:
            return

        self.dragging_watermark = False

        # Calculate position relative to the displayed image
        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()

        # Get the actual displayed image dimensions (considering aspect ratio)
        preview_width, preview_height = 500, 350
        if not hasattr(self, 'original_width'):
            return

        img_ratio = self.original_width / self.original_height
        canvas_ratio = preview_width / preview_height

        if img_ratio > canvas_ratio:
            display_width = preview_width
            display_height = int(preview_width / img_ratio)
        else:
            display_height = preview_height
            display_width = int(preview_height * img_ratio)

        # Calculate offset of displayed image within canvas
        offset_x = (preview_width - display_width) // 2
        offset_y = (preview_height - display_height) // 2

        # Convert click position to position within displayed image
        img_x = event.x - offset_x
        img_y = event.y - offset_y

        # Clamp to image bounds
        img_x = max(0, min(display_width, img_x))
        img_y = max(0, min(display_height, img_y))

        # Convert to percentage of original image size (0.0 to 1.0)
        # This represents where the TOP-LEFT corner of the watermark should be
        self.custom_position_x = img_x / display_width
        self.custom_position_y = img_y / display_height

        # Update position based on watermark type
        watermark_type = self.watermark_type_var.get()
        if watermark_type == "image":
            self.image_position_var.set("custom")
        else:
            self.position_var.set("custom")

        # Update preview immediately for drag (no debounce)
        self._update_preview_now()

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

        # Get watermark type
        watermark_type_map = {
            "text": WatermarkType.TEXT,
            "image": WatermarkType.IMAGE,
            "exif_date": WatermarkType.EXIF_DATE
        }
        watermark_type = watermark_type_map[self.watermark_type_var.get()]

        # Get position based on watermark type
        if watermark_type == WatermarkType.IMAGE:
            position = WatermarkPosition(self.image_position_var.get())
        else:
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

        # Get watermark image path if applicable
        watermark_image_path = None
        if watermark_type == WatermarkType.IMAGE and self.watermark_image_path_var.get():
            watermark_image_path = Path(self.watermark_image_path_var.get())

        # Get custom position if set
        custom_x = getattr(self, 'custom_position_x', None)
        custom_y = getattr(self, 'custom_position_y', None)

        return ExportConfig(
            output_dir=output_path,
            naming_rule=naming_rule,
            custom_text=self.custom_text_var.get(),
            output_format=output_format,
            # Watermark type
            watermark_type=watermark_type,
            # Text watermark settings
            watermark_text=self.watermark_text_var.get(),
            font_family=self.font_family_var.get(),
            font_size=self.font_size_var.get(),
            font_bold=self.font_bold_var.get(),
            font_italic=self.font_italic_var.get(),
            font_color=self.font_color_var.get(),
            font_opacity=self.font_opacity_var.get(),
            text_shadow=self.text_shadow_var.get(),
            text_stroke=self.text_stroke_var.get(),
            stroke_width=self.stroke_width_var.get(),
            position=position,
            # Image watermark settings
            watermark_image_path=watermark_image_path,
            watermark_image_scale=self.watermark_image_scale_var.get(),
            watermark_image_opacity=self.watermark_image_opacity_var.get(),
            # JPEG quality control
            jpeg_quality=self.jpeg_quality_var.get(),
            # Image resize options
            resize_mode=resize_mode,
            resize_value=resize_value,
            # Rotation
            rotation_angle=self.rotation_angle_var.get(),
            # Custom position
            custom_position_x=custom_x,
            custom_position_y=custom_y
        )

    def _process_images(self):
        """Process all images with watermarks."""
        if not self.image_files:
            messagebox.showwarning("警告", "请先添加图片")
            return

        config = self._get_export_config()
        if not config:
            return

        # Check font compatibility for text watermarks
        if config.watermark_type in [WatermarkType.TEXT, WatermarkType.EXIF_DATE]:
            # Determine the text to check
            if config.watermark_type == WatermarkType.TEXT:
                check_text = config.watermark_text
            else:  # EXIF_DATE
                # Collect all EXIF dates from images to check
                check_text = " ".join([img.exif_date for img in self.image_files if img.exif_date])

            if check_text:  # Only check if there's text to display
                is_compatible, unsupported_chars = self._check_font_compatibility(
                    check_text,
                    config.font_family,
                    config.font_size,
                    config.font_bold,
                    config.font_italic
                )

                if not is_compatible:
                    # Show error message with unsupported characters
                    char_list = "、".join([f"'{char}'" for char in unsupported_chars[:10]])
                    if len(unsupported_chars) > 10:
                        char_list += f" 等{len(unsupported_chars)}个字符"

                    error_msg = (
                        f"所选字体 '{config.font_family}' 不支持以下字符:\n\n"
                        f"{char_list}\n\n"
                        f"这些字符可能无法正常显示。\n\n"
                        f"建议:\n"
                        f"1. 选择支持这些字符的字体（如Arial Unicode MS、微软雅黑等）\n"
                        f"2. 修改水印文本内容"
                    )
                    messagebox.showerror("字体兼容性错误", error_msg)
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
            # Determine watermark text based on type
            if config.watermark_type == WatermarkType.EXIF_DATE:
                watermark_text = img_file.exif_date
                if not watermark_text:
                    skip_count += 1
                    self.progress_var.set((i + 1) / total * 100)
                    self.root.update_idletasks()
                    continue
            elif config.watermark_type == WatermarkType.TEXT:
                watermark_text = config.watermark_text
            else:  # IMAGE
                watermark_text = ""  # Not used for image watermarks

            # Check for overwrite
            output_filename = config.get_output_filename(img_file.path)
            if not FileManager.validate_output_directory(config.output_dir, output_filename, img_file.path):
                overwrite_warnings.append(img_file.path.name)

            # Process image
            watermarked = processor.add_watermark(img_file.path, watermark_text)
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
