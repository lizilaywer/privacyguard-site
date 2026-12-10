"""把样例要用的两款字体裁成只含所需字符的小字体文件。

输入：C:\\Windows\\Fonts\\simfang.ttf、simhei.ttf，以及 make_samples.py 用到的全部字符
输出：capture/samples/_fonts/FangSong-sub.ttf、SimHei-sub.ttf

为什么不用 PyMuPDF 的 doc.subset_fonts()：
  经它处理过的字体，MuPDF 读出的汉字字形框宽度是 0。导出脱敏时，PyMuPDF 删除的是
  “字形框与遮罩矩形相交”的字符，于是紧贴遮罩右边的字符会被一并删掉（规则扫描与
  全文遮罩都会触发）。由 fontTools 预先裁好的字体字形框正常，不会出现这个问题。

运行（需要 fontTools，PrivacyGuard 的虚拟环境里没有；哪个 Python 装了 fontTools 就用哪个，
      可以在 tools/local.env 里用 PYTHON_FONTTOOLS 记下来）：
  <装有 fontTools 的 Python> -X utf8 tools/make_subset_fonts.py
"""
import json
from pathlib import Path

from fontTools import subset

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "capture" / "samples" / "_fonts"
FONTS = Path("C:/Windows/Fonts")
# (系统字体, 输出名)
PAIRS = [(FONTS / "simfang.ttf", "FangSong-sub.ttf"), (FONTS / "simhei.ttf", "SimHei-sub.ttf")]
# 字符来源：生成脚本的源码本身 + 虚构信息清单 + 可见 ASCII + 少量排版符号
SOURCES = (ROOT / "tools" / "make_samples.py", ROOT / "capture" / "samples" / "fictional_entities.json")
EXTRA = "　·—…～〇％"


def collect():
    chars = set(chr(code) for code in range(0x20, 0x7F)) | set(EXTRA)
    for path in SOURCES:
        if path.exists():
            chars |= set(path.read_text(encoding="utf-8"))
    chars = {c for c in chars if c.isprintable() or c == "\u3000"}
    return chars


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    chars = collect()
    for source, name in PAIRS:
        options = subset.Options()
        font = subset.load_font(str(source), options)
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=[ord(c) for c in sorted(chars)])
        subsetter.subset(font)
        target = OUT / name
        subset.save_font(font, str(target), options)
        font.close()
        print(f"{name}: {target.stat().st_size // 1024} KB（原 {source.stat().st_size // 1048576} MB）")
