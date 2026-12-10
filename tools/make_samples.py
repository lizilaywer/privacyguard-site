"""生成网站演示用的虚构样例文档。

虚构原则（网站与宣传只用这些样例，绝不使用真实案卷）：
  - 人物：脚本虚构的姓名，不指向任何具体的人；
  - 身份证号：区划码用未分配的代码（如 340199），格式与校验位合法，但不可能对应任何真人；
  - 单位：公司名用生造词并经检索确认无同名主体；律所、银行一律写“某某”；
  - 地名：使用不存在的“云麓区”，路名、小区名均为生造；
  - 邮箱：一律使用保留域名 example.com。

输出：
  capture/samples/民事起诉状（虚构演示）.pdf      两页：起诉状 + 合同签署页（含合成印章/签名/手印）
  capture/samples/房屋租赁合同（虚构演示）.docx
  capture/samples/刑事卷宗节选（虚构演示）.pdf    四页：起诉意见书 / 户籍与前科 / 讯问笔录 / 辨认笔录
  capture/samples/fictional_entities.json         全部虚构信息的清单，以及刑事卷宗里“关键段落”的位置
"""
import io
import json
import math
from pathlib import Path

import fitz
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "capture" / "samples"
OUT.mkdir(parents=True, exist_ok=True)

FONTS = Path("C:/Windows/Fonts")
# 写进 PDF 的字体用 fontTools 预先裁好的小字体（make_subset_fonts.py）。
# 不能改用 doc.subset_fonts()：经它处理的字体，MuPDF 读出的汉字字形框宽度是 0，
# 软件导出脱敏时会把紧贴遮罩右边的字符一并删掉（v40.3.7 实测，规则扫描与全文遮罩都会触发）。
FANGSONG = str(OUT / "_fonts" / "FangSong-sub.ttf")
SIMHEI_PDF = str(OUT / "_fonts" / "SimHei-sub.ttf")
SIMHEI = str(FONTS / "simhei.ttf")   # 只给印章图片（PIL）用
KAITI = str(FONTS / "simkai.ttf")
SEAL_RED = (196, 24, 30)

FOOTER = "虚构演示文档 · 人物、单位、地址与号码均为虚构，如有雷同纯属巧合"

# ---------- 校验位 ----------
ID_WEIGHTS, ID_CODES = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2], "10X98765432"
USCC_CHARS = "0123456789ABCDEFGHJKLMNPQRTUWXY"
USCC_WEIGHTS = [1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28]


def id_number(body17):
    return body17 + ID_CODES[sum(int(a) * b for a, b in zip(body17, ID_WEIGHTS)) % 11]


def card_number(body):
    """body 为不含校验位的部分；校验位追加在最右侧，所以 body 从右数第 2、4、6… 位要乘 2。"""
    total = 0
    for index, digit in enumerate(reversed(body), start=2):
        digit = int(digit)
        if index % 2 == 0:
            digit = digit * 2
            total += digit - 9 if digit > 9 else digit
        else:
            total += digit
    return body + str((10 - total % 10) % 10)


def uscc(body17):
    total = sum(USCC_CHARS.index(c) * w for c, w in zip(body17, USCC_WEIGHTS))
    return body17 + USCC_CHARS[(31 - total % 31) % 31]


# ---------- 虚构信息（全部见 fictional_entities.json） ----------
AREA = "340199"  # 未分配的区划码：不对应任何真实的县级行政区
ID_ZHANG = id_number(AREA + "19850312123")
ID_WANG = id_number("341899" + "19780615432")
ID_ZHAO = id_number("340299" + "19951120386")
ID_CHEN = id_number(AREA + "19900708451")
CARD_A = card_number("629000000000123")
CARD_B = card_number("629000000000456")
CARD_C = card_number("629000000000789")
CODE_A = uscc("91" + AREA + "MA8TKL2X9")

DISTRICT = "合肥市云麓区"
ADDR_ZHANG = "安徽省" + DISTRICT + "清和路18号临湖苑3栋502室"
ADDR_COMPANY = "安徽省" + DISTRICT + "清晏路66号云麓中心18层"
ADDR_ZHOU = "安徽省" + DISTRICT + "临湖路320号青梧里5栋1803室"
ADDR_CHEN = "安徽省" + DISTRICT + "青梧里12栋601室"
COMPANY = "合肥云麓营造建筑工程有限公司"
PLAZA = "云麓家居广场"

MOBILE_ZHANG, MOBILE_ZHOU = "13800001234", "13900005678"
MOBILE_WANG, MOBILE_ZHAO = "13700009876", "13600004321"
TEL_LAWYER = "0551-60001234"


def entities():
    """网站截图里会出现的人物、单位、号码一览，供核对与对外说明使用。"""
    return {
        "note": "以下全部由 make_samples.py 生成，不取自任何真实材料。",
        "人物": ["张伟华", "李明远", "李国强", "周建峰", "王建国", "赵晓婷", "陈志远", "赵某甲"],
        "单位": [COMPANY, "某某律师事务所", "某某银行股份有限公司合肥云麓支行", "某某银行股份有限公司合肥清晏支行",
                 DISTRICT + "人民法院", DISTRICT + "人民检察院", "合肥市公安局云麓分局"],
        "地名": [DISTRICT, "清和路", "临湖苑", "清晏路", "云麓中心", "临湖路", "青梧里", PLAZA],
        "身份证号": [ID_ZHANG, ID_WANG, ID_ZHAO, ID_CHEN],
        "银行卡号": [CARD_A, CARD_B, CARD_C],
        "统一社会信用代码": [CODE_A],
        "电话": [MOBILE_ZHANG, MOBILE_ZHOU, MOBILE_WANG, MOBILE_ZHAO, TEL_LAWYER],
        "虚构手法": {
            "身份证号": "区划码 340199 / 341899 / 340299 均未分配，不对应任何真实行政区；校验位按规则计算",
            "银行卡号": "以 629000 开头、后段为规律数字，按 Luhn 规则计算校验位",
            "统一社会信用代码": "登记机关代码用未分配的 340199，组织代码为随机字母数字",
            "公司名": "生造词，2026-12-09 经天眼查检索无同名主体",
            "律所、银行": "一律写作“某某”",
        },
    }


# ---------- 合成印章、手印、签名 ----------
def seal_image(text, size=640):
    """合成红色圆章：外圈 + 五角星 + 环形文字，带轻微油墨噪点。"""
    scale = 2
    side = size * scale
    img = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    center = side // 2
    draw.ellipse((center - 300 * scale, center - 300 * scale, center + 300 * scale, center + 300 * scale),
                 outline=SEAL_RED + (255,), width=13 * scale)
    star = []
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        radius = 92 * scale if index % 2 == 0 else 37 * scale
        star.append((center + radius * math.cos(angle), center + radius * math.sin(angle)))
    draw.polygon(star, fill=SEAL_RED + (255,))
    font = ImageFont.truetype(SIMHEI, 40 * scale)
    count = len(text)
    start, end = math.radians(208), math.radians(-28)
    for index, char in enumerate(text):
        angle = start + (end - start) * index / (count - 1)
        glyph = Image.new("RGBA", (90 * scale, 90 * scale), (0, 0, 0, 0))
        ImageDraw.Draw(glyph).text((45 * scale, 45 * scale), char, font=font, fill=SEAL_RED + (255,), anchor="mm")
        glyph = glyph.rotate(-math.degrees(angle) - 90, resample=Image.BICUBIC)
        radius = 224 * scale
        img.alpha_composite(glyph, (int(center + radius * math.cos(angle) - 45 * scale),
                                    int(center + radius * math.sin(angle) - 45 * scale)))
    noise = Image.effect_noise((side, side), 64).convert("L")
    grain = Image.eval(noise, lambda value: 255 if value > 72 else 150)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), grain))
    return img.resize((size, size), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))


def fingerprint_image(width=150, height=200):
    """合成红手印：同心纹路 + 噪点（纹路的起伏用固定的正弦值，便于复现）。"""
    scale = 3
    img = Image.new("RGBA", (width * scale, height * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = width * scale / 2, height * scale / 2
    for ring in range(34):
        wobble = math.sin(ring * 12.9898)
        rx = (width * 0.46 - ring * 6) * scale * (1 + 0.04 * wobble)
        ry = (height * 0.46 - ring * 6.5) * scale * (1 - 0.04 * wobble)
        if rx <= 2 or ry <= 2:
            break
        draw.arc((cx - rx, cy - ry, cx + rx, cy + ry), start=(ring * 47) % 60, end=250 + (ring * 61) % 150,
                 fill=SEAL_RED + (150,), width=5 * scale // 2)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).ellipse((cx - width * 0.47 * scale, cy - height * 0.49 * scale,
                                  cx + width * 0.47 * scale, cy + height * 0.49 * scale), fill=255)
    img.putalpha(ImageChops.multiply(img.getchannel("A"), mask.filter(ImageFilter.GaussianBlur(9 * scale))))
    return img.resize((width, height), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.7))


def signature_image(text, width=300, height=110):
    img = Image.new("RGBA", (width * 2, height * 2), (0, 0, 0, 0))
    font = ImageFont.truetype(KAITI, 150)
    draw = ImageDraw.Draw(img)
    for index, char in enumerate(text):
        draw.text((40 + index * 178 + (index % 2) * 10, 110 + (index % 2) * 14), char,
                  font=font, fill=(24, 30, 74, 236), anchor="lm")
    img.putalpha(ImageChops.multiply(img.getchannel("A"), Image.effect_noise(img.size, 96).point(lambda v: 255 if v > 58 else 205)))
    return img.rotate(-4, resample=Image.BICUBIC, expand=False).resize((width, height), Image.LANCZOS)


def png_bytes(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


# ---------- 排版 ----------
BODY_SIZE, BODY_LEAD = 12, 22.5


def centered_x(page, text, fontfile, fontsize):
    return (page.rect.width - fitz.Font(fontfile=fontfile).text_length(text, fontsize=fontsize)) / 2


def put_lines(page, lines, fontsize=BODY_SIZE, leading=BODY_LEAD, x=72, y=88, bold=False):
    """逐行写入，返回每行的 (基线 y, 文字)。"""
    placed = []
    for text, indent in lines:
        if text:
            page.insert_text((x + indent, y), text, fontname="demo", fontfile=SIMHEI_PDF if bold else FANGSONG,
                             fontsize=fontsize, color=(0, 0, 0))
        placed.append((y, text))
        y += leading
    return placed


def footer(page, index, total, x=72):
    page.insert_text((x, 822), f"{FOOTER}　　第 {index} 页 / 共 {total} 页", fontname="demo", fontfile=FANGSONG,
                     fontsize=8.5, color=(0.45, 0.45, 0.45))


def band(placed, first, last, pad=7):
    """把若干行圈成一条横贯页面的“关键段落”，返回 (y0, y1)。"""
    top = placed[first][0] - BODY_SIZE - pad
    bottom = placed[last][0] + BODY_SIZE * 0.35 + pad
    return round(top, 1), round(bottom, 1)


# ---------- 民事起诉状（两页） ----------
COMPLAINT = [
    ("原告：张伟华，男，1985年3月12日出生，汉族，", 0),
    ("住" + ADDR_ZHANG + "，", 36),
    ("公民身份号码" + ID_ZHANG + "，联系电话：" + MOBILE_ZHANG + "。", 36),
    ("委托诉讼代理人：李明远，某某律师事务所律师，联系电话：" + TEL_LAWYER + "。", 0),
    ("被告：" + COMPANY + "，统一社会信用代码：" + CODE_A + "。", 0),
    ("住所地：" + ADDR_COMPANY + "。", 36),
    ("法定代表人：李国强，执行董事兼总经理。", 36),
    ("", 0),
    ("诉讼请求：", 0),
    ("一、判令被告向原告支付拖欠的工程款人民币486,000元；", 24),
    ("二、判令被告以486,000元为基数，自2025年1月1日起至实际清偿之日止，", 24),
    ("按全国银行间同业拆借中心公布的一年期贷款市场报价利率支付逾期利息；", 48),
    ("三、本案诉讼费用由被告承担。", 24),
    ("", 0),
    ("事实与理由：", 0),
    ("2024年5月10日，原告与被告签订《建筑装饰工程施工合同》，约定由原告承接", 24),
    ("被告发包的" + PLAZA + "室内装修工程，合同总价款人民币1,286,000元。", 24),
    ("合同签订后，原告依约施工，" + PLAZA + "装修工程于2024年10月28日验收合格并交付使用。", 24),
    ("2024年6月15日、8月20日，被告通过其在某某银行合肥云麓支行开立的", 24),
    ("账户（账号" + CARD_A + "）分两次向原告支付工程进度款共计", 24),
    ("人民币800,000元。剩余工程款486,000元经原告两次书面催告，被告至今未付。", 24),
    ("原告认为，被告无正当理由拖欠工程款，已构成违约。为维护原告的合法权益，", 24),
    ("特依据《中华人民共和国民法典》第五百七十七条、第七百八十八条之规定，", 24),
    ("向贵院提起诉讼，恳请依法判如所请。", 24),
]

SIGN_PAGE = [
    ("甲方（发包人）：" + COMPANY, 0),
    ("法定代表人：李国强", 24),
    ("地址：" + ADDR_COMPANY, 24),
    ("工程名称：" + PLAZA + "室内装修工程", 24),
    ("开户银行：某某银行股份有限公司合肥云麓支行", 24),
    ("银行账号：" + CARD_A, 24),
    ("联系人：周建峰　电话：" + MOBILE_ZHOU, 24),
    ("电子邮箱：zhoujianfeng@example.com", 24),
    ("", 0),
    ("乙方（承包人）：张伟华", 0),
    ("身份证号码：" + ID_ZHANG, 24),
    ("地址：" + ADDR_ZHANG, 24),
    ("开户银行：某某银行股份有限公司合肥清晏支行", 24),
    ("银行账号：" + CARD_B, 24),
    ("联系电话：" + MOBILE_ZHANG + "　电子邮箱：zhangweihua@example.com", 24),
    ("本合同自双方签字并盖章之日起生效。本合同一式肆份，甲方执贰份，", 24),
    ("乙方执贰份，具有同等法律效力。", 24),
]


def build_complaint(path):
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((centered_x(page, "民 事 起 诉 状", SIMHEI_PDF, 22), 98), "民 事 起 诉 状",
                     fontname="title", fontfile=SIMHEI_PDF, fontsize=22, color=(0, 0, 0))
    put_lines(page, COMPLAINT, y=148)
    y = 148 + BODY_LEAD * len(COMPLAINT) + 14
    for text, indent in (("此致", 0), (DISTRICT + "人民法院", 24), ("", 0), ("", 0), ("具状人：", 288)):
        if text:
            page.insert_text((72 + indent, y), text, fontname="demo", fontfile=FANGSONG, fontsize=BODY_SIZE)
        y += BODY_LEAD
    page.insert_text((72 + 288, y), "二〇二六年十二月九日", fontname="demo", fontfile=FANGSONG, fontsize=BODY_SIZE)
    footer(page, 1, 2)

    page2 = doc.new_page(width=595, height=842)
    title = "建筑装饰工程施工合同（签署页）"
    page2.insert_text((centered_x(page2, title, SIMHEI_PDF, 18), 98), title, fontname="title", fontfile=SIMHEI_PDF, fontsize=18)
    put_lines(page2, SIGN_PAGE, leading=26, y=150)
    # 签署栏：「甲方（盖章）：乙方（签字）：」一行与印章、手印之间留出间距——
    # 印章/手印检测给出的候选框比图像略大，贴得太近会把这一行的字一起框进去。
    page2.insert_text((72, 790), "甲方（盖章）：", fontname="demo", fontfile=FANGSONG, fontsize=BODY_SIZE)
    page2.insert_text((320, 790), "乙方（签字）：", fontname="demo", fontfile=FANGSONG, fontsize=BODY_SIZE)
    page2.insert_image(fitz.Rect(70, 572, 262, 764), stream=png_bytes(seal_image(COMPANY)), overlay=True)
    page2.insert_image(fitz.Rect(432, 718, 522, 751), stream=png_bytes(signature_image("张伟华")), overlay=True)
    page2.insert_image(fitz.Rect(322, 706, 364, 760), stream=png_bytes(fingerprint_image()), overlay=True)
    page2.insert_text((72, 808), "签订日期：2024年5月10日　　　签订地点：安徽省" + DISTRICT, fontname="demo", fontfile=FANGSONG, fontsize=BODY_SIZE)
    footer(page2, 2, 2)

    doc.set_metadata({"title": "民事起诉状（虚构演示）", "author": "PrivacyGuard 虚构演示样例", "producer": "PrivacyGuard demo"})
    doc.save(path, garbage=4, deflate=True)
    doc.close()


# ---------- 刑事卷宗节选（四页）：用来演示“截取重组” ----------
DOSSIER = [
    {
        "title": "起诉意见书（节选）",
        "head": "×公（刑）诉字〔2026〕第018号",
        "lines": [
            ("犯罪嫌疑人陈志远，男，1990年7月8日出生，汉族，初中文化，", 0),
            ("户籍所在地：" + ADDR_CHEN + "，", 24),
            ("公民身份号码" + ID_CHEN + "。", 24),
            ("", 0),
            ("经依法侦查查明：2026年3月至5月间，犯罪嫌疑人陈志远伙同他人（另案处理），", 0),
            ("在本市云麓区临湖路、清晏路等地，先后三次进入沿街商铺，窃得现金及手机等", 24),
            ("财物共计人民币38,600元。案发后，部分赃物已被追回并发还被害人。", 24),
            ("", 0),
            ("上述犯罪事实清楚，证据确实、充分，足以认定。", 0),
            ("", 0),
            ("综上所述，犯罪嫌疑人陈志远的行为已触犯《中华人民共和国刑法》第二百六十四条", 0),
            ("之规定，涉嫌盗窃罪。依照《中华人民共和国刑事诉讼法》第一百六十二条之规定，", 24),
            ("现将此案移送审查起诉。", 24),
        ],
        "tail": DISTRICT + "人民检察院",
        "key": (4, 6),  # “经依法侦查查明”一段
    },
    {
        "title": "户籍证明与前科查询（节选）",
        "head": "编号：户证字第 02671 号",
        "lines": [
            ("姓名：陈志远　　性别：男　　民族：汉族", 0),
            ("出生日期：1990年7月8日　　公民身份号码：" + ID_CHEN, 0),
            ("户籍地址：" + ADDR_CHEN, 0),
            ("", 0),
            ("经查询人口信息系统，上述信息与登记情况一致。特此证明。", 0),
            ("", 0),
            ("前科查询：未发现犯罪记录。", 0),
        ],
        "tail": "合肥市公安局云麓分局（户口专用章）",
        "key": None,
    },
    {
        "title": "讯问笔录（节选）",
        "head": "时间：2026年6月2日9时00分至10时30分　　地点：云麓分局执法办案管理中心",
        "lines": [
            ("问：请你讲一下2026年4月中旬那次盗窃的具体经过。", 0),
            ("", 0),
            ("答：4月13日晚上十一点多，我从临湖路一家手机店的后窗翻进去的，", 0),
            ("偷了柜台里三部手机和收银机里的两千多块钱。手机后来卖给了", 24),
            ("清晏路一家维修店，得款四千五百元。", 24),
            ("", 0),
            ("问：赃款赃物现在何处？", 0),
            ("答：钱已经被我花掉了，卖手机的钱也用完了。", 0),
            ("", 0),
            ("问：你对上述事实有什么要补充的吗？", 0),
            ("答：没有了。我认罪认罚。", 0),
        ],
        "tail": "以上笔录我看过，和我说的相符。　被讯问人：陈志远",
        "key": (2, 4),  # 关键供述
    },
    {
        "title": "辨认笔录（节选）",
        "head": "时间：2026年6月5日15时00分　　地点：云麓分局执法办案管理中心",
        "lines": [
            ("辨认人：赵某甲，系临湖路某手机店经营者。", 0),
            ("辨认目的：辨认2026年4月13日凌晨进入其店内行窃的男子。", 0),
            ("", 0),
            ("辨认经过：侦查人员将十二张不同男性的照片混杂排列，编号为一至十二。", 0),
            ("辨认人逐一查看后指出：七号照片上的人（即陈志远）就是当晚进入其店内", 24),
            ("行窃的男子。", 24),
            ("", 0),
            ("附：被辨认人照片列表及辨认人照片各一份（略）。", 0),
        ],
        "tail": "辨认人：赵某甲　　侦查人员：×××　×××",
        "key": (3, 5),  # 辨认经过
    },
]


def build_dossier(path, regions_path):
    doc = fitz.open()
    regions = {}
    for number, part in enumerate(DOSSIER, start=1):
        page = doc.new_page(width=595, height=842)
        page.insert_text((centered_x(page, part["title"], SIMHEI_PDF, 20), 92), part["title"],
                         fontname="title", fontfile=SIMHEI_PDF, fontsize=20)
        page.insert_text((300 - fitz.Font(fontfile=FANGSONG).text_length(part["head"], fontsize=11) / 2, 124),
                         part["head"], fontname="demo", fontfile=FANGSONG, fontsize=11, color=(0.25, 0.25, 0.25))
        placed = put_lines(page, part["lines"], leading=26, y=170)
        y = 170 + 26 * len(part["lines"]) + 30
        width = fitz.Font(fontfile=FANGSONG).text_length(part["tail"], fontsize=BODY_SIZE)
        page.insert_text((523 - width, y), part["tail"], fontname="demo", fontfile=FANGSONG, fontsize=BODY_SIZE)
        footer(page, number, len(DOSSIER))
        if part["key"]:
            regions[str(number)] = {"title": part["title"], "band": band(placed, *part["key"], pad=9)}
    doc.set_metadata({"title": "刑事卷宗节选（虚构演示）", "author": "PrivacyGuard 虚构演示样例", "producer": "PrivacyGuard demo"})
    doc.save(path, garbage=4, deflate=True)
    doc.close()
    Path(regions_path).write_text(json.dumps(regions, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


# ---------- 房屋租赁合同（Word） ----------
def build_lease(path):
    document = Document()
    style = document.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "仿宋")

    def para(text, bold=False, size=12, align=None, indent=True, space_after=6):
        paragraph = document.add_paragraph()
        run = paragraph.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)
        run.font.name = "Times New Roman"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "仿宋")
        if align is not None:
            paragraph.alignment = align
        if indent:
            paragraph.paragraph_format.first_line_indent = Pt(24)
        paragraph.paragraph_format.space_after = Pt(space_after)
        paragraph.paragraph_format.line_spacing = 1.5

    para("房屋租赁合同", bold=True, size=18, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_after=14)
    para("出租方（甲方）：王建国　　身份证号码：" + ID_WANG, indent=False)
    para("联系电话：" + MOBILE_WANG + "　　电子邮箱：wangjianguo@example.com", indent=False)
    para("承租方（乙方）：赵晓婷　　身份证号码：" + ID_ZHAO, indent=False)
    para("联系电话：" + MOBILE_ZHAO + "　　电子邮箱：zhaoxiaoting@example.com", indent=False, space_after=10)
    para("根据《中华人民共和国民法典》及相关法律法规的规定，甲乙双方在平等、自愿、协商一致的基础上，就房屋租赁事宜达成如下协议：")
    para("第一条　房屋基本情况", bold=True)
    para("甲方将位于" + ADDR_ZHOU + "的房屋出租给乙方居住使用，建筑面积98.6平方米，装修及附属设施以双方签署的《房屋交割清单》为准。")
    para("第二条　租赁期限", bold=True)
    para("租赁期限共12个月，自2026年1月1日起至2026年12月31日止。租赁期满，甲方有权收回房屋，乙方如需续租，应于期满前30日书面提出，经甲方同意后另行签订续租协议。")
    para("第三条　租金及支付方式", bold=True)
    para("月租金为人民币3,800元（大写：叁仟捌佰元整）。乙方应于每月5日前以银行转账方式支付至甲方指定账户：")
    para("开户银行：某某银行股份有限公司合肥云麓支行", indent=False)
    para("银行账号：" + CARD_C, indent=False)
    para("第四条　押金及其他费用", bold=True)
    para("乙方应于本合同签订时向甲方支付押金人民币7,600元。租赁期间的水费、电费、燃气费、物业管理费由乙方承担；房屋维修基金、房产税等由甲方承担。")
    para("第五条　违约责任", bold=True)
    para("任何一方违反本合同约定，应向守约方支付月租金二倍数额的违约金；给守约方造成损失的，还应赔偿相应损失。")
    para("第六条　争议解决", bold=True)
    para("本合同履行过程中发生争议，双方应协商解决；协商不成的，任何一方可向房屋所在地人民法院提起诉讼。")
    para("本合同一式贰份，甲乙双方各执壹份，自双方签字之日起生效。", space_after=30)
    para("甲方（签字）：王建国　　　　　　　　乙方（签字）：赵晓婷", indent=False)
    para("签订日期：2025年12月20日", indent=False, space_after=24)
    para("虚构演示文档 · 人物、地址与号码均为虚构", indent=False, size=9)
    document.core_properties.title = "房屋租赁合同（虚构演示）"
    document.core_properties.author = "PrivacyGuard 虚构演示样例"
    document.save(path)


if __name__ == "__main__":
    complaint = OUT / "民事起诉状（虚构演示）.pdf"
    dossier = OUT / "刑事卷宗节选（虚构演示）.pdf"
    lease = OUT / "房屋租赁合同（虚构演示）.docx"
    regions = OUT / "dossier_regions.json"
    build_complaint(complaint)
    build_dossier(dossier, regions)
    build_lease(lease)
    (OUT / "fictional_entities.json").write_text(json.dumps(entities(), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    for path in (complaint, dossier, lease, regions):
        print(path.name, path.stat().st_size)
    print("ID", ID_ZHANG, ID_WANG, ID_ZHAO, ID_CHEN, "| CARD", CARD_A, CARD_B, CARD_C, "| USCC", CODE_A)
