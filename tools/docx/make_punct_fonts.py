"""把计划书用到的三款中文字体裁成只含中文标点的小字体，供 repair_pdf.py 往 PDF 里补字时嵌入。

repair_pdf.py 补回 LibreOffice 丢失的行尾标点时，要往 PDF 里嵌入一个字体。整款微软雅黑
有十几 MB，所以预先裁成只含标点的小文件（每个一两 KB）：描出来的字形与文档里其他标点
出自同一款字体，看不出差别。

运行（需要 fontTools）：
  <装有 fontTools 的 Python> -X utf8 tools/docx/make_punct_fonts.py

字体文件不进仓库：微软雅黑、黑体是商业字体，裁出来的文件不能对外分发。
换电脑或重新克隆之后，重建计划书之前先运行一次（tools/docx/build.sh 发现缺字体、
并且配置了 PYTHON_FONTTOOLS 时会自动生成）。
"""
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent / "fonts"
FONTS = Path("C:/Windows/Fonts")
# (系统字体, .ttc 里的字体序号, 输出名)，对应渲染器 lib.js 里用到的三款中文字体
PAIRS = [
    (FONTS / "msyh.ttc", 0, "MicrosoftYaHei-punct.ttf"),
    (FONTS / "msyhbd.ttc", 0, "MicrosoftYaHei-Bold-punct.ttf"),
    (FONTS / "simhei.ttf", 0, "SimHei-punct.ttf"),
]
# 可能悬挂在行尾的中文标点，与 repair_pdf.py 的 HANGING 保持一致
PUNCT = "，。；：、！？）】》”’"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for source, index, name in PAIRS:
        options = subset.Options()
        options.hinting = False
        # .ttc 是“字体集合”，要指明取其中第几款；普通 .ttf 没有这一说
        font = TTFont(str(source), fontNumber=index) if source.suffix == ".ttc" else TTFont(str(source))
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=[ord(c) for c in PUNCT])
        subsetter.subset(font)
        target = OUT / name
        subset.save_font(font, str(target), options)
        font.close()
        print(f"{name}: {target.stat().st_size} 字节")


if __name__ == "__main__":
    main()
