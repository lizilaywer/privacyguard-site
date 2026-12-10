"""从整屏预览截图里裁出计划书要用的插图。

输入：preview/v2/*.png（桌面 1440×1800、手机 390×1700 的整屏截图，最终版页面）
输出：preview/slices/*.png

内置浏览器的“裁剪截图”“整页截图”都会把画面拼错，所以一律整屏截图，再在这里按坐标裁切。

带动效的两处截图是定格画面：画框动效用 data-stage-time 定格（截图时设 1300 / 3500 / 8000 毫秒三帧），
截取重组的循环动效在截图时关掉。页面上的动效是连续播放的，纸面文档只能取静止的几帧。
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "preview" / "v2"
OUT = ROOT / "preview" / "slices"
# 拼图上的中文小标注要用系统里带汉字的字体（PIL 的默认位图字体画不出汉字）
LABEL_FONT = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 20)

# 输出名、来源、裁切范围（左、上、右、下）。各区块的整屏截图都是从区块顶部上方约 70 像素处拍的，
# 所以去掉顶部导航后从 70 开始裁；下边界按各区块实际高度取（位置用页面实测的元素坐标核对过）。
# 输出名的序号跟随首页从上到下的顺序（功能区在“为什么需要”之前，2026-12-10 上线版对调过）。
CROPS = [
    ("d_01-首屏", "d-hero", (0, 0, 1440, 935)),
    ("d_02-脱敏前后对比", "d-demo", (0, 70, 1440, 1100)),
    ("d_03-功能一-画框", "d-feature-box", (0, 70, 1440, 1560)),
    ("d_04-功能二-替换", "d-feature-replace", (0, 70, 1440, 620)),
    ("d_05-功能三-截取重组", "d-feature-extract", (0, 70, 1440, 950)),
    ("d_06-提取模式界面", "d-feature-extract", (100, 965, 1340, 1770)),
    ("d_07-为什么需要", "d-why", (0, 70, 1440, 940)),
    ("d_08-更多功能卡片", "d-cards", (0, 70, 1440, 1250)),
    ("d_09-关于信任", "d-trust", (0, 70, 1440, 990)),
    ("d_10-三步上手", "d-steps", (0, 70, 1440, 1545)),
    ("d_11-下载", "d-download", (0, 70, 1440, 1540)),
    ("d_12-常见问题", "d-faq", (0, 70, 1440, 1390)),
    ("d_13-开发者与页脚", "d-footer", (0, 780, 1440, 1800)),
    ("d_14-下载页", "dl-01", (0, 0, 1440, 1135)),
    ("d_15-下载页-首次打开", "dl-02", (0, 70, 1440, 815)),
    ("d_16-下载页-国内下载与版本记录", "dl-03", (0, 180, 1440, 1350)),
]

# 首屏的三个画面：黑色遮罩、白色遮罩、自选颜色（深蓝）。取主图连同右上角的“遮罩颜色”卡和窗口底栏
COLOUR_STATES = [("d-hero", "黑色遮罩"), ("d-hero-white", "白色遮罩"), ("d-hero-custom", "自选颜色（深蓝）")]
COLOUR_CROP = (630, 165, 1370, 735)

# 画框动效的两帧：确认窗口里勾选全文（3500 毫秒）、处理完成后第 2 页的同一处出现（8000 毫秒）
STAGE_FRAMES = [("d-stage-3500", "② 确认并选择"), ("d-stage-8000", "③ 全文处理完成")]
STAGE_CROP = (110, 750, 1330, 1500)

# 手机端拼图：首屏文案、首屏主图（含遮罩颜色与进度条）、画框动效。后两张是从页面中段拍的，
# 顶部 60 像素是吸顶的导航栏，裁掉
MOBILE = [("m-01", (0, 0, 390, 844)), ("m-02", (0, 64, 390, 908)), ("m-stage", (0, 400, 390, 1244))]


def load(name):
    return Image.open(SRC / f"{name}.png").convert("RGB")


def labelled(image, text):
    """在拼图的每一帧上方留一条白边写说明，读者不用回头找图注。"""
    bar = 40
    sheet = Image.new("RGB", (image.width, image.height + bar), (255, 255, 255))
    sheet.paste(image, (0, bar))
    ImageDraw.Draw(sheet).text((8, 7), text, fill=(42, 52, 66), font=LABEL_FONT)
    return sheet


def colour_sheet():
    tiles = [labelled(load(name).crop(COLOUR_CROP), text) for name, text in COLOUR_STATES]
    gap = 16
    width = sum(tile.width for tile in tiles) + gap * (len(tiles) - 1)
    sheet = Image.new("RGB", (width, tiles[0].height), (228, 224, 214))
    left = 0
    for tile in tiles:
        sheet.paste(tile, (left, 0))
        left += tile.width + gap
    return sheet


def stage_sheet():
    tiles = [labelled(load(name).crop(STAGE_CROP), text) for name, text in STAGE_FRAMES]
    gap = 14
    sheet = Image.new("RGB", (tiles[0].width, sum(tile.height for tile in tiles) + gap), (228, 224, 214))
    top = 0
    for tile in tiles:
        sheet.paste(tile, (0, top))
        top += tile.height + gap
    return sheet


def mobile_sheet():
    gap, pad = 10, 20
    width = len(MOBILE) * 390 + (len(MOBILE) + 1) * gap
    height = max(box[3] - box[1] for _, box in MOBILE) + pad * 2
    sheet = Image.new("RGB", (width, height), (231, 228, 220))
    for index, (name, box) in enumerate(MOBILE):
        screen = load(name).crop(box)
        sheet.paste(screen, (gap + index * (390 + gap), pad))
    return sheet


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    sizes = {}
    for name, source, box in CROPS:
        image = load(source)
        assert image.size == (1440, 1800), (source, image.size)
        out = image.crop(box)
        out.save(OUT / f"{name}.png")
        sizes[name] = out.size
    out = colour_sheet()
    out.save(OUT / "d_01b-首屏遮罩颜色.png")
    sizes["d_01b-首屏遮罩颜色"] = out.size
    out = stage_sheet()
    out.save(OUT / "d_03b-画框动效两帧.png")
    sizes["d_03b-画框动效两帧"] = out.size
    out = mobile_sheet()
    out.save(OUT / "m_00-手机端拼图.png")
    sizes["m_00-手机端拼图"] = out.size
    for name, size in sizes.items():
        print(f"{name}.png  {size[0]}x{size[1]}")
