"""驱动 PrivacyGuard（源码运行，v40.3.7）拍摄网站用截图。

- 不读取、不改写用户的 config.json：配置路径在导入 main 之前指向沙箱。
- APPDATA / LOCALAPPDATA / TEMP 也指向沙箱，会话草稿与缓存不落到用户目录。
- 所有演示文档均为脚本生成的虚构样例（make_samples.py）。
- 画框、提取、截去都用合成的鼠标事件在画布上真实拖拽（QApplication.sendEvent），
  与人手操作走同一条 mousePress / mouseMove / mouseRelease 路径；弹窗按脚本填写后确认。
- 不触发「取色遮罩」：该功能会对整个屏幕截图，不符合「只渲染软件自身窗口」的约定。
- 与 main.py 的导入顺序一致：fitz / cv2 先于 Qt 入场，否则 onnxruntime 会撞上
  PyQt6 自带的旧 msvcp140 而初始化失败（打包版已剔除旧运行库，不受影响）。

运行（在项目根目录；PrivacyGuard 源码仓库的位置写在 tools/local.env）：
    <PrivacyGuard 虚拟环境里的 python> -B -u tools/capture_ui.py [步骤名 ...]
"""
import json
import os
import re
import shutil
import sys
import time
import traceback
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from paths import privacyguard_repo

ROOT = Path(__file__).resolve().parents[1]
# PrivacyGuard 源码仓库：位置写在 tools/local.env，每台电脑各配一次（见 paths.py）
REPO = privacyguard_repo()
CAPTURE = ROOT / "capture"
OUT = CAPTURE / "raw"
EXPORT = CAPTURE / "export"
SANDBOX = CAPTURE / "_sandbox"


def scrub(text):
    """manifest.json 会进公开仓库：把本机的用户目录、源码仓库路径换成占位符。

    日志里常出现“文件已保存至 C:\\Users\\…”这样的文字；JSON 转义后反斜杠会变成两个，
    嵌在日志文字里的路径会变成四个，所以三种写法都替换。
    """
    for folder in (REPO, Path.home()):
        for raw in {str(folder), folder.as_posix()}:
            for count in (1, 2, 4):
                text = text.replace(raw.replace("\\", "\\" * count), "<本机路径>")
    return text

for folder in (OUT, EXPORT, SANDBOX / "roaming", SANDBOX / "local", SANDBOX / "temp"):
    folder.mkdir(parents=True, exist_ok=True)
# 清掉上一轮留在沙箱里的会话草稿：再次打开同一份样例时，软件会询问是否恢复进度
for stale in (SANDBOX / "roaming" / "PrivacyGuard").glob("sessions*"):
    shutil.rmtree(stale, ignore_errors=True)
os.environ["APPDATA"] = str(SANDBOX / "roaming")
os.environ["LOCALAPPDATA"] = str(SANDBOX / "local")
os.environ["TEMP"] = os.environ["TMP"] = str(SANDBOX / "temp")
os.chdir(REPO)
sys.path.insert(0, str(REPO))

import privacyguard.utils.app_paths as app_paths  # noqa: E402

app_paths.default_config_path = lambda: str(SANDBOX / "config.json")

import fitz  # noqa: E402
import cv2  # noqa: E402

from PyQt6.QtCore import QEvent, QEventLoop, QPoint, QPointF, QTimer, Qt  # noqa: E402
from PyQt6.QtGui import QMouseEvent, QFont, QIcon  # noqa: E402
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox  # noqa: E402

QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
app = QApplication(["PrivacyGuard-capture"])
font = QFont()
font.setFamilies(["Segoe UI Variable", "Segoe UI", "Microsoft YaHei UI", "Microsoft YaHei", "Arial"])
font.setPointSize(10)
app.setFont(font)
app.setWindowIcon(QIcon(str(REPO / "assets" / "logo" / "export" / "256" / "logo_default_256.png")))

import main as M  # noqa: E402
from privacyguard import __version__  # noqa: E402
from privacyguard.ui.dialogs.manual_region_dialog import ManualRegionRedactDialog  # noqa: E402

SAMPLES = CAPTURE / "samples"
PDF_SAMPLE = str(SAMPLES / "民事起诉状（虚构演示）.pdf")
DOSSIER = str(SAMPLES / "刑事卷宗节选（虚构演示）.pdf")
DOCX_SAMPLE = str(SAMPLES / "房屋租赁合同（虚构演示）.docx")
PDF_HIDDEN = str(SAMPLES / "民事起诉状_含隐藏附件（虚构演示）.pdf")
TEXT_RULES = ["身份证号", "手机号码", "出生年月", "住址", "电子邮箱", "银行卡号", "统一社会信用代码", "固定电话"]
# 画框演示：框住的文字 → 替换成什么（与法律文书惯例一致，保留身份角色）
BOX_TARGETS = [("张伟华", "张某"), ("云麓家居广场", "某某家居广场")]
# 三分对比用这两处（都在第 2 页签署页，名字在行尾）。
# 说明：v40.3.7 导出时，PyMuPDF 删除的是“字形框与遮罩矩形相交”的字符；字体经
# doc.subset_fonts() 处理过的 PDF，汉字字形框宽度为 0，紧贴遮罩右边的字符会被一并删掉
# （规则扫描与全文遮罩都会触发）。样例已改用 fontTools 预裁字体（make_subset_fonts.py），
# 导出件由 export_to 逐字核对：只删该删的，相邻字符原样保留。
TRI_PAIRS = [("张伟华", "张某"), ("李国强", "李某乙")]
TRI_PAGES = (1, 1)  # 两处都在第 2 页（合同签署页）
NAMES = ["张伟华", "李明远", "李国强", "周建峰"]
NAME_REPLACE = {"李明远": "李某甲", "李国强": "李某乙", "周建峰": "周某"}
ORGS = ["合肥云麓营造建筑工程有限公司", "云麓家居广场"]
EXTRA = [("合肥云麓营造建筑工程有限公司", "某某建筑工程有限公司"), ("云麓家居广场", "某某家居广场")]
# “住址”规则遮到“号”为止，其后的楼层、房号盖不到；用「全文遮罩」补上（真实可用的操作）
ADDRESS_TAIL = [("云麓中心18层", "")]
# 第 2 页手写签名的位置（PDF 点坐标）：自动检测不到，拍摄时用「手动框选 → 纯遮罩」补上
SIGNATURE_BOX = (426, 712, 528, 757)
# 导出后必须消失的串：直接取样例清单，避免与生成器脱节（卡号、证件号带校验位）
with open(SAMPLES / "fictional_entities.json", encoding="utf-8") as _handle:
    _ENTITIES = json.load(_handle)
SECRETS = tuple(token for group in ("身份证号", "银行卡号", "统一社会信用代码", "电话") for token in _ENTITIES[group]) + (
    "zhoujianfeng@example.com", "zhangweihua@example.com",
    "wangjianguo@example.com", "zhaoxiaoting@example.com")
# 对比页两页的导出件（首页「01 · 眼见为实」）：导出后必须消失的串、这一轮用「全文遮罩」处理过的词。
# 黑、白、自选三种遮罩颜色各导出一份，共用这一套核对口径
PAGE_EXPORTS = {
    "after-text": (SECRETS + tuple(NAMES), tuple(NAMES) + tuple(term for term, _ in EXTRA + ADDRESS_TAIL)),
    "after-seal": (SECRETS + tuple(NAMES) + tuple(ORGS),
                   tuple(NAMES) + tuple(term for term, _ in EXTRA + ADDRESS_TAIL)),
}
# 「取色遮罩」色板里的「深蓝」：自选颜色的截图和导出件都用它（与 build_assets.py、页面上的色块一致）
CUSTOM_COLOR = "#14285a"
PREFER = ("仍然导出", "继续导出", "仍然保存", "确认导出", "继续", "确定", "保存", "OK", "是")
MANIFEST = {"version": __version__, "shots": [], "dialogs": [], "modal_log": [], "notes": [], "facts": {}}
PROTECTED = []
GUARD = None
window = None
BUTTON = QMessageBox.StandardButton


def note(message):
    print("[capture]", message, flush=True)
    MANIFEST["notes"].append(message)


def pump(seconds=0.5):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        time.sleep(0.02)


def logged(kind, answer):
    def handler(_parent, title, text, *_args, **_kwargs):
        MANIFEST["dialogs"].append(f"{kind}: {title!r} {str(text)[:120]!r}")
        return answer
    return handler


def smart_exec(box, *_args, **_kwargs):
    """带自定义按钮的 QMessageBox：按按钮文字选择「继续导出」类应答，并留痕。"""
    buttons = list(box.buttons())
    labels = [button.text() for button in buttons]
    MANIFEST["dialogs"].append(f"exec: {box.windowTitle()!r} buttons={labels} text={box.text()[:110]!r}")
    chosen = None
    for want in PREFER:
        chosen = next((button for button in buttons if want in button.text()), None)
        if chosen is not None:
            break
    if chosen is None and buttons:
        chosen = buttons[-1]
    if chosen is not None:
        chosen.click()
        pump(0.1)
    return 1 if chosen is not None else 0


def quiet(stack):
    """所有 QMessageBox 静态弹窗自动应答并留痕，避免流程被弹窗卡住。"""
    stack.enter_context(patch.object(QMessageBox, "information", logged("information", BUTTON.Ok)))
    stack.enter_context(patch.object(QMessageBox, "warning", logged("warning", BUTTON.Yes)))
    stack.enter_context(patch.object(QMessageBox, "critical", logged("critical", BUTTON.Ok)))
    stack.enter_context(patch.object(QMessageBox, "question", logged("question", BUTTON.Yes)))
    stack.enter_context(patch.object(QMessageBox, "exec", smart_exec))


def close_modals():
    for widget in app.topLevelWidgets():
        if widget in PROTECTED or widget is window:
            continue
        try:
            if widget.isVisible() and widget.isModal():
                MANIFEST["modal_log"].append(f"auto-closed: {type(widget).__name__} {widget.windowTitle()!r}")
                widget.close()
        except RuntimeError:
            pass


def save_grab(pixmap, name, method):
    path = OUT / f"{name}.png"
    pixmap.save(str(path), "PNG")
    MANIFEST["shots"].append({"name": name, "method": method, "w": pixmap.width(), "h": pixmap.height()})
    note(f"grab {name}: {pixmap.width()}x{pixmap.height()}")
    return path


def render_grab(name):
    """QWidget::grab —— 只渲染软件自己的窗口内容。

    不使用屏幕抓取：窗口若被其他程序遮挡，会把别人的窗口内容拍进来。
    """
    pump(1.2)
    return save_grab(window.grab(), name, "widget.grab")


def dialog_grab(name, dialog):
    PROTECTED.append(dialog)
    try:
        dialog.show()
        pump(1.5)
        save_grab(dialog.grab(), name, "dialog.grab")
        note(f"dialog {name}: {dialog.windowTitle()!r}")
        dialog.close()
        pump(0.4)
    finally:
        PROTECTED.remove(dialog)


def wait_scan(label, start, timeout=90):
    from privacyguard.ocr.rapidocr import RapidOCREngine
    errors = []
    loop = QEventLoop()
    poll, deadline = QTimer(), QTimer()
    poll.timeout.connect(lambda: loop.quit() if errors or window.active_worker is None else None)
    deadline.setSingleShot(True)
    deadline.timeout.connect(loop.quit)
    started = time.time()
    with patch.object(sys, "excepthook", side_effect=lambda _kind, error, _trace: errors.append(error)):
        start()
        if window.active_worker is None and not errors:
            raise AssertionError(f"{label}: no worker started")
        poll.start(20)
        deadline.start(timeout * 1000)
        try:
            loop.exec()
        finally:
            poll.stop()
            deadline.stop()
    if errors:
        raise AssertionError(f"{label}: {type(errors[0]).__name__}: {errors[0]}")
    if window.active_worker is not None:
        raise AssertionError(f"{label}: scan did not finish in {timeout}s")
    note(f"{label}: finished in {time.time() - started:.1f}s")
    if RapidOCREngine._shared_last_error:
        raise AssertionError(f"{label}: OCR engine error >>> {str(RapidOCREngine._shared_last_error)[-600:]}")


def wait_worker(label, timeout=120):
    """等待已经启动的后台任务（画框确认后由界面自行启动的全文查找）结束。"""
    errors = []
    deadline = time.time() + timeout
    with patch.object(sys, "excepthook", side_effect=lambda _kind, error, _trace: errors.append(error)):
        while window.active_worker is not None and time.time() < deadline:
            app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
            time.sleep(0.02)
        pump(1.0)
    if errors:
        raise AssertionError(f"{label}: {type(errors[0]).__name__}: {errors[0]}")
    if window.active_worker is not None:
        raise AssertionError(f"{label}: did not finish in {timeout}s")


# === 真实拖拽：合成鼠标事件直接投递给画布控件 ===

def drag(canvas, start, end, steps=10, mid=None):
    def event(kind, point, button, buttons):
        return QMouseEvent(kind, QPointF(point), QPointF(canvas.mapToGlobal(point.toPoint())),
                           button, buttons, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(canvas, event(QEvent.Type.MouseButtonPress, start,
                                         Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton))
    pump(0.05)
    for index in range(1, steps + 1):
        ratio = index / steps
        point = QPointF(start.x() + (end.x() - start.x()) * ratio, start.y() + (end.y() - start.y()) * ratio)
        QApplication.sendEvent(canvas, event(QEvent.Type.MouseMove, point,
                                             Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton))
        pump(0.04)
    if mid is not None:
        mid()
    QApplication.sendEvent(canvas, event(QEvent.Type.MouseButtonRelease, end,
                                         Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton))
    pump(0.3)


def center_on(canvas, point):
    """滚动视图，让画布上的某一点落在可视区中央（仅影响取景，不影响事件投递）。"""
    pump(0.4)
    viewport = window.scroll.viewport()
    origin = canvas.mapTo(viewport, QPoint(0, 0))
    for bar, delta in ((window.scroll.verticalScrollBar(), origin.y() + point.y() - viewport.height() / 2),
                       (window.scroll.horizontalScrollBar(), origin.x() + point.x() - viewport.width() / 2)):
        bar.setValue(max(0, min(bar.maximum(), bar.value() + int(delta))))
    pump(0.8)


def go_to(page_index):
    window.current_page = page_index
    window.render_view()
    window.scroll.verticalScrollBar().setValue(0)
    pump(1.5)


def term_rect(page_index, term, occurrence=0, inset=0.8):
    """目标文字在页面上的矩形（PDF 点坐标）；左右各收进一点，避免带进相邻的标点。"""
    hits = window.doc[page_index].search_for(term)
    if len(hits) <= occurrence:
        raise AssertionError(f"{term!r} not found on page {page_index + 1}")
    hit = hits[occurrence]
    return fitz.Rect(hit.x0 + inset, hit.y0 - 2.5, hit.x1 - inset, hit.y1 + 2.5)


def scripted_dialog(expected, replace, shots=None):
    """接管「手动框选脱敏」弹窗：拍下识别结果，勾选全文、填写替换文本，再点确定。"""
    def fake_exec(dialog):
        PROTECTED.append(dialog)
        try:
            dialog.show()
            pump(1.6)
            recognized = dialog.recognized_text
            note(f"box dialog recognized={recognized!r} (expected {expected!r})")
            MANIFEST["facts"].setdefault("box_dialog", []).append(
                {"title": dialog.windowTitle(), "recognized": recognized, "expected": expected})
            if recognized != expected:
                # 识别结果带了相邻字符时，按真实功能手工修正（「识别到的文字（可编辑修改）」）
                dialog.txt_recognized.setPlainText(expected)
                pump(0.3)
            if shots:
                save_grab(dialog.grab(), f"{shots}-bare", "dialog.grab")
            dialog.cb_search_all.setChecked(True)
            pump(0.6)
            if shots:
                # 网页动效逐帧用：勾选全文、替换文本输入到一半两个真实状态
                save_grab(dialog.grab(), f"{shots}-check", "dialog.grab")
                dialog.input_replace.setText(replace[:1])
                pump(0.6)
                save_grab(dialog.grab(), f"{shots}-type", "dialog.grab")
            dialog.input_replace.setText(replace)
            pump(0.8)
            if shots:
                origin = dialog.mapTo(window, QPoint(0, 0))
                MANIFEST["facts"]["box_dialog_geometry"] = {
                    "x": origin.x(), "y": origin.y(), "w": dialog.width(), "h": dialog.height(),
                    "dpr": window.devicePixelRatioF()}
                save_grab(window.grab(), f"{shots}-window", "widget.grab")
                save_grab(dialog.grab(), shots, "dialog.grab")
        finally:
            dialog.close()
            pump(0.3)
            PROTECTED.remove(dialog)
        return QDialog.DialogCode.Accepted
    return patch.object(ManualRegionRedactDialog, "exec", fake_exec)


def scripted_pure_mask():
    """接管「手动框选脱敏」弹窗：点真实的「纯遮罩」按钮——只遮盖框选区域，不做全文遮罩。"""
    def fake_exec(dialog):
        PROTECTED.append(dialog)
        try:
            dialog.show()
            pump(1.2)
            note(f"pure-mask box: recognized={dialog.recognized_text!r} search_all={dialog.cb_search_all.isChecked()}")
            dialog.btn_pure_mask.click()
            pump(0.3)
        finally:
            dialog.close()
            pump(0.3)
            PROTECTED.remove(dialog)
        return QDialog.DialogCode.Accepted
    return patch.object(ManualRegionRedactDialog, "exec", fake_exec)


def mark(name, canvas, rect):
    """把某个 PDF 矩形的中心在整窗截图上的物理像素位置记进清单，供 build_assets 精确裁切。

    滚动位置每轮可能不同，固定坐标不可靠。
    """
    center = QPointF((rect.x0 + rect.x1) / 2 * canvas.zoom_scale, (rect.y0 + rect.y1) / 2 * canvas.zoom_scale)
    origin = canvas.mapTo(window, QPoint(0, 0))
    dpr = window.devicePixelRatioF()
    MANIFEST["facts"].setdefault("marks", {})[name] = {
        "x": round((origin.x() + center.x()) * dpr, 1), "y": round((origin.y() + center.y()) * dpr, 1), "dpr": dpr}


def draw_box(page_index, term, replace, occurrence=0, shots=None, zoom_steps=0):
    """旗舰流程：在文字上画框 → 识别弹窗 → 全文统一处理（带替换文本）。"""
    go_to(page_index)
    for _ in range(zoom_steps):
        window.zoom_in()
        pump(0.6)
    canvas = window.canvas_left
    if not canvas.manual_replace_prompt:
        raise AssertionError("canvas.manual_replace_prompt is off: box selection would not open the dialog")
    rect = term_rect(page_index, term, occurrence)
    scale = canvas.zoom_scale
    center_on(canvas, QPointF((rect.x0 + rect.x1) / 2 * scale, (rect.y0 + rect.y1) / 2 * scale))
    # 滚动、缩放之后比例可能已变：按当前值换算画布坐标
    scale = canvas.zoom_scale
    start = QPointF(rect.x0 * scale, rect.y0 * scale)
    end = QPointF(rect.x1 * scale, rect.y1 * scale)
    before = len(window.page_data[page_index]["manual"])
    if shots:
        # 动画第一帧：画框之前的画面（与拖拽、处理后的截图同一取景）
        render_grab(f"{shots}-before")
        mark(f"{shots}-drag", canvas, rect)
        MANIFEST["facts"].setdefault("box_geometry", {})[shots] = {
            "term": term, "zoom": round(canvas.zoom_scale, 4), "dpr": round(window.devicePixelRatioF(), 3),
            "rect": [round(value, 2) for value in rect]}
    with scripted_dialog(term, replace, shots):
        drag(canvas, start, end, mid=(lambda: render_grab(f"{shots}-drag")) if shots else None)
    wait_worker(f"targeted {term}")
    added = window._targeted_hit_count
    if shots:
        render_grab("11-box-result")
        mark("11-box-result", canvas, rect)
    return {"page": page_index + 1, "term": term, "replace": replace, "added": added, "before_manual": before,
            "rect": [round(value, 1) for value in rect]}


def hit_summary():
    summary = {}
    for page_number, data in (window.page_data or {}).items():
        for kind in ("ocr", "manual"):
            count = len((data or {}).get(kind) or [])
            if count:
                summary[f"p{page_number + 1}.{kind}"] = count
    return summary


def replacement_texts():
    from privacyguard.utils.helpers_pdf import _hit_replace_text
    found = []
    for page_number, data in sorted((window.page_data or {}).items()):
        for kind in ("ocr", "manual"):
            for item in (data or {}).get(kind) or []:
                text = _hit_replace_text(item)
                if text:
                    found.append(f"p{page_number + 1}:{text}")
    return found


def scroll_to(vertical):
    scroll = getattr(window, "scroll", None)
    if scroll is None:
        return
    bar = scroll.verticalScrollBar()
    bar.setValue(0 if vertical == "top" else bar.maximum())
    horizontal = scroll.horizontalScrollBar()
    horizontal.setValue(horizontal.maximum() // 2)
    pump(0.8)


def set_rules(names):
    missing = [name for name in names if not M.DEFAULT_RULES.get(name)]
    if missing:
        raise AssertionError(f"rule pattern missing: {missing}")
    window.active_rules = [M.DEFAULT_RULES[name] for name in names]
    window.custom_keywords = ""
    window.custom_keyword_rules = []
    window.use_enhance = False
    window.bookmark_redact_enabled = False


def mask_names(pairs):
    """关键词全文定向处理（真实功能）：每个词在全文的所有出现处一并处理，并可指定替换文本。"""
    for term, replace in pairs:
        wait_scan(f"targeted {term}", lambda term=term, replace=replace: window._start_targeted_mask_scan([term], replace))
        pump(1.0)


def rule_matches(source_pdf, patterns):
    """规则在原文各页上实际命中的文字（逐行匹配），即“本来就该被遮掉”的字符串。"""
    found = set()
    with fitz.open(source_pdf) as document:
        for page in document:
            for line in page.get_text().splitlines():
                for pattern in patterns:
                    try:
                        for match in re.finditer(pattern, line):
                            found.add(match.group(0))
                    except re.error:
                        continue
    return found


def vanished_segments(source_pdf, target, mask_rects=None):
    """导出件相对原文消失的字符段（按行、连续），格式 [(页码, 文本), ...]。

    mask_rects: {页索引: [遮罩矩形]}。落在遮罩里的替换文字不参与比对——替换文字可能与原文
    同字同位（如“云麓家居广场”换成“某某家居广场”，后两个字重叠），否则会误判成“原文还在”。
    """
    def page_rows(page, drop=None):
        rows = []
        for block in page.get_text("rawdict")["blocks"]:
            for line in block.get("lines", []):
                rows.append([(char["c"], fitz.Rect(char["bbox"])) for span in line["spans"] for char in span["chars"]])
        return rows
    segments = []
    with fitz.open(source_pdf) as source, fitz.open(target) as saved:
        for index in range(min(len(source), len(saved))):
            rects = (mask_rects or {}).get(index) or []
            kept = []
            for row in page_rows(saved[index]):
                for char, box in row:
                    center = fitz.Point((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)
                    if any(rect.contains(center) for rect in rects):
                        continue
                    kept.append((char, box))
            for row in page_rows(source[index]):
                current = []
                for char, box in row:
                    alive = any(k == char and abs(b.x0 - box.x0) < 0.5 and abs(b.y0 - box.y0) < 0.5 for k, b in kept)
                    if alive:
                        if current:
                            segments.append((index + 1, "".join(current)))
                        current = []
                    else:
                        current.append(char)
                if current:
                    segments.append((index + 1, "".join(current)))
    return segments


def current_mask_rects():
    """当前所有遮罩的矩形（PDF 点坐标），按页索引归组。"""
    from privacyguard.utils.helpers_pdf import _hit_rect
    rects = {}
    for index, data in (window.page_data or {}).items():
        entry = data or {}
        page = []
        for item in (entry.get("ocr") or []) + (entry.get("manual") or []):
            hit = _hit_rect(item)
            page.append(fitz.Rect(hit.x(), hit.y(), hit.x() + hit.width(), hit.y() + hit.height()))
        if page:
            rects[index] = page
    return rects


def explainable(text, expected):
    """消失的字符段能否由“本来就该遮掉的字符串”首尾相接拼出来。

    多删一个相邻字符（如“张伟华，”里的逗号）就拼不出来——这正是要防的导出缺陷。
    """
    done = [False] * (len(text) + 1)
    done[0] = True
    for start in range(len(text)):
        if not done[start]:
            continue
        for item in expected:
            if item and text.startswith(item, start):
                done[start + len(item)] = True
    return done[len(text)]


def export_to(target, must_vanish, must_have=(), terms=(), rules=False, source=None, allow_extra=False):
    """导出并核对：敏感串消失、替换文字在；再逐字核对“只删该删的，相邻字符原样保留”。

    terms: 这一轮用「全文遮罩」处理过的词；rules: 是否把当前规则命中的文字也算作应删。
    allow_extra: 印章检测是按矩形区域遮盖，可能连带盖住区域内的其他文字，只记录不报错。
    """
    source = source or PDF_SAMPLE
    QTimer.singleShot(20000, close_modals)  # 兜底：导出若被未知弹窗卡住，20 秒后关掉
    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "PDF Files (*.pdf)")):
        window.save_pdf()
    pump(1.5)
    if not target.exists():
        raise AssertionError(f"export file missing: {target.name}")
    with fitz.open(target) as document:
        text = "".join(page.get_text() for page in document)
        leaks = [token for token in must_vanish if token in text]
        missing = [token for token in must_have if token not in text]
        note(f"export ok: {target.name} bytes={target.stat().st_size} pages={len(document)} "
             f"leaked={leaks} missing={missing}")
        if leaks or missing:
            raise AssertionError(f"export check failed: leaked={leaks} missing={missing}")
    segments = vanished_segments(source, target, current_mask_rects())
    expected = set(terms) | (rule_matches(source, window.active_rules) if rules else set())
    extra = [(page, piece) for page, piece in segments if not explainable(piece, expected)]
    MANIFEST["facts"].setdefault("vanished", {})[target.name] = {"segments": segments, "outside_masks": extra}
    note(f"{target.name}: vanished segments={len(segments)} outside masks={extra}")
    if extra and not allow_extra:
        raise AssertionError(f"export removed characters outside the masks: {extra}")
    leftovers = leftover_report(target)
    if leftovers:
        MANIFEST["facts"].setdefault("leftover", {})[target.name] = leftovers
        note(f"masked-area extra chars in {target.name}: {leftovers}")


def leftover_report(target):
    """复刻软件「导出复查」的判定：列出遮罩范围内不属于替换文字的字符。

    用来区分两种情况——遮罩下真有原文残留，还是相邻标点的字框与遮罩边缘相交造成的提醒。
    """
    from privacyguard.utils.export_validation import _chars, _hit_rect
    found = []
    with fitz.open(target) as saved:
        for index, entry in sorted(window.page_data.items()):
            hits = entry.get("ocr", []) + entry.get("manual", [])
            if not hits:
                continue
            page = saved[index]
            areas = [(_hit_rect(hit), hit.get("replace_text", "") if isinstance(hit, dict) else "")
                     for hit in hits]
            characters = list(_chars(page))
            for area, replacement in areas:
                allowed = "".join(text for other, text in areas if other.intersects(area))
                extra = [c for c, bounds in characters
                         if bounds.y0 < area.y1 and bounds.y1 > area.y0 and bounds.intersects(area)
                         and c not in allowed and not c.isspace()]
                if extra:
                    found.append({"page": index + 1, "replace": replacement, "extra": extra,
                                  "rect": [round(value, 1) for value in area]})
    return found


def export_page(stem):
    """按当前选中的遮罩颜色导出对比页用的一页；核对口径见 PAGE_EXPORTS。"""
    must_vanish, terms = PAGE_EXPORTS[stem]
    export_to(EXPORT / f"{stem}.pdf", must_vanish, terms=terms, rules=True)


def page_masks(path):
    """导出件逐页的文字和遮盖块（位置、填充色）。样例里没有矢量图形，导出件里的实心色块就是遮盖块。"""
    with fitz.open(path) as document:
        return [(page.get_text(), [(tuple(round(value, 2) for value in item["rect"]),
                                    tuple(round(value, 2) for value in item["fill"]))
                                   for item in page.get_drawings() if item.get("fill")])
                for page in document]


def pick_deep_blue():
    """和真人操作一样：点「取色遮罩」展开色板，点「深蓝」，再点一下收起色板（不碰全屏取色）。"""
    window.rb_color.click()
    pump(0.6)
    window._color_swatch_buttons[5].click()
    pump(0.6)
    window.rb_color.click()
    pump(0.6)
    if window.current_color.name() != CUSTOM_COLOR or window.color_palette_widget.isVisible():
        raise AssertionError(f"custom colour not applied: {window.current_color.name()} "
                             f"palette={window.color_palette_widget.isVisible()}")


def check_against_black(target, black, colour):
    """换颜色的导出件与黑色那份相比，只能有遮罩颜色不同：逐页的文字、遮盖块的位置和数量都要相同，
    遮盖块全是指定的颜色。对不上就报错，这份导出件不能用。"""
    pages, reference = page_masks(target), page_masks(black)
    if len(pages) != len(reference):
        raise AssertionError(f"{target.name}: {len(pages)} pages, {black.name} has {len(reference)}")
    for index, ((text, blocks), (old_text, old_blocks)) in enumerate(zip(pages, reference), 1):
        if text != old_text:
            raise AssertionError(f"{target.name}: page {index} text differs from {black.name}")
        if [rect for rect, _fill in blocks] != [rect for rect, _fill in old_blocks]:
            raise AssertionError(f"{target.name}: page {index} mask positions differ from {black.name}")
        if {fill for _rect, fill in blocks} != {colour}:
            raise AssertionError(f"{target.name}: page {index} fill is not {colour}")
    note(f"{target.name}: same text and mask positions as {black.name}, fill={colour}")


def export_mask_colors(stem):
    """同一批遮罩换成白遮、取色遮罩（深蓝）再各导出一份，文件名加 -white / -custom。

    首页「01 · 眼见为实」切换遮罩颜色用的就是这几份；黑色那份（stem.pdf）由 export_page 导出，必须已经有。
    每份都先经 export_to 核对，再由 check_against_black 确认与黑色那份只差颜色。
    """
    black = EXPORT / f"{stem}.pdf"
    if not black.exists():
        raise AssertionError(f"{black.name} is missing: export the black one first")
    must_vanish, terms = PAGE_EXPORTS[stem]
    deep_blue = tuple(round(int(CUSTOM_COLOR[index:index + 2], 16) / 255, 2) for index in (1, 3, 5))
    for variant, colour, pick in (("white", (1.0, 1.0, 1.0), window.rb_white.click),
                                  ("custom", deep_blue, pick_deep_blue)):
        pick()
        pump(0.6)
        target = EXPORT / f"{stem}-{variant}.pdf"
        export_to(target, must_vanish, terms=terms, rules=True)
        check_against_black(target, black, colour)
    window.rb_black.click()
    pump(0.6)


# === 步骤 ===

def step_home():
    global window
    window = M.MainWindow()
    window.resize(1440, 900)
    # 弹出时不抢焦点：不打断正在使用这台电脑的人
    window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
    window.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus, True)
    window.show()
    pump(3.0)
    note(f"window title: {window.windowTitle()!r} size {window.width()}x{window.height()} dpr={window.devicePixelRatioF()}")
    render_grab("01-home")


def open_pdf(path):
    window._handle_dropped_files([path])
    pump(3.5)
    if not window.doc:
        raise AssertionError(f"PDF did not open: {Path(path).name}")
    with fitz.open(path) as source:
        expected = len(source)
    if len(window.doc) != expected:
        raise AssertionError(f"wrong document open: {len(window.doc)} pages, expected {expected}")
    note(f"opened {Path(path).name}: pages={len(window.doc)} page_data={len(window.page_data)} "
         f"replace_prompt={window.canvas_left.manual_replace_prompt}")


def step_open_pdf():
    open_pdf(PDF_SAMPLE)


# 画框演示的放大步数（每步 +25%）：网页动效舞台会把画面再放大，软件里先放大一些，字才清楚
BOX_ZOOM_STEPS = 6


def step_box():
    """旗舰一 + 二：画框识别 → 弹窗 → 全文统一处理并叠加替换文字。"""
    open_pdf(PDF_SAMPLE)
    first = draw_box(0, *BOX_TARGETS[0], shots="10-box", zoom_steps=BOX_ZOOM_STEPS)
    pump(1.0)
    window.fit_page()
    pump(1.5)
    render_grab("11b-box-result-fit")
    go_to(1)
    window.fit_page()
    pump(1.5)
    render_grab("11c-box-result-p2")
    # 第 2 页放大再拍一张：整页视图里名字处的遮盖太小，特写需要更高分辨率（与第 1 页同一倍数）
    for _ in range(BOX_ZOOM_STEPS):
        window.zoom_in()
        pump(0.6)
    canvas = window.canvas_left
    target = term_rect(1, "张伟华")
    center_on(canvas, QPointF((target.x0 + target.x1) / 2 * canvas.zoom_scale,
                              (target.y0 + target.y1) / 2 * canvas.zoom_scale))
    render_grab("11d-box-result-p2-zoom")
    mark("11d-box-result-p2-zoom", canvas, target)
    window.fit_page()
    pump(1.0)
    second = draw_box(0, *BOX_TARGETS[1], occurrence=0)
    MANIFEST["facts"]["box"] = [first, second]
    note(f"hits after two boxes: {hit_summary()} overlays={sorted(set(replacement_texts()))}")
    page_two = window.page_data[1]["manual"]
    if not page_two:
        raise AssertionError("whole-document search did not reach page 2")
    # 换成只处理一次，验证「同一个词在全文的所有出现处」：页 1 两处 + 页 2 一处
    total = sum(len(data["manual"]) for data in window.page_data.values())
    if total < 5:
        raise AssertionError(f"expected at least 5 masks, got {total}")
    # 三分对比的第二处（不经弹窗，直接走同一个全文查找功能）
    mask_names([TRI_PAIRS[1]])


def step_export_replace():
    # 这份导出件只做定向处理（用于三分对比），其余内容保持原样，属预期
        export_to(EXPORT / "after-replace.pdf", tuple(term for term, _ in BOX_TARGETS + TRI_PAIRS),
                  must_have=tuple(replace for _, replace in BOX_TARGETS + TRI_PAIRS),
                  terms=tuple(term for term, _ in BOX_TARGETS + TRI_PAIRS))


def apply_text_masks():
    """文字版 PDF 的全套处理，首屏截图和对比页第 1 页用的都是这一批遮罩：
    规则扫描，再把姓名、单位、地址尾部的全文出现处一并处理。"""
    open_pdf(PDF_SAMPLE)
    set_rules(TEXT_RULES)
    wait_scan("PDF text scan", window.btn_scan.click)
    pump(2.0)
    note(f"hits after text scan: {hit_summary()}")
    mask_names([(name, NAME_REPLACE.get(name, "张某")) for name in NAMES] + EXTRA + ADDRESS_TAIL)
    pump(2.0)
    note(f"hits after names: {hit_summary()} overlays={sorted(set(replacement_texts()))}")


def step_scan_text():
    apply_text_masks()
    # 首屏浮动卡片上写的“第 1 页共 N 处”取自这里（只数第 1 页）
    first_page = window.page_data[0]
    total_first = len(first_page.get("ocr") or []) + len(first_page.get("manual") or [])
    MANIFEST["facts"]["first_page_hits"] = total_first
    note(f"first page hits: {total_first}")
    window.fit_page()
    pump(1.5)
    render_grab("02-pdf-fit")


def step_zoom():
    window.change_page(-5)
    window.fit_page()
    pump(0.8)
    for _ in range(3):
        window.zoom_in()
        pump(0.6)
    note(f"zoom level for detail: {window.zoom_level:.2f}")
    scroll_to("top")
    render_grab("03-pdf-zoom")
    # 遮罩颜色可选：黑遮、白遮、取色遮罩（点开色板，选「深蓝」）。首屏切换用的三张图同一取景
    window.rb_white.click()
    render_grab("03w-pdf-zoom-white")
    window.rb_color.click()
    pump(0.6)
    note(f"colour palette: visible={window.color_palette_widget.isVisible()} "
         f"swatches={len(window._color_swatch_buttons)}")
    window._color_swatch_buttons[5].click()
    render_grab("03p-pdf-palette")
    window.rb_color.click()
    render_grab("03c-pdf-zoom-custom")
    note(f"mask colour after custom pick: {window.current_color.name()} "
         f"black={window.rb_black.isChecked()} white={window.rb_white.isChecked()} "
         f"custom={window.rb_color.isChecked()} palette={window.color_palette_widget.isVisible()}")
    window.rb_black.click()
    pump(0.6)
    scroll_to("bottom")
    render_grab("03b-pdf-zoom-bottom")
    window.fit_page()
    pump(1.0)


def step_search():
    window.fit_page()
    window.toggle_search_panel()
    pump(1.2)
    window.search_input.setText("云麓")
    window.start_doc_search()
    deadline = time.time() + 60
    while window._search_worker is not None and time.time() < deadline:
        pump(0.1)
    pump(1.0)
    results = window.search_results_list
    note(f"search results: {results.count() if results else 'n/a'} status={window.lbl_search_status.text()!r}")
    if results and results.count():
        results.itemClicked.emit(results.item(0))
        pump(1.5)
    render_grab("04-pdf-search")
    window.toggle_search_panel()
    pump(1.0)


def step_grid():
    window.fit_page()
    window.toggle_dual_view(True)
    pump(3.0)
    render_grab("05-pdf-grid")
    window.toggle_dual_view(False)
    pump(1.5)


def step_export():
    export_page("after-text")


def step_export_colors():
    """对比页第 1 页的另外两种遮罩颜色：同样的处理重来一遍（不截图），换成白遮、深蓝各导出一份。"""
    apply_text_masks()
    export_mask_colors("after-text")


def step_settings():
    from privacyguard.ui.dialogs.settings_dialog import SettingsDialog
    dialog = SettingsDialog(
        window, window.active_rules, window.use_enhance, window.custom_keywords,
        window.scan_level, window.offset_x, window.offset_w, window.replacement_text,
        window.word_replace_rules, config_manager=M.config,
        custom_keyword_rules=window.custom_keyword_rules,
        manual_replace_prompt=window.manual_replace_prompt,
        bookmark_redact_enabled=window.bookmark_redact_enabled,
        doc_context="pdf", pdf_navigation=window.pdf_navigation, default_rules=M.DEFAULT_RULES)
    dialog_grab("06-settings", dialog)


def step_export_options():
    """导出前的「隐藏部件清点」对话框：用带附件/链接/批注的副本触发。"""
    from privacyguard.ui.dialogs.pdf_export_options_dialog import PdfExportOptionsDialog
    from privacyguard.utils.pdf_inventory import inventory_pdf
    if not Path(PDF_HIDDEN).exists():
        with fitz.open(PDF_SAMPLE) as source, fitz.open(PDF_SAMPLE) as attachment:
            source.embfile_add("补充证据清单.pdf", attachment.tobytes(), filename="补充证据清单.pdf")
            source[0].insert_link({"kind": fitz.LINK_URI, "from": fitz.Rect(430, 520, 540, 536),
                                   "uri": "https://example.com/case/2026"})
            source[0].add_text_annot((120, 700), "内部备注：开庭前请电话确认到庭时间")
            source.save(PDF_HIDDEN, garbage=3, deflate=True)
    open_pdf(PDF_HIDDEN)
    counts = inventory_pdf(window.doc)
    note(f"hidden inventory: {counts}")
    dialog_grab("07-export-options", PdfExportOptionsDialog(counts, window))


def apply_seal_masks():
    """合同签署页的全套处理（对比页第 2 页）：规则加印章、签名检测扫描，姓名、单位全文处理，手写签名画框补上。"""
    open_pdf(PDF_SAMPLE)
    set_rules(TEXT_RULES)
    window.active_rules = window.active_rules + ["__SEAL_DETECTION__", "__SIGNATURE_DETECTION__"]
    wait_scan("PDF seal scan", window.btn_scan.click, timeout=240)
    pump(2.0)
    note(f"hits after seal scan: {hit_summary()}")
    mask_names([(name, NAME_REPLACE.get(name, "张某")) for name in NAMES] + EXTRA + ADDRESS_TAIL)
    pump(1.5)
    # 手写签名没有被自动标出来（深色墨迹不在暖色检测范围内）：像真实用户那样画一个框，
    # 在弹窗里点「纯遮罩」补上
    go_to(1)
    canvas = window.canvas_left
    box = fitz.Rect(*SIGNATURE_BOX)
    center_on(canvas, QPointF((box.x0 + box.x1) / 2 * canvas.zoom_scale, (box.y0 + box.y1) / 2 * canvas.zoom_scale))
    scale = canvas.zoom_scale
    before = len(window.page_data[1]["manual"])
    patcher = scripted_pure_mask()
    patcher.start()
    try:
        drag(canvas, QPointF(box.x0 * scale, box.y0 * scale), QPointF(box.x1 * scale, box.y1 * scale))
        # 框里没有文字层时，软件先在后台识别框选区域、再弹窗：等弹窗处理完才撤掉接管
        deadline = time.time() + 60
        while time.time() < deadline and getattr(window, "_region_ocr_worker", None) is not None:
            pump(0.1)
        pump(1.5)
    finally:
        patcher.stop()
    after = len(window.page_data[1]["manual"])
    note(f"hits after signature box: {hit_summary()} (page 2 manual {before} → {after})")
    if after != before + 1:
        raise AssertionError("signature box was not added")


def step_seal():
    apply_seal_masks()
    window.fit_page()
    pump(1.0)
    window.change_page(1)
    pump(2.0)
    render_grab("08-pdf-seal-fit")
    window.zoom_in()
    window.zoom_in()
    pump(1.2)
    scroll_to("bottom")
    render_grab("08b-pdf-seal-zoom")
    window.fit_page()
    pump(0.8)
    export_page("after-seal")


def step_seal_colors():
    """对比页第 2 页的另外两种遮罩颜色：同 step_export_colors。"""
    apply_seal_masks()
    export_mask_colors("after-seal")


def step_word():
    window._handle_dropped_files([DOCX_SAMPLE])
    deadline = time.time() + 40
    while time.time() < deadline and not getattr(window, "_word_preview_ready", False):
        pump(0.2)
    if not window.word_doc:
        raise AssertionError("Word did not open")
    set_rules(TEXT_RULES)
    window.word_replace_rules = [
        {"enabled": True, "mode": "exact", "find": "王建国", "replace": "王某"},
        {"enabled": True, "mode": "exact", "find": "赵晓婷", "replace": "赵某"}]
    wait_scan("Word scan", window.btn_scan.click)
    pump(1.5)
    word_hits = sum(len(data.get("ocr") or []) for data in (window.word_data or {}).values())
    note(f"word hits: {word_hits} blocks={len(window.word_data)}")
    if not word_hits:
        raise AssertionError("Word scan produced no hits")
    window.word_compare_user_hidden = False
    window._set_word_compare_mode(True)
    pump(6.0)
    render_grab("09-word-compare")


def step_extract():
    """旗舰三：在卷宗不同页各拖一条 → 右侧拼成新文档 → 导出 → 回炉打开。"""
    regions = json.loads((SAMPLES / "dossier_regions.json").read_text(encoding="utf-8"))
    open_pdf(DOSSIER)
    window.btn_extract.click()
    pump(1.5)
    if not getattr(window, "_extract_active", False):
        raise AssertionError("extract mode did not start")
    canvas = window.canvas_left
    picked = []
    for key in sorted(regions, key=int):
        page_index = int(key) - 1
        y_min, y_max = regions[key]["band"]
        go_to(page_index)
        x = min(canvas.width() - 10, max(10, canvas.width() // 2))
        scale = canvas.zoom_scale
        drag(canvas, QPointF(x, y_min * scale), QPointF(x, y_max * scale))
        if not getattr(window, "_extract_active", False):
            raise AssertionError("extract mode left unexpectedly")
        picked.append({"page": page_index + 1, "band": [y_min, y_max]})
    pump(1.5)
    window.fit_page()
    pump(2.0)
    result = window._extract_result_doc
    note(f"extract segments={window._extract_segments} result_pages={len(result)} "
         f"result_size={result[0].rect.width:.0f}x{result[0].rect.height:.0f}")
    render_grab("12-extract-ui")
    target = EXPORT / "extract-result.pdf"
    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "PDF Files (*.pdf)")):
        window._finish_extract()
    pump(1.5)
    with fitz.open(target) as document:
        text = "".join(page.get_text() for page in document)
        # 矢量裁剪：新文档里的文字仍然是可选可搜的真文字
        copied = sum(1 for line in text.splitlines() if line.strip())
        note(f"extract export: pages={len(document)} text_lines={copied} "
             f"size={document[0].rect.width:.0f}x{document[0].rect.height:.0f}")
        note("extract export text: " + " | ".join(line for line in text.splitlines() if line.strip()))
        MANIFEST["facts"]["extract"] = {"picked": picked, "pages": len(document), "text_lines": copied,
                                        "size": [round(document[0].rect.width), round(document[0].rect.height)]}
        if len(document) != 1 or copied < 6:
            raise AssertionError("extract result looks wrong")
    window._reload_extracted_file(str(target))
    pump(3.0)
    if not window.doc or len(window.doc) != 1:
        raise AssertionError("回炉打开 did not reopen the extracted document")
    window.fit_page()
    render_grab("12b-extract-reload")


def step_crop():
    """截去：从当前页挖掉一段，上下自动拼接；随后撤销恢复。"""
    open_pdf(DOSSIER)
    window.btn_crop.click()
    pump(1.0)
    if not getattr(window, "_crop_active", False):
        raise AssertionError("crop mode did not start")
    page = window.doc[2]
    top = page.search_for("问：你对上述事实有什么要补充的吗？")[0]
    bottom = page.search_for("答：没有了。我认罪认罚。")[0]
    old_height = page.rect.height
    go_to(2)  # 先翻到第 3 页：画布显示哪一页，截去就作用在哪一页
    canvas = window.canvas_left
    x = min(canvas.width() - 10, max(10, canvas.width() // 2))
    scale = canvas.zoom_scale
    drag(canvas, QPointF(x, (top.y0 - 8) * scale), QPointF(x, (bottom.y1 + 8) * scale))
    new_height = window.doc[2].rect.height
    note(f"crop: page 3 height {old_height:.0f} → {new_height:.0f}")
    MANIFEST["facts"]["crop"] = {"page": 3, "before": round(old_height), "after": round(new_height)}
    if not new_height < old_height:
        raise AssertionError("crop did not change the page")
    window.fit_page()
    pump(1.5)
    render_grab("13-crop")
    window.undo()
    pump(1.5)
    restored = window.doc[2].rect.height
    note(f"undo after crop: page 3 height → {restored:.0f}")
    if abs(restored - old_height) > 0.5:
        raise AssertionError("undo did not restore the cropped page")
    window.btn_crop.click()
    pump(0.8)


def step_mask_only():
    """三分对比用的「只遮盖」导出：同样的两处内容，不写替换文本。"""
    open_pdf(PDF_SAMPLE)
    mask_names([(term, "") for term, _ in BOX_TARGETS + TRI_PAIRS])
    export_to(EXPORT / "after-maskonly.pdf", tuple(term for term, _ in BOX_TARGETS + TRI_PAIRS),
              terms=tuple(term for term, _ in BOX_TARGETS + TRI_PAIRS))
    with fitz.open(EXPORT / "after-replace.pdf") as replaced, fitz.open(EXPORT / "after-maskonly.pdf") as masked, \
            fitz.open(PDF_SAMPLE) as original:
        # sort=True：按版面顺序读取（多数文档解析器的做法）；默认是按文件内部的内容流顺序
        reads = lambda doc, sort, page=1: [line.strip() for line in doc[page].get_text(sort=sort).splitlines()
                                           if line.strip() and ("承包人" in line or "代表人" in line)]
        MANIFEST["facts"]["ai_reads"] = {
            "original": reads(original, True), "mask_only": reads(masked, True), "replaced": reads(replaced, True),
            "replaced_stream_order": reads(replaced, False)}
        for key in ("original", "mask_only", "replaced"):
            note(f"AI reads, layout order ({key}): {MANIFEST['facts']['ai_reads'][key]}")
        note(f"AI reads, stream order (replaced): {MANIFEST['facts']['ai_reads']['replaced_stream_order']}")


STEPS = [
    ("home", step_home), ("open_pdf", step_open_pdf), ("box", step_box), ("export_replace", step_export_replace),
    ("scan_text", step_scan_text), ("zoom", step_zoom), ("search", step_search), ("grid", step_grid),
    ("export", step_export), ("export_colors", step_export_colors), ("settings", step_settings),
    ("export_options", step_export_options), ("seal", step_seal), ("seal_colors", step_seal_colors),
    ("word", step_word), ("extract", step_extract), ("crop", step_crop), ("mask_only", step_mask_only),
]


def carry_over(previous):
    """只重拍一部分时，把这一轮的结果并进上一轮的清单，而不是用局部结果盖掉整份清单。

    同名的记录以这一轮为准；没重拍的步骤沿用上一轮的记录——build_assets.py 裁图用的基准点（facts.marks）
    就在其中，盖掉之后会找不到。notes / dialogs / modal_log 是过程日志，只留这一轮的。
    """
    shots = {}
    for shot in previous.get("shots", []) + MANIFEST["shots"]:
        shots[shot["name"]] = shot
    MANIFEST["shots"] = list(shots.values())
    facts, old = MANIFEST["facts"], previous.get("facts", {})
    for key, value in old.items():
        if key not in facts:
            facts[key] = value
        elif isinstance(value, dict) and isinstance(facts[key], dict):
            # 两边都是按名字归组的（如 marks、vanished）：合在一起，这一轮拍过的盖掉旧的
            facts[key] = {**value, **facts[key]}
    MANIFEST["outcome"] = {**previous.get("outcome", {}), **MANIFEST["outcome"]}


def main():
    global GUARD
    wanted = set(sys.argv[1:])
    # 只重拍一部分：先读出上一轮的清单，结束时并回去（见 carry_over）
    previous = {}
    if wanted:
        try:
            previous = json.loads((CAPTURE / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = {}
        if previous.get("version") != __version__:
            note(f"previous manifest is from {previous.get('version')!r}, its records are not carried over")
            previous = {}
    GUARD = QTimer()
    GUARD.timeout.connect(close_modals)
    GUARD.start(700)
    outcome = {}
    for name, function in STEPS:
        if wanted and name not in wanted and name != "home":
            continue
        stack = ExitStack()
        try:
            quiet(stack)
            function()
            outcome[name] = "ok"
        except Exception as error:
            outcome[name] = f"FAILED {type(error).__name__}: {error}"
            traceback.print_exc(limit=2)
            note(f"step {name} FAILED: {type(error).__name__}: {error}")
        finally:
            stack.close()
    pump(0.5)
    try:
        window._app_exit_cleanup()
    except Exception as error:
        note(f"cleanup: {type(error).__name__}: {error}")
    pump(0.5)
    MANIFEST["outcome"] = outcome
    if previous:
        carry_over(previous)
        MANIFEST["partial"] = sorted(wanted)
    (CAPTURE / "manifest.json").write_text(scrub(json.dumps(MANIFEST, ensure_ascii=False, indent=2)), encoding="utf-8", newline="\n")
    print(json.dumps(outcome, ensure_ascii=False, indent=1), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
