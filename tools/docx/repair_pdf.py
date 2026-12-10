"""补回 LibreOffice 转 PDF 时丢失的行尾标点。

现象：两端对齐的段落里，个别行的末字刚好压到版心右边界时，紧跟在后面的标点（，；等）本该
“悬挂”在版心外——同一份文件里另外二十多处都是这样排的——LibreOffice 却既不悬挂也不换行，
直接把它丢了：PDF 里少一个字，句子读起来是断的。Word 文件本身没有问题（Word 排这一行不会丢），
所以只修 PDF：逐段核对 Word 与 PDF 的文字，把丢掉的标点用同一款字体、同一字号补画在那一行的行尾。

  python repair_pdf.py <pdf> <docx>          只检查：列出丢失的字（有则退出码 2）
  python repair_pdf.py <pdf> <docx> --fix    补回后覆盖 PDF，再核对一遍

只处理“行尾少了一个悬挂标点”这一种情况。对不上、但不是这种情况的，原样报出来，不动文件。
补字用的字体是 make_punct_fonts.py 预先裁好的小字体（只含标点，各三 KB 左右）。
"""
import difflib
import html
import os
import re
import sys
import zipfile
from pathlib import Path

import fitz  # PyMuPDF

HERE = Path(__file__).resolve().parent
# 可能悬挂在行尾的中文标点，与 make_punct_fonts.py 的 PUNCT 保持一致
HANGING = set("，。；：、！？）】》”’")
# PDF 里的字体名 → 预裁的小字体；粗体要排在常规体前面
FONT_FILES = [
    ("MicrosoftYaHei-Bold", "MicrosoftYaHei-Bold-punct.ttf"),
    ("MicrosoftYaHei", "MicrosoftYaHei-punct.ttf"),
    ("SimHei", "SimHei-punct.ttf"),
]
EDGE = 62  # 页眉、页脚离页面上下沿的距离（磅），这个范围里的文字不参与核对


def docx_paragraphs(docx_path):
    """Word 正文各段的文字（去掉空白）。页眉页脚不在正文里；目录条目带域代码，不参与核对。"""
    with zipfile.ZipFile(docx_path) as zf:
        xml = zf.read("word/document.xml").decode("utf-8")
    xml = xml[xml.find("<w:body>"):]
    out = []
    for para in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        if "PAGEREF" in para or ("<w:instrText" in para and "TOC" in para):
            continue
        text = html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", para)))
        text = re.sub(r"\s+", "", text)
        if len(text) >= 4:
            out.append(text)
    return out


def pdf_lines(doc):
    """按阅读顺序列出正文各行；每行是 (字, 字的位置, 所在文字段) 的列表。"""
    lines = []
    for pno, page in enumerate(doc):
        height = page.rect.height
        page_lines = []
        for block in page.get_text("rawdict")["blocks"]:
            if block.get("type") != 0 or block["bbox"][3] < EDGE or block["bbox"][1] > height - EDGE:
                continue
            for line in block["lines"]:
                chars = [(c["c"], c, span) for span in line["spans"] for c in span["chars"]
                         if not c["c"].isspace()]
                if chars:
                    page_lines.append(chars)
        lines.extend({"page": pno, "chars": chars} for chars in _merge_back(page_lines))
    return lines


def _merge_back(page_lines):
    """把补画的标点并回它所属的行。

    补画排在页面内容流的最后，读出来的顺序也是最后，会单独成一行；按位置找到它紧跟的那一行
    （同一基线、紧贴行尾），接到那行的末尾。表格单元格里单独成行的字（如“1”）离别的行尾都远，不会被误并。
    """
    for stray in [line for line in page_lines if len(line) == 1 and line[0][0] in HANGING]:
        _, box, _ = stray[0]
        for line in page_lines:
            if line is stray or len(line) < 2:
                continue
            last = line[-1][1]
            if abs(last["origin"][1] - box["origin"][1]) < 0.5 and last["bbox"][2] - 1 <= box["bbox"][0] <= last["bbox"][2] + 3:
                line.append(stray[0])
                page_lines.remove(stray)
                break
    return page_lines


def flat_text(lines):
    """各行的字连成一整串，并记下每个字来自哪一行、第几个字。"""
    text, where = [], []
    for line_no, line in enumerate(lines):
        for char_no, (ch, _, _) in enumerate(line["chars"]):
            text.append(ch)
            where.append((line_no, char_no))
    return "".join(text), where


def locate(flat, text):
    """段落开头在全文里的位置；开头几个字恰好丢了时，往后挪一位再找。

    同样的 8 个字在全文里可能出现好几次（比如 releases.json 在目录树和正文里都有），
    所以每个候选位置都比一下：从它起与段落开头连续对得上多少个字，取对得最多的那个。
    """
    best, best_run = -1, 0
    for offset in range(max(1, len(text) - 7)):
        probe, found, start = text[offset:offset + 8], 0, 0
        while found < 50:
            pos = flat.find(probe, start)
            if pos < 0:
                break
            start, found = pos + 1, found + 1
            candidate = pos - offset
            if candidate < 0:
                continue
            run = 0
            while run < len(text) and candidate + run < len(flat) and flat[candidate + run] == text[run]:
                run += 1
            if run > best_run:
                best, best_run = candidate, run
        if best_run == len(text):
            break
    return best


def missing(paragraphs, flat, where, lines):
    """逐段核对。返回 (丢失的标点 [(页码, 行号, 字)], 对不上的说明)。"""
    lost, problems = [], []
    for text in paragraphs:
        if text in flat:
            continue
        start = locate(flat, text)
        if start < 0:
            problems.append(f"PDF 里找不到这一段的开头：{text[:24]}…")
            continue
        window = flat[start:start + len(text) + 60]
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, text, window, autojunk=False).get_opcodes():
            if tag == "equal" or (tag == "insert" and i2 == len(text)):
                continue  # 段落后面多出来的是下一段的文字，不算
            if tag == "delete" and j1 > 0 and set(text[i1:i2]) <= HANGING:
                line_no, char_no = where[start + j1 - 1]
                if char_no == len(lines[line_no]["chars"]) - 1:  # 丢的字在行尾
                    lost.extend((lines[line_no]["page"], line_no, ch) for ch in text[i1:i2])
                    continue
            problems.append(f"对不上：Word 里是“{text[max(0, i1 - 8):i2 + 8]}”，"
                            f"PDF 里是“{window[max(0, j1 - 8):j2 + 8]}”")
    return lost, problems


def font_file(pdf_font):
    """按 PDF 里的字体名挑小字体。表格、代码块里的拉丁字体兜底用微软雅黑常规体：丢的只会是中文标点。"""
    for key, name in FONT_FILES:
        if pdf_font.startswith(key):
            return HERE / "fonts" / name
    return HERE / "fonts" / FONT_FILES[1][1]


def repair(pdf_path, lost, lines):
    """把丢掉的标点补画在各自行的行尾，另存后覆盖原 PDF。"""
    with fitz.open(pdf_path) as doc:
        for pno, line_no, ch in lost:
            _, box, span = lines[line_no]["chars"][-1]
            path = font_file(span["font"])
            if not path.exists():
                sys.exit(f"缺少补字用的小字体 {path.name}。它由系统字体裁出来、不进仓库，"
                         "请先运行 make_punct_fonts.py（需要装有 fontTools 的 Python）生成。")
            color = span["color"]
            doc[pno].insert_text(
                fitz.Point(box["bbox"][2] + 0.2, box["origin"][1]), ch,
                fontname="P" + re.sub(r"[^A-Za-z]", "", path.stem), fontfile=str(path),
                fontsize=span["size"], color=tuple(((color >> shift) & 255) / 255 for shift in (16, 8, 0)))
        tmp = pdf_path.with_name(pdf_path.stem + ".tmp.pdf")
        doc.save(str(tmp), garbage=3, deflate=True)
    os.replace(tmp, pdf_path)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    pdf_path, docx_path = Path(args[0]), Path(args[1])
    paragraphs = docx_paragraphs(docx_path)

    def scan():
        with fitz.open(pdf_path) as doc:
            lines = pdf_lines(doc)
        flat, where = flat_text(lines)
        return lines, missing(paragraphs, flat, where, lines)

    lines, (lost, problems) = scan()
    for pno, line_no, ch in lost:
        tail = "".join(c[0] for c in lines[line_no]["chars"][-12:])
        print(f"PDF 第 {pno + 1} 页：行尾少一个“{ch}”：…{tail}{ch}")
    for line in problems:
        print(line)
    if problems:
        sys.exit("有不属于“行尾丢标点”的对不上的地方，没有改动 PDF")
    if not lost:
        print(f"OK：正文 {len(paragraphs)} 段与 Word 逐字一致，没有丢失的字")
        return
    if "--fix" not in sys.argv:
        sys.exit(2)
    repair(pdf_path, lost, lines)
    _, (still, problems) = scan()
    if problems or still:
        for line in problems:
            print(line)
        sys.exit(f"补画后仍有 {len(still)} 处对不上，请打开 PDF 检查")
    print(f"已补回 {len(lost)} 处丢失的行尾标点；复核：正文 {len(paragraphs)} 段与 Word 逐字一致")


if __name__ == "__main__":
    main()
