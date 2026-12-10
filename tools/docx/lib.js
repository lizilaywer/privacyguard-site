/* 网站设计计划书渲染器 —— 内容与样式分离（内容在 JSON，规避引号转义）
   由 OPC 文档渲染器派生：保留已验证的封面配方 R1 / R4 与三节页码架构，
   新增插图块（image）、草稿标注块（draft）、等宽块（pre）与网站同款配色 PG-1。 */
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, Header, Footer, ImageRun,
  AlignmentType, HeadingLevel, PageNumber, BorderStyle, WidthType, ShadingType,
  TableLayoutType, SectionType, NumberFormat, TableOfContents, PageBreak, VerticalAlign,
} = require("docx");
const fs = require("fs");
const path = require("path");

// 项目根目录：由 renderDoc 按 plan.json 的位置推算（docs/internal/plan.json 的上两级）
let PROJECT_ROOT = ".";

const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { top: NB, bottom: NB, left: NB, right: NB, insideHorizontal: NB, insideVertical: NB };

const palettes = {
  "PG-1": {
    bg: "14171C", accent: "2563EB",
    cover: { titleColor: "FFFFFF", subtitleColor: "B0B8C0", metaColor: "90989F", footerColor: "687078", labelColor: "7EB0FF" },
    table: { headerBg: "2563EB", headerText: "FFFFFF", accentLine: "2563EB", innerLine: "D8DEE6", surface: "EEF3FF" },
    primary: "15181D", body: "262626", secondary: "5A616C",
  },
  "CM-2": {
    bg: "FEFEFE", accent: "1284BA",
    cover: { titleColor: "1284BA", subtitleColor: "606060", metaColor: "707070", footerColor: "A0A0A0" },
    table: { headerBg: "1284BA", headerText: "FFFFFF", accentLine: "1284BA", innerLine: "D8E4EC", surface: "EDF4F9" },
    primary: "16425B", body: "262626", secondary: "6A7A86",
  },
};

/* ---------- 封面标题排版（design-system 标准实现，保持原样） ---------- */
function splitTitleLines(title, charsPerLine) {
  if (title.length <= charsPerLine) return [title];
  const breakAfter = new Set([..."\uff0c\u3002\u3001\uff1b\uff1a\uff01\uff1f", ..."\u7684\u4e0e\u548c\u53ca\u4e4b\u5728\u4e8e\u4e3a", ..."-_\u2014\u2013\u00b7/", ..." \t"]);
  const lines = [];
  let remaining = title;
  while (remaining.length > charsPerLine) {
    let breakAt = -1;
    for (let i = charsPerLine; i >= Math.floor(charsPerLine * 0.6); i--) {
      if (i < remaining.length && breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
    }
    if (breakAt === -1) {
      const limit = Math.min(remaining.length, Math.ceil(charsPerLine * 1.3));
      for (let i = charsPerLine + 1; i < limit; i++) {
        if (breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
      }
    }
    if (breakAt === -1) {
      breakAt = charsPerLine;
      const prevChar = remaining[breakAt - 1], nextChar = remaining[breakAt];
      if (prevChar && nextChar && !breakAfter.has(prevChar) && !breakAfter.has(nextChar) &&
          /[\u4e00-\u9fff]/.test(prevChar) && /[\u4e00-\u9fff]/.test(nextChar)) breakAt -= 1;
    }
    lines.push(remaining.slice(0, breakAt).trim());
    remaining = remaining.slice(breakAt).trim();
  }
  if (remaining) lines.push(remaining);
  if (lines.length > 1 && lines[lines.length - 1].length <= 2) {
    const last = lines.pop();
    lines[lines.length - 1] += last;
  }
  return lines;
}

function calcTitleLayout(title, maxWidthTwips, preferredPt = 40, minPt = 24) {
  const charWidth = (pt) => pt * 20;
  const charsPerLine = (pt) => Math.floor(maxWidthTwips / charWidth(pt));
  let titlePt = preferredPt, lines;
  while (titlePt >= minPt) {
    const cpl = charsPerLine(titlePt);
    if (cpl < 2) { titlePt -= 2; continue; }
    lines = splitTitleLines(title, cpl);
    if (lines.length <= 3) break;
    titlePt -= 2;
  }
  if (!lines || lines.length > 3) {
    lines = splitTitleLines(title, charsPerLine(minPt));
    titlePt = minPt;
  }
  return { titlePt, titleLines: lines };
}

function calcCoverSpacing(params) {
  const { titleLineCount = 1, titlePt = 36, hasSubtitle = false, hasEnglishLabel = false,
          metaLineCount = 0, fixedHeight = 800, pageHeight = 16838 } = params;
  const SAFETY = 1200;
  const usableHeight = pageHeight - SAFETY;
  const titleHeight = titleLineCount * (titlePt * 23 + 200);
  const subtitleHeight = hasSubtitle ? (12 * 23 + 600) : 0;
  const englishLabelHeight = hasEnglishLabel ? (9 * 23 + 600) : 0;
  const metaHeight = metaLineCount * (10 * 23 + 100);
  const implicitParaHeight = 3 * 300;
  const contentHeight = titleHeight + subtitleHeight + englishLabelHeight + metaHeight + fixedHeight + implicitParaHeight;
  const safeRemaining = Math.max(usableHeight - contentHeight, 400);
  const FOOTER_MIN = 800;
  const rawTop = Math.floor(safeRemaining * 0.45);
  const rawBottom = Math.floor(safeRemaining * 0.45);
  const bottomSpacing = Math.max(rawBottom, FOOTER_MIN);
  const topSpacing = Math.max(rawTop - Math.max(0, FOOTER_MIN - rawBottom), 400);
  return { topSpacing, midSpacing: Math.max(safeRemaining - topSpacing - bottomSpacing, 0), bottomSpacing };
}

const emptyPara = () => new Paragraph({ children: [] });

/* ---------- 封面配方 R4（顶部色块） ---------- */
function buildCoverR4(config, P) {
  const padL = 1200, padR = 800;
  const availableWidth = 11906 - padL - padR;
  const { titlePt, titleLines } = calcTitleLayout(config.title, availableWidth, 40, 26);
  const titleSize = titlePt * 2;
  const titleBlockHeight = titleLines.length * (titlePt * 23 + 200);
  const englishLabelH = config.englishLabel ? (9 * 23 + 500) : 0;
  const subtitleH = config.subtitle ? (12 * 23 + 200) : 0;
  const upperContentH = englishLabelH + titleBlockHeight + subtitleH;
  const UPPER_MIN = 7500;
  const UPPER_H = Math.max(UPPER_MIN, upperContentH + 1500 + 800);
  const DIVIDER_H = 60;
  const spacerIntrinsic = 280;
  const topSpacing = Math.max(UPPER_H - upperContentH - spacerIntrinsic - 800, 400);

  const upperBlock = new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    borders: allNoBorders,
    rows: [new TableRow({
      height: { value: UPPER_H, rule: "exact" },
      children: [new TableCell({
        shading: { type: ShadingType.CLEAR, fill: P.bg }, borders: noBorders,
        verticalAlign: VerticalAlign.TOP,
        margins: { left: padL, right: padR },
        children: [
          new Paragraph({ spacing: { before: topSpacing } }),
          config.englishLabel ? new Paragraph({
            spacing: { after: 500 },
            children: [new TextRun({ text: config.englishLabel.split("").join(" "), size: 18, color: P.cover.labelColor || P.accent,
              font: { ascii: "Calibri", eastAsia: "SimHei" }, characterSpacing: 60 })],
          }) : null,
          ...titleLines.map((line, i) => new Paragraph({
            spacing: { after: i < titleLines.length - 1 ? 100 : 200, line: Math.ceil(titlePt * 23), lineRule: "atLeast" },
            children: [new TextRun({ text: line, size: titleSize, bold: true,
              color: P.cover.titleColor, font: { eastAsia: "SimHei", ascii: "Arial" } })],
          })),
          config.subtitle ? new Paragraph({
            spacing: { after: 100 },
            children: [new TextRun({ text: config.subtitle, size: 24, color: P.cover.subtitleColor,
              font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })],
          }) : null,
        ].filter(Boolean),
      })],
    })],
  });

  const divider = new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    borders: allNoBorders,
    rows: [new TableRow({
      height: { value: DIVIDER_H, rule: "exact" },
      children: [new TableCell({ borders: noBorders, shading: { type: ShadingType.CLEAR, fill: P.accent }, children: [emptyPara()] })],
    })],
  });

  const lowerContent = [
    new Paragraph({ spacing: { before: 800 } }),
    ...(config.metaLines || []).map(line => new Paragraph({
      indent: { left: padL }, spacing: { after: 100 },
      children: [new TextRun({ text: line, size: 28, color: P.cover.metaColor === "FFFFFF" ? "4A5568" : P.cover.metaColor,
        font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })],
    })),
    new Paragraph({ spacing: { before: 2000 } }),
    new Paragraph({
      indent: { left: padL },
      children: [
        new TextRun({ text: config.footerLeft || "", size: 22, color: "909090", font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } }),
        new TextRun({ text: "          " }),
        new TextRun({ text: config.footerRight || "", size: 22, color: "909090", font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } }),
      ],
    }),
  ];

  return [new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    borders: allNoBorders,
    rows: [new TableRow({
      height: { value: 16838, rule: "exact" },
      children: [new TableCell({
        shading: { type: ShadingType.CLEAR, fill: "FFFFFF" }, borders: noBorders,
        verticalAlign: VerticalAlign.TOP,
        children: [upperBlock, divider, ...lowerContent],
      })],
    })],
  })];
}

/* ---------- 正文构件 ---------- */
const FONT = { eastAsia: "Microsoft YaHei", ascii: "Calibri" };

function heading(text, level, P, breakBefore) {
  const map = { 1: HeadingLevel.HEADING_1, 2: HeadingLevel.HEADING_2, 3: HeadingLevel.HEADING_3 };
  const sizeMap = { 1: 32, 2: 28, 3: 24 };
  return new Paragraph({
    heading: map[level],
    pageBreakBefore: !!breakBefore,
    keepNext: true,  // 标题不单独留在页尾，跟着后面的正文或插图走
    spacing: { before: level === 1 ? 400 : level === 2 ? 280 : 220, after: level === 1 ? 180 : 120 },
    children: [new TextRun({ text, bold: true, size: sizeMap[level], color: P.primary,
      font: { eastAsia: "SimHei", ascii: "Calibri" } })],
  });
}

function body(text, P, opts = {}) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    indent: { firstLine: opts.noIndent ? 0 : 420 },
    spacing: { line: 312, after: opts.after != null ? opts.after : 60 },
    children: [new TextRun({ text, size: 24, color: P.body, bold: !!opts.bold, font: FONT })],
  });
}

function bullet(text, P) {
  return new Paragraph({
    bullet: { level: 0 },
    alignment: AlignmentType.JUSTIFIED,
    spacing: { line: 312, after: 40 },
    children: [new TextRun({ text, size: 24, color: P.body, font: FONT })],
  });
}

function callout(text, P) {
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    indent: { left: 360, right: 240 },
    keepLines: true,  // 整块不断页
    spacing: { line: 312, before: 140, after: 140 },
    border: { left: { style: BorderStyle.SINGLE, size: 14, color: P.table.accentLine, space: 14 } },
    shading: { type: ShadingType.CLEAR, fill: P.table.surface },
    children: [new TextRun({ text, size: 24, bold: true, color: P.primary, font: FONT })],
  });
}

/* 草稿标注：提醒这部分文案需要作者本人确认或改写 */
function draft(text, P) {
  const dash = { style: BorderStyle.DASHED, size: 8, color: "C9372C", space: 8 };
  return new Paragraph({
    alignment: AlignmentType.JUSTIFIED,
    indent: { left: 240, right: 240 },
    keepLines: true,  // 整块不断页
    spacing: { line: 312, before: 120, after: 160 },
    border: { top: dash, bottom: dash, left: dash, right: dash },
    shading: { type: ShadingType.CLEAR, fill: "FBECEA" },
    children: [new TextRun({ text, size: 22, color: "7A2A22", font: FONT })],
  });
}

function caption(text, P) {
  return new Paragraph({
    keepNext: true,
    spacing: { before: 160, after: 80 },
    children: [new TextRun({ text, bold: true, size: 22, color: P.secondary, font: FONT })],
  });
}

/* 插图：按原图宽高比缩放到目标宽度（不写死高），下方居中放图注。
   插图路径相对于项目根目录来写（如 preview/slices/xxx.png），换电脑不用改。 */
function imageBlock(spec, P) {
  const target = spec.width || 560;
  const scale = Math.min(1, target / spec.w);
  const width = Math.round(spec.w * scale);
  const height = Math.round(spec.h * scale);
  const out = [new Paragraph({
    alignment: AlignmentType.CENTER,
    keepNext: !!spec.caption,
    spacing: { before: 160, after: 60 },
    children: [new ImageRun({
      type: "png",
      data: fs.readFileSync(path.isAbsolute(spec.src) ? spec.src : path.join(PROJECT_ROOT, spec.src)),
      transformation: { width, height },
    })],
  })];
  if (spec.caption) {
    out.push(new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
      children: [new TextRun({ text: spec.caption, size: 20, color: P.secondary, font: FONT })],
    }));
  }
  return out;
}

/* 等宽块：逐行输出，用于目录结构、命令 */
function preBlock(spec, P) {
  return (spec.lines || []).map((line, i, all) => new Paragraph({
    alignment: AlignmentType.LEFT,
    indent: { left: 360, right: 240 },
    keepLines: true, keepNext: i < all.length - 1,  // 整块不断页
    spacing: { line: 276, after: 0 },
    shading: { type: ShadingType.CLEAR, fill: "F3F4F6" },
    children: [new TextRun({ text: line || " ", size: 19, color: "1F2937", font: { ascii: "Consolas", eastAsia: "Microsoft YaHei" } })],
  })).concat([new Paragraph({ spacing: { after: 120 }, children: [] })]);
}

function bizTable(spec, P) {
  const t = P.table;
  const headerRow = new TableRow({
    tableHeader: true, cantSplit: true,
    children: (spec.header || []).map(cellText => new TableCell({
      shading: { type: ShadingType.CLEAR, fill: t.headerBg },
      margins: { top: 70, bottom: 70, left: 120, right: 120 },
      verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({
        keepNext: true,  // 表头始终跟第一行数据同页
        spacing: { line: 276 },
        children: [new TextRun({ text: String(cellText), bold: true, size: 21, color: t.headerText, font: FONT })],
      })],
    })),
  });
  // 短表（不超过 7 行）整张不跨页；长表至少让表头带着前三行、末尾两行不拆开
  const keepTogether = (spec.rows || []).length <= 7;
  const rows = spec.rows || [];
  const keepWithNext = (ri) => keepTogether || (ri < rows.length - 1 && (ri < 2 || ri >= rows.length - 2));
  const dataRows = rows.map((row, ri) => new TableRow({
    cantSplit: true,
    children: row.map(cellText => new TableCell({
      shading: { type: ShadingType.CLEAR, fill: ri % 2 === 0 ? "FFFFFF" : t.surface },
      margins: { top: 60, bottom: 60, left: 120, right: 120 },
      verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({
        keepNext: keepWithNext(ri),
        spacing: { line: 276 },
        children: [new TextRun({ text: String(cellText), size: 21, color: P.body, font: FONT })],
      })],
    })),
  }));
  return new Table({
    width: { size: 100, type: WidthType.PERCENTAGE },
    layout: TableLayoutType.FIXED,
    columnWidths: spec.widths,
    borders: {
      top: { style: BorderStyle.SINGLE, size: 6, color: t.accentLine },
      bottom: { style: BorderStyle.SINGLE, size: 6, color: t.accentLine },
      left: NB, right: NB,
      insideHorizontal: { style: BorderStyle.SINGLE, size: 2, color: t.innerLine },
      insideVertical: NB,
    },
    rows: [headerRow, ...dataRows],
  });
}

/* ---------- 块渲染 ---------- */
function renderBlocks(blocks, P) {
  const out = [];
  for (const b of blocks) {
    if (b.t === "h2") out.push(heading(b.text, 2, P));
    else if (b.t === "h3") out.push(heading(b.text, 3, P));
    else if (b.t === "p") out.push(body(b.text, P, b.opts || {}));
    else if (b.t === "bullet") for (const item of b.items) out.push(bullet(item, P));
    else if (b.t === "callout") out.push(callout(b.text, P));
    else if (b.t === "draft") out.push(draft(b.text, P));
    else if (b.t === "caption") out.push(caption(b.text, P));
    else if (b.t === "image") out.push(...imageBlock(b, P));
    else if (b.t === "pre") out.push(...preBlock(b, P));
    else if (b.t === "table") {
      if (b.caption) out.push(caption(b.caption, P));
      out.push(bizTable(b, P));
      out.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
    } else if (b.t === "spacer") {
      out.push(new Paragraph({ spacing: { before: b.h || 120 }, children: [] }));
    }
  }
  return out;
}

/* ---------- 文档组装（三节：封面 / 目录 / 正文） ---------- */
function pageNumFooter() {
  return new Footer({
    children: [new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "888888", font: { ascii: "Calibri" } })],
    })],
  });
}

function docHeader(text, P) {
  return new Header({
    children: [new Paragraph({
      alignment: AlignmentType.RIGHT,
      border: { bottom: { style: BorderStyle.SINGLE, size: 2, color: P.table.innerLine, space: 4 } },
      children: [new TextRun({ text, size: 16, color: "999999", font: FONT })],
    })],
  });
}

async function renderDoc(jsonPath, outPath) {
  const cfg = JSON.parse(fs.readFileSync(jsonPath, "utf-8"));
  PROJECT_ROOT = path.resolve(path.dirname(path.resolve(jsonPath)), "..", "..");
  const P = palettes[cfg.palette];
  const pgSize = { width: 11906, height: 16838 };
  const pgMargin = { top: 1440, bottom: 1440, left: 1701, right: 1417 };

  const coverChildren = buildCoverR4(cfg.cover, P);

  const frontChildren = [
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { before: 480, after: 360 },
      children: [new TextRun({ text: "\u76ee  \u5f55", bold: true, size: 32, font: { eastAsia: "SimHei", ascii: "Times New Roman" } })],
    }),
    new TableOfContents("Table of Contents", { hyperlink: true, headingStyleRange: "1-2" }),
    new Paragraph({
      spacing: { before: 200 },
      children: [new TextRun({
        text: "说明：目录页码已按本文件的排版填好。若在 Word 中改动了正文，右键点击目录，选择“更新域”即可刷新。",
        italics: true, size: 18, color: "888888", font: { ascii: "Calibri" } })],
    }),
  ];

  const bodyChildren = [];
  cfg.chapters.forEach((ch) => {
    bodyChildren.push(heading(ch.h1, 1, P, ch.pageBreakBefore === true));
    bodyChildren.push(...renderBlocks(ch.blocks || [], P));
  });

  const doc = new Document({
    creator: cfg.author || "PrivacyGuard",
    title: cfg.docTitle,
    styles: {
      default: {
        document: {
          run: { font: { ascii: "Calibri", eastAsia: "Microsoft YaHei" }, size: 24, color: P.body },
          paragraph: { spacing: { line: 312 } },
        },
        heading1: { run: { font: { ascii: "Calibri", eastAsia: "SimHei" }, size: 32, bold: true, color: P.primary } },
        heading2: { run: { font: { ascii: "Calibri", eastAsia: "SimHei" }, size: 28, bold: true, color: P.primary } },
        heading3: { run: { font: { ascii: "Calibri", eastAsia: "SimHei" }, size: 24, bold: true, color: P.primary } },
      },
    },
    sections: [
      { properties: { page: { size: pgSize, margin: { top: 0, bottom: 0, left: 0, right: 0 } } }, children: coverChildren },
      { properties: {
          type: SectionType.NEXT_PAGE,
          page: { size: pgSize, margin: pgMargin, pageNumbers: { start: 1, formatType: NumberFormat.UPPER_ROMAN } },
        },
        headers: { default: docHeader(cfg.headerText, P) },
        footers: { default: pageNumFooter() },
        children: frontChildren },
      { properties: {
          type: SectionType.NEXT_PAGE,
          page: { size: pgSize, margin: pgMargin, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } },
        },
        headers: { default: docHeader(cfg.headerText, P) },
        footers: { default: pageNumFooter() },
        children: bodyChildren },
    ],
  });

  const buf = await Packer.toBuffer(doc);
  fs.writeFileSync(outPath, buf);
  console.log("[OK]", outPath, buf.length, "bytes");
}

module.exports = { renderDoc };

if (require.main === module) {
  const [,, jsonPath, outPath] = process.argv;
  renderDoc(jsonPath, outPath).catch(e => { console.error(e); process.exit(1); });
}
