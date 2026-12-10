"""把多张实拍原图拼成缩略联系表，便于一次性目检（不改变原图）。

运行： python contact.py <输出名> <列数> <每格宽> <原图名,逗号分隔>
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "capture" / "raw"


def main():
    out_name, columns, cell_width = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    names = [name for name in sys.argv[4].split(",") if name]
    cells = []
    for name in names:
        image = Image.open(RAW / f"{name}.png").convert("RGB")
        height = round(image.height * cell_width / image.width)
        cells.append((name, image.resize((cell_width, height), Image.LANCZOS)))
    rows = (len(cells) + columns - 1) // columns
    cell_height = max(cell.height for _, cell in cells) + 26
    sheet = Image.new("RGB", (columns * (cell_width + 8) + 8, rows * (cell_height + 8) + 8), (60, 60, 64))
    draw = ImageDraw.Draw(sheet)
    for index, (name, cell) in enumerate(cells):
        x = 8 + (index % columns) * (cell_width + 8)
        y = 8 + (index // columns) * (cell_height + 8)
        sheet.paste(cell, (x, y + 24))
        draw.text((x + 4, y + 6), name, fill=(255, 255, 255))
    path = ROOT / "capture" / f"_contact_{out_name}.png"
    sheet.save(path, "PNG")
    print(path, sheet.size)


if __name__ == "__main__":
    main()
