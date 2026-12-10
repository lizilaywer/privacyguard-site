"""把实拍原图加工成网页素材（WebP），并渲染对比页、三分对比与截取重组所需的页面图。

输入：capture/raw/*.png、capture/samples/*.pdf、capture/export/*.pdf、仓库里的 Logo
输出：site/assets/img/

每一张图都来自两种来源之一：PrivacyGuard v40.3.7 源码运行时的 QWidget::grab 实拍，
或软件实际导出的 PDF 的页面渲染。演示文档均为脚本生成的虚构样例。
before/after 与三分对比的“处理后”各图，均先校验不含样例中的任何敏感串。
"""
import json
import shutil
from pathlib import Path

import fitz
from PIL import Image, ImageDraw

from paths import privacyguard_repo

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "capture"
RAW = CAPTURE / "raw"
IMG = ROOT / "site" / "assets" / "img"
# PrivacyGuard 源码仓库（取 Logo）：位置写在 tools/local.env，每台电脑各配一次
REPO = privacyguard_repo()
IMG.mkdir(parents=True, exist_ok=True)

SAMPLES = CAPTURE / "samples"
SAMPLE = SAMPLES / "民事起诉状（虚构演示）.pdf"
DOSSIER = SAMPLES / "刑事卷宗节选（虚构演示）.pdf"
EXPORT = CAPTURE / "export"
AFTER_TEXT = EXPORT / "after-text.pdf"
AFTER_SEAL = EXPORT / "after-seal.pdf"
AFTER_REPLACE = EXPORT / "after-replace.pdf"
AFTER_MASK = EXPORT / "after-maskonly.pdf"
# 「脱敏后」的另外两种遮罩颜色：白遮、自选（深蓝）。由 capture_ui.py 的 export_colors / seal_colors 导出，
# 与黑色那份只差颜色（导出时已逐页比对）。对比页点选「遮罩颜色」后按需加载
AFTER_VARIANTS = ("white", "custom")
EXTRACTED = EXPORT / "extract-result.pdf"
# 只在拼接时用到的中间图（两页各取一行，再上下拼成一张），不进站点目录
INTERMEDIATE = CAPTURE / "_intermediate"
BAND_HIGHLIGHT = (37, 99, 235)

PROVENANCE = []

# 截图上的裁切以拍摄时记录的目标中心为基准（见 capture_ui.py 的 mark()），不写死坐标：
# 每一轮的滚动位置可能不同，固定坐标会裁到相邻行。
FACTS = json.loads((CAPTURE / "manifest.json").read_text(encoding="utf-8"))["facts"]
MARKS = FACTS.get("marks", {})


def around(mark_name, left, top, right, bottom):
    point = MARKS[mark_name]
    return (round(point["x"] + left), round(point["y"] + top), round(point["x"] + right), round(point["y"] + bottom))


# 画框演示（网页动效舞台）用的实拍：软件里放大到 232%，同一取景的三张画面——
# 画框之前、处理之后（第 1 页），以及第 2 页被一并处理的同一处。
# 裁切范围相对“张伟华”三个字的中心（见 capture_ui.py 的 mark()），所以每张图里名字都在同一位置。
STAGE_CROP = (-442.7, -255.4, 887.3, 199.6)  # 1330 × 455：从标题“民事起诉状”到身份证号那一行
STAGE_P2_CROP = (-405, -45, 105, 45)          # 510 × 90：“乙方（承包人）：张某”


def stack_card_word():
    """Word 卡片配图：原文预览与替换后预览的前四行，上下各取一条（原图左右两栏并排，卡片里放不下）。"""
    image = Image.open(RAW / "09-word-compare.png").convert("RGB")
    left = image.crop((95, 350, 985, 638))
    right = image.crop((1095, 350, 2025, 638))
    width = 890
    left = left.resize((width, round(left.height * width / left.width)), Image.LANCZOS)
    right = right.resize((width, round(right.height * width / right.width)), Image.LANCZOS)
    gap = 18
    canvas = Image.new("RGB", (width, left.height + gap + right.height), (255, 255, 255))
    canvas.paste(left, (0, 0))
    canvas.paste(right, (0, left.height + gap))
    draw = ImageDraw.Draw(canvas)
    middle = left.height + gap // 2
    for x in range(12, width - 12, 14):
        draw.line([(x, middle), (x + 7, middle)], fill=(211, 206, 194), width=2)
    return save_webp(canvas, "card-word", quality=88)


def save_webp(image, name, quality=80, max_width=None, folder=None):
    if max_width and image.width > max_width:
        height = round(image.height * max_width / image.width)
        image = image.resize((max_width, height), Image.LANCZOS)
    path = (folder or IMG) / f"{name}.webp"
    image.save(path, "WEBP", quality=quality, method=6)
    if folder is None:
        PROVENANCE.append({"file": path.name, "w": image.width, "h": image.height, "kb": round(path.stat().st_size / 1024)})
    return path


def from_raw(source, name, crop=None, max_width=1600, quality=80, folder=None):
    image = Image.open(RAW / source).convert("RGB")
    if crop:
        image = image.crop(crop)
    return save_webp(image, name, quality=quality, max_width=max_width, folder=folder)


def pixmap_image(pixmap):
    return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)


def render_page(pdf, index, name, width=1100):
    with fitz.open(pdf) as document:
        pixmap = document[index].get_pixmap(dpi=200, alpha=False)
    return save_webp(pixmap_image(pixmap), name, quality=84, max_width=width)


def render_crop(pdf, index, rect, name, dpi=300, width=960, quality=88):
    """同一页面区域分别从原文、只遮盖、遮盖并替换三份文件渲染，保证位置一致。"""
    with fitz.open(pdf) as document:
        pixmap = document[index].get_pixmap(dpi=dpi, clip=rect, alpha=False)
    return save_webp(pixmap_image(pixmap), name, quality=quality, max_width=width)


def render_band(pdf, index, band, name, width=440):
    """源页缩略图，标出框选的纵向条带（条带为示意，实际由鼠标拖拽确定）。"""
    with fitz.open(pdf) as document:
        pixmap = document[index].get_pixmap(dpi=120, alpha=False)
    image = pixmap_image(pixmap).convert("RGBA")
    scale = 120 / 72
    top, bottom = band[0] * scale, band[1] * scale
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle([0, top, image.width, bottom], fill=BAND_HIGHLIGHT + (78,))
    draw.rectangle([3, top + 2, image.width - 4, bottom - 2], outline=BAND_HIGHLIGHT + (255,), width=5)
    return save_webp(Image.alpha_composite(image, overlay).convert("RGB"), name, quality=84, max_width=width)


def leak_check(pdf, secrets):
    with fitz.open(pdf) as document:
        text = "".join(page.get_text() for page in document)
    left = [token for token in secrets if token in text]
    if left:
        raise AssertionError(f"{Path(pdf).name} still contains: {left}")


def line_rect(page, start, end, pad_x=10, pad_y=10):
    first = page.search_for(start)[0]
    last = page.search_for(end)[0]
    return fitz.Rect(first.x0 - pad_x, min(first.y0, last.y0) - pad_y,
                     last.x1 + pad_x, max(first.y1, last.y1) + pad_y)


if __name__ == "__main__":
    entities = json.loads((SAMPLES / "fictional_entities.json").read_text(encoding="utf-8"))
    secrets = tuple(token for group in ("身份证号", "银行卡号", "统一社会信用代码", "电话") for token in entities[group]) + (
        "zhoujianfeng@example.com", "zhangweihua@example.com", "合肥云麓营造建筑工程有限公司",
        "云麓家居广场", "临湖苑", "清晏路66号")
    names = ("张伟华", "李明远", "李国强", "周建峰")
    INTERMEDIATE.mkdir(parents=True, exist_ok=True)
    for stale in IMG.glob("*.webp"):
        stale.unlink()

    # 主视觉与整窗截图：只输出页面实际引用的图（改版后不再使用的旧图归档在 capture/assets_unused）
    from_raw("03-pdf-zoom.png", "hero-pdf", max_width=1800, quality=82)
    # 首屏同一画面的另外两种遮罩颜色：白遮、取色遮罩里选的“深蓝”。页面上按需加载，不占首屏
    from_raw("03w-pdf-zoom-white.png", "hero-pdf-white", max_width=1800, quality=82)
    from_raw("03c-pdf-zoom-custom.png", "hero-pdf-custom", max_width=1800, quality=82)
    from_raw("04-pdf-search.png", "ui-search")
    from_raw("05-pdf-grid.png", "ui-grid")
    from_raw("01-home.png", "ui-home")
    from_raw("07-export-options.png", "ui-export-options", max_width=660)
    # 功能卡片配图：只保留「通用规则」面板（设置窗口截图是 1440x1140 的 1 倍像素），保证缩到卡片宽度后勾选项仍可读
    from_raw("06-settings.png", "ui-settings-rules", crop=(370, 370, 1385, 992), max_width=1030, quality=88)
    from_raw("12-extract-ui.png", "ui-extract")
    from_raw("12b-extract-reload.png", "ui-extract-reload")
    from_raw("13-crop.png", "ui-crop")

    # 卡片配图按 16:10 取景：印章、手印、签名和下面两行签署栏；Word 两栏各取前四行
    from_raw("08b-pdf-seal-zoom.png", "detail-seal", crop=(600, 709, 1540, 1297), max_width=888, quality=86)
    stack_card_word()
    from_raw("10-box.png", "box-dialog", max_width=720, quality=88)

    # 画框演示：画框前、处理后同一取景的两张，弹窗的四个真实状态，第 2 页被一并处理的那一行
    from_raw("10-box-before.png", "stage-line-before", crop=around("10-box-drag", *STAGE_CROP), quality=86)
    from_raw("11-box-result.png", "stage-line-after", crop=around("11-box-result", *STAGE_CROP), quality=86)
    from_raw("11d-box-result-p2-zoom.png", "stage-line-p2", crop=around("11d-box-result-p2-zoom", *STAGE_P2_CROP), quality=88)
    for index, source in enumerate(("10-box-bare.png", "10-box-check.png", "10-box-type.png", "10-box.png")):
        from_raw(source, f"stage-dialog-{index}", quality=82)
    geometry = FACTS.get("box_geometry", {}).get("10-box")
    if geometry:
        left, top, right, bottom = STAGE_CROP
        width, height = right - left, bottom - top
        unit = geometry["zoom"] * geometry["dpr"]
        x0, y0, x1, y1 = geometry["rect"]
        # 裁切基准点就是名字方框的中心：方框四边 = 中心 ± 半宽 / 半高（PDF 点 × 缩放 × 像素比）
        half_w, half_h = (x1 - x0) / 2 * unit, (y1 - y0) / 2 * unit
        # 名字方框在舞台画面里的位置（百分比）：网页动画里的选框从这里起、到这里止
        box = {"left": round((-left - half_w) / width * 100, 2), "top": round((-top - half_h) / height * 100, 2),
               "right": round((-left + half_w) / width * 100, 2), "bottom": round((-top + half_h) / height * 100, 2)}
        (CAPTURE / "stage_geometry.json").write_text(json.dumps(
            {"note": "画框演示画面 1330x455 里“张伟华”方框的位置（%），由实拍时的缩放比例换算；"
                     "四边依次是 left / top / right / bottom", "box": box},
            ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print("stage box (%):", box)

    # 脱敏前 / 脱敏后：左为原始虚构样例，右为软件实际导出的结果
    leak_check(AFTER_TEXT, secrets + names)
    leak_check(AFTER_SEAL, secrets + names)
    render_page(SAMPLE, 0, "before-p1")
    render_page(AFTER_TEXT, 0, "after-p1")
    render_page(SAMPLE, 1, "before-p2")
    render_page(AFTER_SEAL, 1, "after-p2")
    for variant in AFTER_VARIANTS:
        leak_check(EXPORT / f"after-text-{variant}.pdf", secrets + names)
        leak_check(EXPORT / f"after-seal-{variant}.pdf", secrets + names)
        render_page(EXPORT / f"after-text-{variant}.pdf", 0, f"after-p1-{variant}")
        render_page(EXPORT / f"after-seal-{variant}.pdf", 1, f"after-p2-{variant}")

    # 三分对比：原文 / 只遮盖 / 遮盖并替换（第 2 页行尾的两处，见 capture_ui.py 的 TRI_PAIRS 说明）
    for term in ("张伟华", "李国强"):
        leak_check(AFTER_REPLACE, (term,))
        leak_check(AFTER_MASK, (term,))
    with fitz.open(SAMPLE) as document:
        page = document[1]
        rows = [("a", line_rect(page, "乙方（承包人）", "张伟华")), ("b", line_rect(page, "法定代表人", "李国强"))]
    for key, rect in rows:
        render_crop(SAMPLE, 1, rect, f"tri-orig-{key}")
        render_crop(AFTER_MASK, 1, rect, f"tri-mask-{key}")
        render_crop(AFTER_REPLACE, 1, rect, f"tri-repl-{key}")

    # 截取重组：三个源页的条带 → 软件实际导出的新文档
    regions = json.loads((SAMPLES / "dossier_regions.json").read_text(encoding="utf-8"))
    for key in sorted(regions, key=int):
        render_band(DOSSIER, int(key) - 1, regions[key]["band"], f"extract-src-{key}")
    render_page(EXTRACTED, 0, "extract-out", width=660)

    # Logo 与站点图标
    logo = REPO / "assets" / "logo" / "export" / "256" / "logo_default_256.png"
    shutil.copyfile(logo, IMG / "logo.png")
    shutil.copyfile(REPO / "assets" / "wx_qrcode.png", IMG / "wx-qrcode.png")
    mark = Image.open(logo).convert("RGBA")
    mark.resize((180, 180), Image.LANCZOS).save(IMG / "apple-touch-icon.png")
    mark.resize((64, 64), Image.LANCZOS).save(IMG / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])

    total = sum(item["kb"] for item in PROVENANCE)
    print(json.dumps({"count": len(PROVENANCE), "total_kb": total}, ensure_ascii=False))
    for item in PROVENANCE:
        print(f"  {item['file']:<30} {item['w']}x{item['h']:<5} {item['kb']:>4} KB")
    (CAPTURE / "asset_provenance.json").write_text(json.dumps({
        "note": "全部为 PrivacyGuard v40.3.7 源码运行的 QWidget::grab 实拍（2160x1350, DPR 1.5）或其实际导出结果的页面渲染；"
                "演示文档为脚本生成的虚构样例，不含任何真实案卷内容。after 与三分对比的处理后各图，"
                "已校验不含样例中的任何敏感串。",
        "assets": PROVENANCE}, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
