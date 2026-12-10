"""目录页码：把正文各标题的真实页码写进 Word 目录，并补齐 Word 需要的几项设置。

渲染库（docx 9.14）打包时已经生成带链接的目录条目并给标题打好书签，只缺页码。
这里不再用技能脚本插入占位条目（那样首条会重复出现），而是直接把页码写进每条的 PAGEREF 域。

  python toc_pages.py prepare <docx>
      补 Word 需要的设置（打开时更新域、标题样式的大纲级别、页脚页码的格式），
      并去掉字段上的待更新标记。
  python toc_pages.py fill <docx> <entries.json>
      在此基础上把页码写进目录；条数或文字对不上就报错退出，不动文件。
  python toc_pages.py extract <pdf> <plan.json> <entries.json>
      逐页找出 PDF 正文里的一、二级标题及其页码，与 plan.json 的标题清单逐条核对后输出。
  python toc_pages.py verify <pdf> <entries.json>
      核对 PDF 目录页上实际印出来的页码与页码表逐条一致（防止拿到的是转换失败的旧 PDF）。
"""
import json
import re
import sys
import zipfile
from pathlib import Path

import fitz  # PyMuPDF
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
H1_PT, H2_PT = 16.0, 14.0  # 标题字号：一级 32 半磅、二级 28 半磅


def w(tag):
    return f"{{{W}}}{tag}"


def squash(text):
    return re.sub(r"\s+", "", text or "")


# ---------- extract：从排好版的 PDF 读出标题页码 ----------

def plan_headings(plan):
    """按正文顺序列出 plan.json 里的一、二级标题。"""
    out = []
    for ch in plan["chapters"]:
        out.append((1, ch["h1"]))
        for b in ch.get("blocks", []):
            if b.get("t") == "h2":
                out.append((2, b["text"]))
    return out


def _big_blocks(page):
    """页面上字号达到标题级别的文字块，返回 (字号, 去空白后的文字)。"""
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        spans = [span for line in block["lines"] for span in line["spans"]]
        if not spans or max(span["size"] for span in spans) < H2_PT - 0.5:
            continue
        text = squash("".join(span["text"] for span in spans))
        if text:
            yield max(span["size"] for span in spans), text


def pdf_headings(pdf_path, first_heading):
    """找出标题及正文页码（封面与目录不计入页码）。

    first_heading 是正文第一个标题去掉空白后的文字，用来定位正文从哪一页开始，
    这样封面上的大字和“目录”两个字不会被当成标题。
    """
    doc = fitz.open(pdf_path)
    found, body_start = [], None
    for pno in range(doc.page_count):
        for size, text in _big_blocks(doc[pno]):
            level = 1 if size >= H1_PT - 0.5 else 2
            if body_start is None:
                if level == 1 and text == first_heading:
                    body_start = pno
                else:
                    continue
            found.append((level, text, pno - body_start + 1))
    return found


def verify(pdf_path, entries_path):
    """核对 PDF 目录页上实际印出来的页码与页码表逐条一致（防止拿到的是旧 PDF）。"""
    entries = json.loads(Path(entries_path).read_text(encoding="utf-8"))
    first = squash(entries[0]["text"])
    doc = fitz.open(pdf_path)
    printed = []
    for pno in range(1, doc.page_count):
        page = doc[pno]
        if any(size >= H1_PT - 0.5 and text == first for size, text in _big_blocks(page)):
            break
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                m = re.fullmatch(r"(.*?)\.{3,}(\d+)", "".join(s["text"] for s in line["spans"]).strip())
                if m:
                    printed.append((squash(m.group(1)), m.group(2)))
    want = [(squash(e["text"]), e["page"]) for e in entries]
    if printed != want:
        print(f"PDF 目录与页码表不一致：PDF 里 {len(printed)} 条，页码表 {len(want)} 条")
        for i in range(max(len(printed), len(want))):
            a = printed[i] if i < len(printed) else None
            b = want[i] if i < len(want) else None
            if a != b:
                print(f"  第 {i + 1} 条  PDF={a}  页码表={b}")
        sys.exit(2)
    print(f"OK: PDF 目录共 {len(printed)} 条，印出来的页码与页码表逐条一致")


def extract(pdf_path, plan_path, out_path):
    headings = plan_headings(json.loads(Path(plan_path).read_text(encoding="utf-8")))
    expected = [(lvl, squash(text)) for lvl, text in headings]
    found = pdf_headings(pdf_path, expected[0][1])
    if len(found) != len(expected) or any(f[0] != e[0] or f[1] != e[1] for f, e in zip(found, expected)):
        print(f"标题对不上：计划 {len(expected)} 条，PDF 里 {len(found)} 条")
        for i in range(max(len(found), len(expected))):
            e = expected[i] if i < len(expected) else None
            f = found[i][:2] if i < len(found) else None
            if e != f:
                print(f"  第 {i + 1} 条  计划={e}  PDF={f}")
        sys.exit(2)
    entries = [{"level": lvl, "text": text, "page": str(f[2])} for (lvl, text), f in zip(headings, found)]
    Path(out_path).write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK: {len(entries)} 条标题的页码已写入 {Path(out_path).name}，"
          f"最后一个标题在第 {max(int(e['page']) for e in entries)} 页")


# ---------- prepare / fill：改写 docx ----------

def _fix_settings(xml):
    """打开文档时让 Word 询问是否更新域：选“是”，目录页码随之刷新。"""
    text = xml.decode("utf-8")
    if "<w:updateFields/>" in text:
        text = text.replace("<w:updateFields/>", '<w:updateFields w:val="true"/>')
    elif re.search(r'<w:updateFields\s+w:val="false"\s*/>', text):
        text = re.sub(r'<w:updateFields\s+w:val="false"\s*/>', '<w:updateFields w:val="true"/>', text)
    elif "<w:updateFields" not in text:
        text = text.replace("</w:settings>", '<w:updateFields w:val="true"/></w:settings>')
    return text.encode("utf-8")


def _fix_outline_levels(xml):
    """给一至六级标题样式补上大纲级别：Word 更新目录时靠它找标题。"""
    text = xml.decode("utf-8")
    for level in range(1, 7):
        match = re.search(rf'(<w:style[^>]*w:styleId="Heading{level}"[^>]*>)(.*?)(</w:style>)', text, re.S)
        if not match:
            continue
        body = match.group(2)
        if "<w:outlineLvl" in body:
            continue
        mark = f'<w:outlineLvl w:val="{level - 1}"/>'
        if "</w:pPr>" in body:
            body = body.replace("</w:pPr>", mark + "</w:pPr>", 1)  # 大纲级别排在段落属性的最后
        else:
            body += f"<w:pPr>{mark}</w:pPr>"
        text = text[:match.start(2)] + body + text[match.end(2):]
    return text.encode("utf-8")


def word_fixes(files):
    """补齐渲染库没写全、但 Word 需要的几项设置（files 是 docx 各部件的字节）。"""
    files["word/settings.xml"] = _fix_settings(files["word/settings.xml"])
    files["word/styles.xml"] = _fix_outline_levels(files["word/styles.xml"])
    # 封面那一节不需要页码；页脚按引用顺序：目录节用罗马数字，正文节用阿拉伯数字
    files["word/document.xml"] = files["word/document.xml"].replace(b"<w:pgNumType/>", b"")
    footers = sorted((name for name in files if re.fullmatch(r"word/footer\d+\.xml", name)),
                     key=lambda name: int(re.search(r"\d+", name).group()))
    for index, name in enumerate(footers):
        fmt = "ROMAN" if index == 0 else "arabic"
        xml, count = re.subn(r"(<w:instrText[^>]*>)\s*PAGE\s*(</w:instrText>)",
                             rf"\1 PAGE \\* {fmt} \\* MERGEFORMAT \2", files[name].decode("utf-8"))
        files[name] = xml.encode("utf-8")
        print(f"{name}: {count} 处页码改为 {fmt}")


def tidy_document(document_xml):
    """去掉域上的“待更新”标记和封面节里空的页码设置。

    settings 里的“打开时更新域”保留（Word 打开时会询问是否刷新目录）；
    但字段本身不能带 dirty——带了之后 LibreOffice 会丢掉已填的页码去重算，结果留空。
    """
    return document_xml.replace(b' w:dirty="true"', b"").replace(b"<w:pgNumType/>", b"")


def fill_toc_xml(document_xml, entries):
    """给每条目录的 PAGEREF 域补上页码结果。"""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    root = etree.fromstring(document_xml, parser)
    links = [h for h in root.iter(w("hyperlink")) if (h.get(w("anchor")) or "").startswith("_Toc")]
    if len(links) != len(entries):
        sys.exit(f"目录条数对不上：文档里 {len(links)} 条，页码表 {len(entries)} 条")
    for link, entry in zip(links, entries):
        if squash("".join(t.text or "" for t in link.iter(w("t")))) != squash(entry["text"]):
            sys.exit(f"目录文字对不上：文档里“{''.join(t.text or '' for t in link.iter(w('t')))}”，页码表“{entry['text']}”")
        run = next(r for r in link.iter(w("r"))
                   if any("PAGEREF" in (it.text or "") for it in r.iter(w("instrText"))))
        kids = list(run)
        sep = next(i for i, k in enumerate(kids)
                   if k.tag == w("fldChar") and k.get(w("fldCharType")) == "separate")
        end = next(i for i, k in enumerate(kids)
                   if k.tag == w("fldChar") and k.get(w("fldCharType")) == "end")
        if end != sep + 1:
            sys.exit("PAGEREF 域的结构和预期不同（separate 与 end 之间已有内容），未改动")
        result = etree.Element(w("r"))
        etree.SubElement(result, w("t")).text = str(entry["page"])
        tail = etree.Element(w("r"), attrib=dict(run.attrib))
        for kid in kids[end:]:
            run.remove(kid)
            tail.append(kid)
        parent, at = run.getparent(), list(run.getparent()).index(run)
        parent.insert(at + 1, result)
        parent.insert(at + 2, tail)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def rewrite_docx(docx_path, change):
    docx_path = Path(docx_path)
    with zipfile.ZipFile(docx_path) as zf:
        order = zf.namelist()
        files = {name: zf.read(name) for name in order}
    change(files)
    tmp = docx_path.with_name(docx_path.stem + ".tmp.docx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in order:
            zf.writestr(name, files[name])
    tmp.replace(docx_path)


def prepare(docx_path):
    def change(files):
        word_fixes(files)
        files["word/document.xml"] = tidy_document(files["word/document.xml"])

    rewrite_docx(docx_path, change)
    print("已补：打开时更新域、标题大纲级别、页脚页码格式；已去掉字段上的待更新标记")


def fill(docx_path, entries_path):
    entries = json.loads(Path(entries_path).read_text(encoding="utf-8"))
    # 先在内存里校验并改写，对不上就不碰文件
    with zipfile.ZipFile(docx_path) as zf:
        new_xml = fill_toc_xml(tidy_document(zf.read("word/document.xml")), entries)

    def apply(files):
        word_fixes(files)
        files["word/document.xml"] = new_xml

    rewrite_docx(docx_path, apply)
    print(f"已把 {len(entries)} 条目录的页码写入 {Path(docx_path).name}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "extract":
        extract(*sys.argv[2:5])
    elif mode == "prepare":
        prepare(*sys.argv[2:3])
    elif mode == "fill":
        fill(*sys.argv[2:4])
    elif mode == "verify":
        verify(*sys.argv[2:4])
    else:
        sys.exit(__doc__)
