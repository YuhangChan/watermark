# add_watermark.py (Corrected)

import os
import argparse
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont, ExifTags


def get_exif_date(image_path):
    """
    从图片的 EXIF 信息中提取拍摄日期。

    Args:
        image_path (str): 图片文件的路径。

    Returns:
        str: 'YYYY-MM-DD' 格式的日期字符串，如果找不到则返回 None。
    """
    try:
        img = Image.open(image_path)
        exif_data = img._getexif()
        if not exif_data:
            print(f"警告: 在 {os.path.basename(image_path)} 中未找到 EXIF 数据。")
            return None

        for tag_id, value in exif_data.items():
            tag = ExifTags.TAGS.get(tag_id, tag_id)
            if tag == 'DateTimeOriginal':
                date_obj = datetime.strptime(value, '%Y:%m:%d %H:%M:%S')
                return date_obj.strftime('%Y-%m-%d')

        print(f"警告: 在 {os.path.basename(image_path)} 中未找到 'DateTimeOriginal' 标签。")
        return None

    except Exception as e:
        print(f"处理文件 {os.path.basename(image_path)} 时发生错误: {e}")
        return None


def add_watermark(image_path, output_dir, font_size, color, position):
    """
    向图片添加拍摄日期水印。

    Args:
        image_path (str): 原始图片的路径。
        output_dir (str): 添加水印后图片的保存目录。
        font_size (int): 水印文字的字体大小。
        color (str): 水印文字的颜色 (例如, 'white', '#FFFFFF')。
        position (str): 水印在图片上的位置。
    """
    watermark_text = get_exif_date(image_path)
    if not watermark_text:
        print(f"跳过文件 {os.path.basename(image_path)} 因为无法获取拍摄日期。")
        return

    try:
        image = Image.open(image_path).convert("RGBA")
        txt_layer = Image.new("RGBA", image.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(txt_layer)

        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except IOError:
            print("警告: 未找到 Arial 字体，将使用默认字体。")
            font = ImageFont.load_default()

        try:
            text_bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]
        except AttributeError:
            text_width, text_height = draw.textsize(watermark_text, font=font)

        img_width, img_height = image.size
        margin = 10

        position_map = {
            'top-left': (margin, margin),
            'top-right': (img_width - text_width - margin, margin),
            'bottom-left': (margin, img_height - text_height - margin),
            'bottom-right': (img_width - text_width - margin, img_height - text_height - margin),
            'center': ((img_width - text_width) / 2, (img_height - text_height) / 2)
        }

        if position not in position_map:
            print(f"错误: 无效的位置 '{position}'。将使用默认 'bottom-right'。")
            position = 'bottom-right'

        text_position = position_map[position]

        draw.text(text_position, watermark_text, font=font, fill=color)

        watermarked_image = Image.alpha_composite(image, txt_layer)

        base_name = os.path.basename(image_path)
        name, ext = os.path.splitext(base_name)
        output_image = watermarked_image.convert("RGB")
        output_path = os.path.join(output_dir, f"{name}_watermarked.jpg")
        output_image.save(output_path, "JPEG")
        print(f"成功为 {base_name} 添加水印，并保存至 {output_path}")

    except Exception as e:
        print(f"为 {os.path.basename(image_path)} 添加水印时失败: {e}")


def main():
    """
    主函数，用于解析命令行参数并处理所有图片。
    """
    parser = argparse.ArgumentParser(
        description="为一个目录下的所有图片添加拍摄日期水印。",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("path", type=str, help="包含图片的目录路径。")
    parser.add_argument("--size", "-s", type=int, default=36, help="水印字体大小 (默认: 36)。")
    parser.add_argument("--color", "-c", type=str, default="white",
                        help="水印颜色 (名称或十六进制值, 例如 'white' 或 '#FFFFFF') (默认: 'white')。")
    parser.add_argument(
        "--position", "-p",
        type=str,
        default="bottom-right",
        choices=['top-left', 'top-right', 'bottom-left', 'bottom-right', 'center'],
        help="""水印位置 (默认: 'bottom-right')。
可选值:
- top-left: 左上角
- top-right: 右上角
- bottom-left: 左下角
- bottom-right: 右下角
- center: 居中
"""
    )

    args = parser.parse_args()

    input_path = args.path
    if not os.path.isdir(input_path):
        print(f"错误: 路径 '{input_path}' 不是一个有效的目录。")
        return

    # --- 修正部分开始 ---
    # 获取输入目录的绝对路径和基本名称
    input_dir_abs = os.path.abspath(input_path)
    dir_name = os.path.basename(input_dir_abs)

    # 将输出目录创建为输入目录的子目录
    output_dir = os.path.join(input_dir_abs, f"{dir_name}_watermark")
    # --- 修正部分结束 ---

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"已创建输出目录: {output_dir}")

    supported_formats = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff')

    for filename in os.listdir(input_path):
        if filename.lower().endswith(supported_formats):
            image_path = os.path.join(input_path, filename)
            # 确保不会处理输出目录中的文件（如果脚本被多次运行）
            if os.path.abspath(os.path.dirname(image_path)) == os.path.abspath(output_dir):
                continue
            add_watermark(image_path, output_dir, args.size, args.color, args.position)


if __name__ == "__main__":
    main()