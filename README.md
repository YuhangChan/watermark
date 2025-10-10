# 图片水印工具

一个功能强大的 Windows 桌面应用程序，用于为图片批量添加 EXIF 日期水印。支持拖拽操作、多种图片格式和灵活的导出选项。

## 主要特性

### 🖼️ 文件处理
- **多种导入方式**
  - 支持图片拖拽导入
  - 通过文件选择器单独选择图片
  - 批量导入整个文件夹
  - 以缩略图+文件名形式显示已导入图片列表

### 📁 格式支持
- **输入格式**: JPEG, PNG (支持透明通道), BMP, TIFF
- **输出格式**: JPEG 或 PNG 可选

### ⚙️ 水印自定义
- **字体大小**: 10-200 可调节
- **字体颜色**: 预设常用颜色（白色、黑色、红色等）
- **位置选择**: 左上、右上、左下、右下、居中

### 💾 导出选项
- **自定义输出目录**: 自由选择保存位置
- **灵活的文件命名规则**:
  - 保留原文件名
  - 添加自定义前缀（如 `wm_原文件名.jpg`）
  - 添加自定义后缀（如 `原文件名_watermarked.jpg`）
- **防止覆盖**:
  - 选择保留原名时可勾选"允许覆盖原文件"
  - 未勾选时,若输出目录与原目录相同会自动阻止操作并提示
  - 自动检测并警告可能覆盖原文件的情况

### 📊 批量处理
- 实时进度条显示处理进度
- 批量处理结果统计
- 自动跳过无 EXIF 日期的图片

## 项目架构

本项目采用模块化设计，易于维护和扩展：

```
watermark/
├── src/
│   ├── core/              # 核心图像处理逻辑
│   │   ├── exif_handler.py       # EXIF 日期提取
│   │   └── watermark_processor.py # 水印处理引擎
│   ├── models/            # 数据模型层
│   │   ├── image_file.py         # 图片文件模型
│   │   └── export_config.py      # 导出配置模型
│   ├── ui/                # 用户界面层
│   │   └── main_window.py        # 主窗口实现
│   └── utils/             # 工具类
│       └── file_manager.py       # 文件管理工具
├── main.py                # 应用程序入口
├── add_watermark.py       # 命令行版本（保留）
└── requirements.txt       # 依赖项
```

## 安装指南

### 1. 环境要求

- Python 3.8 或更高版本
- Windows 操作系统

### 2. 安装步骤

**a. 克隆或下载项目**

```bash
git clone <repository-url>
cd watermark
```

**b. 创建虚拟环境（推荐）**

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
```

**c. 安装依赖**

```bash
pip install -r requirements.txt
```

这将安装以下依赖：
- `Pillow`: 图像处理库
- `tkinterdnd2`: 拖拽功能支持
- `pyinstaller`: 用于打包可执行文件

## 使用方法

### 图形界面版本

1. **启动应用程序**

```bash
python main.py
```

2. **导入图片**
   - 点击"添加文件"按钮选择单个或多个图片
   - 点击"添加文件夹"按钮导入整个文件夹
   - 或直接拖拽图片/文件夹到拖拽区域

3. **配置水印设置**
   - 调整字体大小、颜色和位置
   - 选择输出格式（JPEG 或 PNG）
   - 设置文件命名规则

4. **选择输出目录**
   - 点击"选择输出目录"按钮
   - 选择保存位置

5. **开始处理**
   - 点击"开始处理"按钮
   - 等待进度条完成
   - 查看处理结果统计

### 命令行版本（保留）

如需使用命令行版本，可以运行：

```bash
python add_watermark.py <图片目录路径> [可选参数]
```

参数说明：
- `-s, --size`: 字体大小（默认：36）
- `-c, --color`: 字体颜色（默认：white）
- `-p, --position`: 水印位置（默认：bottom-right）

## 打包为可执行文件

使用 PyInstaller 打包为独立的 Windows 可执行文件：

```bash
pyinstaller --onefile --windowed --name="图片水印工具" main.py
```

生成的 `.exe` 文件将位于 `dist/` 目录中。

## 注意事项

1. **EXIF 数据**: 只有包含 EXIF `DateTimeOriginal` 标签的图片才会被处理
2. **文件覆盖**: 如果输出目录与原目录相同且使用原文件名，程序会发出警告
3. **透明通道**: PNG 格式完整支持透明通道
4. **字体**: 程序会尝试使用系统字体（Arial），如果不可用则使用默认字体

## 技术栈

- **GUI 框架**: Tkinter + TkinterDnD2
- **图像处理**: Pillow (PIL Fork)
- **编程语言**: Python 3.8+
- **设计模式**: MVC 架构，模块化设计

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！