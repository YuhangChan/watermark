# 图片EXIF日期水印添加工具

这是一个 Python 命令行工具，用于读取图片文件中的 EXIF（可交换图像文件格式）信息，提取其拍摄日期，并将该日期作为水印添加到图片上。处理后的图片将保存在一个新的子目录中。

## 主要功能

- **自动提取日期**: 从 JPEG/TIFF 等格式的图片中自动读取 EXIF `DateTimeOriginal` 标签。
- **批量处理**: 支持处理整个目录下的所有支持的图片文件。
- **高度可定制**:
    - **字体大小**: 自由设置水印文字的大小。
    - **字体颜色**: 支持颜色名称（如 'white'）和十六进制代码（如 '#FFFFFF'）。
    - **水印位置**: 可在左上、右上、左下、右下以及居中位置之间选择。
- **无损操作**: 不会修改原始图片，而是将带有水印的图片保存到新的子目录（`原目录名_watermark`）中。

## 安装指南

### 1. 先决条件

- Python 3.6 或更高版本
- `pip` (Python 包安装器)

### 2. 安装步骤

**a. 克隆或下载项目**

将项目文件（`add_watermark.py`, `requirements.txt`, `README.md`）下载到你的本地计算机。

**b. 创建并激活虚拟环境 (推荐)**

为了避免与系统中的其他 Python 包产生冲突，建议在项目目录中创建一个虚拟环境。

```bash
# 在项目目录下创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate
```

**c. 安装依赖项**

使用 `pip` 安装 `requirements.txt` 文件中列出的所有依赖库。

```bash
pip install -r requirements.txt
```
这将会安装 `Pillow` 库，它是处理图片所必需的。

## 使用方法

本程序通过命令行运行。基本命令格式如下：

```bash
python add_watermark.py <图片目录路径> [可选参数]
```

### 参数说明

- `path` (必需): 包含要处理的图片的目录路径。
- `--size` 或 `-s` (可选): 设置水印的字体大小。默认值为 `36`。
- `--color` 或 `-c` (可选): 设置水印的颜色。可以是颜色名称（如 `red`, `blue`）或十六进制值（如 `'#FF0000'`）。默认值为 `'white'`。
- `--position` 或 `-p` (可选): 设置水印在图片上的位置。默认值为 `'bottom-right'`。
  - 可选值:
    - `top-left` (左上角)
    - `top-right` (右上角)
    - `bottom-left` (左下角)
    - `bottom-right` (右下角)
    - `center` (居中)

### 示例

**1. 基本用法**

假设你的照片存放在 `/Users/username/Pictures/Vacation` 目录下，你想使用默认设置（白色、36号字体、右下角）添加水印：

```bash
python add_watermark.py /Users/username/Pictures/Vacation
```
程序将会在 `/Users/username/Pictures/` 目录下创建一个名为 `Vacation_watermark` 的新目录，并将处理后的图片保存在这里。

**2. 自定义参数**

为 `/path/to/my/photos` 目录下的图片添加一个位于左上角、字体大小为 50、颜色为黄色的水印 (`#FFFF00`)：

```bash
python add_watermark.py /path/to/my/photos -s 50 -c "#FFFF00" -p top-left
```

**3. 查看帮助信息**

如果你忘记了某个参数，可以随时查看帮助信息：

```bash
python add_watermark.py -h
```