"""网站更新记录。只从公开版本标题和要点取纯文本，图片与说明由本站维护。"""
from datetime import date
from html import escape
import re

REPO = "https://github.com/lizilaywer/PrivacyGuard"
LOG = REPO + "/blob/main/CHANGELOG.md"

# 对读者有用的历史摘要。日期来自 GitHub 或 CHANGELOG，不由手填日期覆盖。
NOTES = {
    "v40.4.0": ("换行的姓名，可以一起遮了", [
        "查找完整姓名，核对上下两处高亮。确认一次，两段都遮住，替换文字只写一次。",
        "框选全文和设置里的关键词都按完整短语处理。把“2025年”换成“2026”，不会单独改掉其他“年”字。",
        "改善扫描件紧邻文字和红印附近的定位。导出复查发现内容疑点时，可以返回检查或继续保存。",
        "修复 Word 预览切换、同段软换行和表格替换问题。调整页面或恢复草稿后，遮罩和书签跟着原页走。"]),
    "v40.3.7-windows": ("补齐 Windows 便携版", [
        "Windows 10 / 11 的 64 位电脑可解压运行。首次启动会补齐旧配置缺少的选项，保留已有设置。",
        "这个版本的两个平台分开发行。回退到 Windows 版时，请认准带有 -windows 的标签。"]),
    "v40.3.7": ("翻页、缩放更顺手", [
        "使用触控板浏览长文档，惯性滚动不再触发翻页。框选内容时，导航手势暂时停用。",
        "可在高级设置里单独调整捏合、滚轮缩放和页边翻页。这个发布页提供苹果芯片版。"]),
    "v40.3.6": ("扫描结束后，按钮正常恢复", [
        "修复 PDF 扫描、全文遮罩及 Word 替换完成时弹出错误的问题，任务结束后可继续操作。"]),
    "v40.3.5": ("该版本已撤回，请勿继续使用", [
        "部分扫描和替换任务结束时会报错。请改用当前正式版，并重新核对此前导出的文件。"]),
    "v40.3.4": ("整段关键词只替换一次", [
        "框选全文和自定义关键词保留完整短语。导出发现可疑内容时，可以自行选择返回复核或继续保存。"]),
    "v40.3.3": ("补查账票里的号码", [
        "在有文字层的 PDF 上，本页补查可以找出与明确标签同行的银行账号和发票号码。确认后才会添加遮罩。"]),
    "v40.3.2": ("更好地保护原件和已有成果", [
        "原件被改写或移走时提示重新打开。提取页面也会先验证新文件，再替换目标文件。"]),
    "v40.3.1": ("修复部分 PDF 无法导出的问题", [
        "PDF 内部编号存在空位时可以正常导出。若实际依赖的内容缺失，软件会提示重新获取原件。"]),
    "v40.3.0": ("导出方式和复核位置由你决定", [
        "PDF 可按需保留版式、清理支持的隐藏信息或转成纯图片。可按位置确认或排除候选，并保存本机草稿。",
        "Word 扫描、替换和批量处理共用同一套文字定位，覆盖更多表格、脚注和文本框。"]),
    "v40.2.8": ("导出前多一次检查", [
        "PDF 和 Word 先写入临时文件，重新打开验证后再保存到目标位置。禁止覆盖输入原件。"]),
    "v37.7.4": ("早期桌面版存档", [
        "保留早期 macOS 安装镜像。该页的 Windows 压缩包文件名标注 v37.7.3，版本与发布标签不同，请留意。"]),
}

PICTURES = {
    "v40.4.5": ("ink-review.png", "虚构体验页中的淡章已遮住，签字栏的橙框和右侧放大预览仍待确认", 2193, 1290),
    "v40.4.2": ("scan-direction.png", "横放的虚构扫描页向左转了 90°，两处“凭证”都有绿色边框", 1035, 945),
    "v40.4.1": ("wrap-confirm.png", "扫描件虚构示例，核对两处跨行的“提交”再一起遮住", 834, 579),
    "v40.4.0": ("wrap-review.png", "在复核栏查看跨行姓名的两个位置", 2193, 1305),
    "v40.3.7": ("ui-grid.webp", "在缩略图视图中浏览多页 PDF", 1600, 1000),
    "v40.3.4": ("ui-settings-rules.webp", "在设置中添加自己的关键词规则", 1015, 622),
    "v40.3.0": ("ui-export-options.webp", "选择适合交付场景的导出方式", 660, 570),
}


def plain(raw, limit):
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", raw)
    text = re.sub(r"[*_`#<>]|https?://\S+", "", text)
    text = " ".join(text.split()).strip(" —-·：:")
    return text if len(text) <= limit else text[:limit - 1] + "…"


def summary(tag, heading, body):
    if tag in NOTES:
        return NOTES[tag]
    title = plain(heading.replace("PrivacyGuard", "").replace(tag, ""), 42)
    lines = [plain(line[2:], 125) for line in body.splitlines() if line.startswith(("- ", "* "))]
    return title or "版本更新", [item for item in lines if item][:4] or ["完整说明见 GitHub 上的原始记录。"]


def entries(history, stable, changelog):
    result = []
    published = set()
    for entry, source in zip(history, stable, strict=True):
        tag = entry["tag"]
        title, notes = summary(tag, source.get("name") or tag, source.get("body") or "")
        result.append(dict(entry, title=title, notes=notes, kind="release", url=REPO + "/releases/tag/" + tag))
        published.add(tag.split("-")[0])
    sections = re.split(r"^## +", changelog, flags=re.M)[1:]
    for section in sections:
        first, _, body = section.partition("\n")
        m = re.match(r"\[(v\d+\.\d+\.\d+)\](?:\([^)]+\))?\s*-\s*(\d{4}-\d{2}-\d{2})(.*)", first)
        if not m:
            continue
        tag, day, heading = m.groups()
        if tag in published or day < "2026-11-18":
            continue
        date.fromisoformat(day)
        published.add(tag)
        title, notes = summary(tag, heading, body)
        kind = "withdrawn" if tag == "v40.3.5" else "log"
        result.append(dict(tag=tag, published_at=day, title=title, notes=notes, kind=kind, url=LOG, platforms=[]))
    return sorted(result, key=lambda e: (e["published_at"], tuple(map(int, e["tag"].split("-")[0][1:].split(".")))), reverse=True)


def anchor(tag):
    return tag.replace(".", "-")


def photo(tag):
    if tag == "v40.4.7":
        return """<div class="update-photo" data-comparison="extract">
              <div class="switcher" role="group" aria-label="切换清风蓝工作台截图">
                <button type="button" data-show="extract" aria-pressed="true">提取</button>
                <button type="button" data-show="crop" aria-pressed="false">截去</button>
              </div>
              <a data-state="extract" href="assets/img/v40.4.7/extract.webp">
                <img loading="lazy" width="1440" height="900" src="assets/img/v40.4.7/extract.webp" alt="提取双栏，左侧已有遮罩，右侧仍为授权委托书原文">
                <span>虚构示例 · 点击查看提取原文提示</span>
              </a>
              <a data-state="crop" href="assets/img/v40.4.7/crop.webp">
                <img loading="lazy" width="1440" height="900" src="assets/img/v40.4.7/crop.webp" alt="截去工作台，拖选红色横带后在右侧查看预计页高和拼接线">
                <span>虚构示例 · 点击查看拼接预览</span>
              </a>
            </div>"""
    if tag == "v40.4.4":
        # 只在缩略图里省略复核栏中部空白，点击可查看同一张完整截图。
        return """<a class="update-photo update-photo--review" href="assets/img/watermark-review.png">
              <img loading="lazy" width="370" height="860" src="assets/img/watermark-review.png" alt="虚构扫描件，点击本页抗水印补查后，复核栏显示一处待确认的位置">
              <img loading="lazy" width="370" height="860" src="assets/img/watermark-review.png" alt="橙框只圈住金额 5000，核对原图后可确认遮罩或排除">
              <span>虚构示例 · 点击看完整复核栏</span>
            </a>"""
    if tag in {"v40.4.3", "v40.4.6"}:
        if tag == "v40.4.6":
            before, after = "watermark-before", "watermark-after"
            width, height = 1935, 1275
            opening = "虚构移交清单上有斜排证号，右上方提示是否去除全文水印"
            result = "去除 16 处可见水印及同组页外文字后，表格、日期和移交说明保留"
        else:
            before, after = "watermark-open", "watermark-result"
            width, height = 1240, 820
            opening = "虚构会议纪要上有浅蓝色斜排水印，右上方提示是否去除全文水印"
            result = "同一份虚构纪要，浅蓝色水印消失，三段正文仍在，提示可撤销"
        return f"""<div class="update-photo" data-comparison="before">
              <div class="switcher" role="group" aria-label="{tag} 切换水印处理前后实图">
                <button type="button" data-show="before" aria-pressed="true">打开时</button>
                <button type="button" data-show="after" aria-pressed="false">去水印后</button>
              </div>
              <a data-state="before" href="assets/img/{before}.png">
                <img loading="lazy" width="{width}" height="{height}" src="assets/img/{before}.png" alt="{opening}">
                <span>虚构示例 · 点击放大查看提示</span>
              </a>
              <a data-state="after" href="assets/img/{after}.png">
                <img loading="lazy" width="{width}" height="{height}" src="assets/img/{after}.png" alt="{result}">
                <span>虚构示例 · 点击放大查看结果</span>
              </a>
            </div>"""
    if tag not in PICTURES:
        return ""
    name, text, w, h = PICTURES[tag]
    caption = "扫描件虚构示例" if tag in {"v40.4.1", "v40.4.2"} else "功能示意"
    if tag == "v40.4.5":
        caption = "虚构示例 · 橙框待确认"
    return f"""<a class="update-photo" href="assets/img/{name}">
              <img loading="lazy" width="{w}" height="{h}" src="assets/img/{name}" alt="{text}">
              <span>{caption} · 点击看大图</span>
            </a>"""


def timeline(data):
    rows = []
    current = {item["release_tag"] for item in data["latest"]["assets"].values()}
    for item in data["updates"]:
        tag, kind, day = item["tag"], item["kind"], item["published_at"]
        label, action = {"log": ("开发记录", "查看源码日志"), "withdrawn": ("已撤回", "查看源码日志"),
                         "release": ("正式发布", "查看发布页")}[kind]
        if tag in current:
            label = "当前下载"
        ident = anchor(tag)
        platforms = " · ".join(item["platforms"])
        points = "".join(f"<li>{escape(line)}</li>" for line in item["notes"])
        alternate = ""
        if tag == "v40.4.7" and kind == "release":
            alternate = (f' · <a class="update-source" href="{REPO}/releases/tag/v40.4.7-classic" '
                         'rel="noopener">经典界面版</a>')
        rows.append(f"""        <article class="update-entry" id="{ident}" data-kind="{kind}">
          <div class="update-date"><time datetime="{day}">{day}</time><a href="#{ident}">{tag}</a></div>
          <div class="update-body">
            <div>
              <div class="update-meta"><span>{label}</span>{platforms}</div>
              <h3>{escape(item['title'])}</h3>
              <ul>{points}</ul>
              <a class="update-source" href="{escape(item['url'])}" rel="noopener">{action}<svg class="icon" aria-hidden="true"><use href="#i-open"/></svg></a>{alternate}
            </div>
            {photo(tag)}
          </div>
        </article>""".replace("            \n", ""))
    return "\n".join(rows)


def version_table(data):
    rows = []
    current = {item["release_tag"] for item in data["latest"]["assets"].values()}
    for item in data["updates"]:
        tag, kind = item["tag"], item["kind"]
        if kind == "log":
            continue
        platforms = " · ".join(item["platforms"]) or "—"
        if kind == "withdrawn":
            status = '<span class="tag tag--warn">已撤回</span> 请勿使用'
        else:
            label = '<span class="tag tag--ok">当前下载</span>' if tag in current else "历史版本"
            status = f'{label} <a href="{escape(item["url"])}" rel="noopener">发布页</a>'
        rows.append(f'            <tr><td><a href="updates.html#{anchor(tag)}">{tag}</a></td>'
                    f'<td data-label="发布日期">{item["published_at"]}</td>'
                    f'<td data-label="平台">{platforms}</td><td data-label="说明">{status}</td></tr>')
    return "\n".join(rows)


def block(html, key, value):
    start, end = f"<!-- {key} -->", f"<!-- /{key} -->"
    if html.count(start) != 1 or html.count(end) != 1 or html.index(start) > html.index(end):
        raise ValueError(f"找不到唯一的生成区 {key}")
    before, after = html.split(start)
    return before + start + "\n" + value + "\n" + before.split("\n")[-1] + end + after.split(end)[1]


def render(name, html, data):
    current = data["latest"]
    values = {"version": current["tag"], "latest-anchor": "#" + anchor(current["url"].split("/")[-1])}
    required = {"version"}
    for suffix, key in [("win", "windows_x64"), ("mac", "macos_arm64")]:
        a = current["assets"][key]
        day = date.fromisoformat(a["published_at"])
        for k, val in {"version": a["release_tag"].split("-")[0], "href": a["url"], "copy": a["sha256"],
                       "sha": a["sha256"], "size": f"约 {round(a['size'] / 1000000)} MB", "file": a["file"],
                       "date": f"{day.year} 年 {day.month} 月 {day.day} 日"}.items():
            attr = k + "-" + suffix
            values[attr] = val
            if name == "download" or (name == "index" and k not in ("file", "date")):
                required.add(attr)
    if name == "updates":
        required.add("latest-anchor")
        html = block(html, "timeline", timeline(data))
    if name == "download":
        html = block(html, "versions", version_table(data))
    seen = set()

    def replace(match):
        key = match["key"]
        seen.add(key)
        value = escape(values[key])
        if key.startswith(("copy-", "href-")) or key == "latest-anchor":
            attr = "data-copy" if key.startswith("copy-") else "href"
            tag, n = re.subn(f' {attr}="[^"]*"', lambda _: f' {attr}="{value}"', match["tag"])
            if n != 1:
                raise ValueError(key)
            return tag + match["text"]
        return match["tag"] + value

    html = re.sub(r'(?P<tag><[a-z]+ [^<>]*?data-rel="(?P<key>[\w-]+)"[^<>]*>)(?P<text>[^<]*)', replace, html)
    if required - seen:
        raise ValueError(f"{name} 缺少同步字段 {sorted(required - seen)}")
    return html
