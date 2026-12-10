"""Render a PDF into contact sheets and selected full pages for visual review.

Usage: python render_check.py <pdf> <outdir> [page,page,...]
Read-only on the PDF; writes PNGs into <outdir>.
"""
import sys
from pathlib import Path

import fitz  # PyMuPDF


def main():
    src, outdir = sys.argv[1], Path(sys.argv[2])
    full = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[3] else []
    outdir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(src)
    print("pages:", doc.page_count)
    for i, page in enumerate(doc):
        text = page.get_text().strip()
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        head = " / ".join(lines[:2])[:70]
        imgs = len(page.get_images(full=True))
        print(f"p{i + 1:02d} chars={len(text):5d} imgs={imgs} "
              f"size={page.rect.width:.0f}x{page.rect.height:.0f} | {head}")

    # Contact sheets: 3 x 3 pages each, same page size as the source.
    cols, rows, gap = 3, 3, 14
    per = cols * rows
    pw, ph = doc[0].rect.width, doc[0].rect.height
    for s in range(0, doc.page_count, per):
        sheet = fitz.open()
        w = cols * pw + (cols + 1) * gap
        h = rows * ph + (rows + 1) * gap
        page = sheet.new_page(width=w, height=h)
        page.draw_rect(page.rect, color=None, fill=(0.55, 0.55, 0.58))
        for j in range(per):
            k = s + j
            if k >= doc.page_count:
                break
            x = gap + (j % cols) * (pw + gap)
            y = gap + (j // cols) * (ph + gap)
            page.show_pdf_page(fitz.Rect(x, y, x + pw, y + ph), doc, k)
        out = outdir / f"sheet_{s // per + 1:02d}_p{s + 1:02d}-{min(s + per, doc.page_count):02d}.png"
        page.get_pixmap(dpi=110).save(out)
        sheet.close()
        print("sheet:", out.name)

    for n in full:
        out = outdir / f"page_{n:02d}.png"
        doc[n - 1].get_pixmap(dpi=150).save(out)
        print("page:", out.name)


if __name__ == "__main__":
    main()
