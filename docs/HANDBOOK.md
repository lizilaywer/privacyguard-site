# 操作手册（HANDBOOK）

写给以后要改这个网站的人和 AI 助手。**规则本身在根目录的 `AGENTS.md`，这里讲的是具体怎么做。**

| 想知道什么 | 看哪里 |
|---|---|
| 规则：文件放哪里、怎么提交、什么不能做 | `AGENTS.md` |
| 每次改了什么 | `CHANGELOG.md` |
| 为什么这样改、踩过的坑、没做完的事 | `docs/DEVLOG.md` |
| 具体某件事怎么操作 | 本文 |

---

## 1. 一览

- 网站：纯静态四页（首页 `index.html`、下载页 `download.html`、更新记录 `updates.html`、隐私说明 `privacy.html`），没有构建工具，没有第三方依赖。
- 线上地址：<https://lizilaywer.github.io/privacyguard-site/>
- 仓库：<https://github.com/lizilaywer/privacyguard-site>（公开）。软件本体在 `lizilaywer/PrivacyGuard`，这里不放也不改软件代码。
- 只有 `site/` 目录会发布。其他目录都是给协作者用的。

发布时同步 GitHub Releases 和公开的更新日志。官网静态页面已经包含版本、时间线、下载地址、日期和 SHA-256，浏览时无需请求 GitHub API。详见 4.4。

## 2. 目录与文件

```text
privacyguard-site/
├─ AGENTS.md              协作规则（动手前必读）
├─ CLAUDE.md              给 Claude Code 的指针，指向 AGENTS.md
├─ CHANGELOG.md           每次改动一条
├─ README.md
├─ .gitignore / .gitattributes
├─ .github/workflows/
│   ├─ pages.yml              推送后检查并发布网站
│   └─ sync-releases.yml      每半小时检查软件更新
├─ site/                      网站（唯一对外发布的目录）
│   ├─ index.html
│   ├─ download.html
│   ├─ updates.html
│   ├─ privacy.html
│   └─ assets/
│       ├─ css/site.css
│       ├─ js/site.js
│       ├─ img/               截图、配图、图标、分享卡片（全部由脚本生成）
│       └─ data/releases.json 版本信息（生成文件）
├─ tools/                     脚本
├─ capture/                   软件实拍原图、虚构样例、导出结果、素材清单
├─ docs/
│   ├─ HANDBOOK.md            本文
│   ├─ DEVLOG.md              开发记录
│   └─ internal/              设计计划书与源文件（不进仓库）
├─ preview/                   验收截图、计划书插图（不进仓库）
└─ archive/                   淘汰文件的留档（不进仓库）
```

### site/

| 文件 | 说明 |
|---|---|
| `index.html` | 首页。各区块之间有 `<!-- 区块名 -->` 这样的注释分隔，请保留 |
| `download.html` | 下载页 |
| `updates.html` | 软件更新、跨行对比与发布记录 |
| `privacy.html` | 隐私说明，带 `noindex`，不进搜索引擎 |
| `assets/css/site.css` | 全站样式。设计变量（颜色、圆角、阴影、字体）都在文件开头的 `:root` 里 |
| `assets/js/site.js` | 对比滑块、遮罩颜色切换、画框动效、复制校验值、版本信息填充等 |
| `assets/img/` | 原始演示图由 `tools/build_assets.py` 生成。更新记录的独立 PNG 来源见 4.4 |
| `assets/data/releases.json` | **由 `tools/sync_releases.py` 生成** |

首页里从 `<!-- 功能 -->` 到 `<!-- /功能 -->` 之间（整个「它能做什么」区块）也是生成的，
来源是 `tools/frag_features.html`。

### tools/

| 文件 | 用途 | 运行环境 |
|---|---|---|
| `check_site.py` | 发布前检查（不通过就不要推送） | 任意 Python 3.9+ |
| `test_check_site.py` | 上面这个检查的回归测试 | 同上 |
| `sync_releases.py`、`release_pages.py`、`test_sync_releases.py` | 网站版本与下载数据同步、静态生成和离线测试 | Python 3.10+，在线同步需要访问 `api.github.com` |
| `bump_cache.py` | 升样式、脚本的缓存键：`python tools/bump_cache.py css` 或 `js` | 同上 |
| `splice.py` | 把 `frag_features.html` 拼进首页功能区 | 同上 |
| `frag_features.html` | 首页功能区的**源文件**。改功能区改这里 | — |
| `og_preview.html` | 分享卡片图的源页面（用浏览器开成 1200×630 截图，存为 `site/assets/img/og-cover.png`） | — |
| `paths.py`、`local.env.example` | 读取本机配置；配置写在 `tools/local.env`（不进仓库） | — |
| `make_subset_fonts.py` | 把样例要用的字体裁成小字体 | 装了 fontTools 的 Python |
| `make_samples.py` | 生成虚构样例文档到 `capture/samples/` | PrivacyGuard 的虚拟环境 |
| `capture_ui.py` | 驱动软件（源码运行）截图到 `capture/raw/` | 同上 |
| `build_assets.py` | 由实拍原图和样例生成 `site/assets/img/` 里的图片 | 同上（PyMuPDF、Pillow） |
| `contact.py` | 把多张原图拼成缩略联系表，便于目检 | 同上（Pillow） |
| `release-notes-v40.3.7-windows.md` | Windows 便携版发布说明的底稿 | — |
| `docx/build.sh` | 重建设计计划书的总入口（Git Bash） | 见第 7 节 |
| `docx/lib.js` | 把 `plan.json` 渲染成 Word | Node + docx 库 |
| `docx/toc_pages.py` | 回填目录的真实页码 | PyMuPDF |
| `docx/repair_pdf.py`、`docx/make_punct_fonts.py`、`docx/fonts/` | 补回 LibreOffice 转 PDF 时丢的行尾标点。`docx/fonts/` 里是裁出来的标点小字体，**不进仓库**，见 4.8 | PyMuPDF；生成字体要 fontTools |
| `docx/make_slices.py` | 从整屏截图裁出计划书插图 | Pillow |
| `docx/render_check.py` | 把 PDF 渲染成图，逐页目检 | PyMuPDF |

### 其他目录

| 目录 | 内容 |
|---|---|
| `capture/raw/` | 软件实拍原图。都是只渲染软件自身窗口得到的 |
| `capture/samples/` | 虚构样例文档和 `fictional_entities.json`（全部虚构信息的清单） |
| `capture/export/` | 软件对样例的实际导出结果。`after-text`、`after-seal` 各有黑（不带后缀）、`-white`、`-custom` 三种遮罩颜色，对应首页对比页的三种颜色 |
| `capture/manifest.json`、`asset_provenance.json`、`stage_geometry.json` | 素材清单：每张图是哪一步拍的、每张配图来自哪张原图 |
| `capture/_…`、`capture/*log.txt`、`capture/assets_unused/` | 过程文件和暂不用的图，不进仓库 |
| `docs/internal/` | `PrivacyGuard官网设计计划书.docx`、`.pdf` 和源文件 `plan.json`；AI 记忆交接包 `ai-memory/`。含内部内容，不进仓库 |
| `preview/v2/` | 首页和下载页的逐屏验收截图（桌面 1440×1800、手机 390×1700），也是计划书插图的来源 |
| `preview/slices/` | 计划书插图 |
| `archive/` | 每次大改之前的留档：`V1.0`、`V1.1-pre-fontfix`、`V1.2-pre-motion`、`V1.2-pre-launch` |

## 3. 本地预览与检查

```bash
cd site && python -m http.server 8765 --bind 127.0.0.1
```

浏览器打开 <http://127.0.0.1:8765/index.html>（下载页是 `download.html`）。

```bash
python tools/check_site.py
```

检查这些内容：标签配对与重复 id、四个页面缓存键一致、本地引用和锚点都存在、样式和脚本引用的文件存在、
没有本机地址和用户目录路径、没有占位内容（「筹备中」「待确认」）、没有密钥和真实案卷的文件名、
站点里只有允许发布的文件、公开页面的 canonical / og:url / og:image 正确、隐私页带 noindex、
外部链接都是 https、版本信息的下载地址是 GitHub 且与两个页面里的静态内容和 SHA-256 一致、
两个页面的国内网盘地址一致。

改过 `check_site.py` 之后要跑回归测试：`python tools/test_check_site.py`（14 项，应当全部 `ok`）。

## 4. 常见修改怎么做

每次都按 `AGENTS.md` 第 5 节的流程：开工前拉取 → 改 → 本地预览 → 检查 → 写 CHANGELOG → 提交推送。

### 4.1 改文字、改链接

直接改 `site/` 下对应的 `.html`。注意两点：

- 同一件事在两个页面都写了的，要一起改：国内网盘地址、下载链接、SHA-256、macOS 首次打开的提示、版本号。
- 新加的站外链接写成 `href="https://…" rel="noopener"`；新标签页打开的还要加 `target="_blank"`。

只改 HTML 不需要升缓存键。

### 4.2 改首页的功能区（「它能做什么」）

1. 改 `tools/frag_features.html`。
2. 运行 `python tools/splice.py`，它会替换首页两个标记之间的内容。
3. `<!-- 功能 -->` 和 `<!-- /功能 -->` 两个注释必须一直紧贴着功能区的前后。中间放了别的东西，下次拼接就会被覆盖掉。

### 4.3 改样式、改脚本

1. 改 `site/assets/css/site.css` 或 `site/assets/js/site.js`。
2. 运行 `python tools/bump_cache.py css`（或 `js`），给四个页面的缓存键加一。
3. 在浏览器里按桌面宽度和手机宽度各看一遍。历史上 921–1180 像素（窄笔记本）最容易出重叠。

### 4.4 软件发了新版

网站从软件仓库的公开 Releases 和主分支的 `CHANGELOG.md` 读取数据。每小时第 17、47 分钟排队检查一次，平台繁忙时会延后。正式发布后可在 Actions 手动运行「同步版本信息」，或立即执行以下命令。

```bash
gh workflow run sync-releases.yml -R lizilaywer/privacyguard-site --ref main
```

- 日志标题按 `## [v40.4.1] - 2027-01-02 · 简短标题` 编写，方括号后也可跟发布页链接。摘要取正文前四条短列表，丢弃链接样式，按纯文本展示。只有源码记录时不会更改下载区。
- 正式发布标签使用 `vX.Y.Z`，单独补包可加 `-windows` 或 `-macos`。两端分别选择最高稳定版本，跳过草稿、预发布和已撤回的 v40.3.5。附件名分别为 `PrivacyGuard-vX.Y.Z-Windows-Portable.zip` 和 `PrivacyGuard-X.Y.Z-macOS-arm64-portable.zip`。请同时提供同名的 `.zip.sha256` 文件。
- 同步脚本要求 GitHub 返回同仓库、同一标签的精确下载地址、正的大小和有效的 SHA-256。包不完整、同标签摘要变化或任一平台退版时，请先查明原因，再单独安排人工回退。国内网盘单独核验。
- 需要补写通俗介绍时，编辑 `tools/release_pages.py` 的 `NOTES`。功能示意图登记到 `PICTURES`。新增 `wrap-*.png` 是独立发布素材，分别来自 v40.4.0 的虚构扫描件、实际导出成品渲染和软件仓库的 `assets/showcase/wrapped-review-v40.4.png`，不经旧版 WebP 流水线。
- 不改生成后的 `data-rel` 字段、`<!-- versions -->` 和 `<!-- timeline -->` 区域。自动任务只提交三个页面和 JSON，然后将刚提交的 SHA 传给发布流程。每次自动同步的历史保存在 Git 和更新记录页，不为每次无版式变动的同步单独增加网站版本号。

本机复核用 Python 3.10 及以上版本。首行联网更新，第二行可离线验证静态输出，去掉 `--check` 即可由本地 JSON 重建各页面。

```bash
python tools/sync_releases.py
python tools/sync_releases.py --offline --check
python -m unittest discover -s tools -p "test_*.py"
python tools/check_site.py
```

### 4.5 改国内网盘地址

网盘和正式下载独立维护。首页的国内下载卡片与下载页的网盘存档地址必须一致。具体版本、大小、文件名和 SHA-256 见下载页的网盘一节。

挂一个新地址之前先核对网盘上的文件：把它下载下来，算 SHA-256，再和 GitHub 上同版本的正式包逐个文件比对
（网盘上的包多半是重新压缩过的，压缩包整体的校验值会和 GitHub 版不同，这正常，但解压出来的文件应当完全一样）。
页面上的「内容与 GitHub 版一致」这类话，必须真的比对过才能写。

### 4.6 新增一个页面

1. 在 `site/` 里新建 `.html`，页头照 `download.html` 的写法：标题、description、`canonical`、`og:url`、`og:image`，
   并引用 `assets/css/site.css?v=…` 和 `assets/js/site.js?v=…`（缓存键要和另外四页一样）。
2. 在 `tools/check_site.py` 顶部的 `PAGES` 里加上文件名；要进搜索引擎的，也加进 `PUBLIC_PAGES`。
3. 跑 `python tools/check_site.py`。

### 4.7 换配图、重拍截图

网站里的截图都是软件对**虚构样例文档**的实际操作：用脚本驱动源码运行的软件，只渲染软件自己的窗口。
整套流程（在项目根目录，用 PrivacyGuard 虚拟环境里的 Python，位置写在 `tools/local.env`）：

```bash
python tools/make_subset_fonts.py     # 先裁字体（要用装有 fontTools 的 Python，见 local.env 的 PYTHON_FONTTOOLS）
python tools/make_samples.py          # 生成虚构样例文档
python tools/capture_ui.py            # 驱动软件截图并导出对比页用的文件，18 步、十几分钟；可以只传步骤名重拍一部分
python tools/build_assets.py          # 生成 site/assets/img/（会先删掉旧的 .webp）
python tools/splice.py                # 功能区重新拼进首页
python tools/bump_cache.py            # 升缓存键
# 然后在浏览器里重拍 preview/v2/ 下的验收截图
python tools/docx/make_slices.py      # 从整屏截图裁出计划书插图
bash tools/docx/build.sh              # 重建计划书
```

必须知道的几件事：

- **`make_subset_fonts.py` 必须先跑，`make_samples.py` 里不能改用 `doc.subset_fonts()`。** 经它处理过的字体会触发
  软件的一个导出隐患（紧贴遮罩右侧的字符被删），第一版就出过这个问题。
- **不要抓整个屏幕，也不要触发软件的「取色遮罩」功能**（它会截整个屏幕）。只渲染软件自身窗口。
- `capture_ui.py` 会把配置、缓存、会话草稿都指到 `capture/_sandbox/`，不读也不改用户自己的配置。
- 临时写 `import main` 的脚本，同样要先把配置路径指到沙箱，并按「fitz / cv2 先于 Qt」的顺序导入，
  否则 onnxruntime 会初始化失败。
- `capture_ui.py` 结束时 `outside_masks` 必须为空，否则截图不能用。
- **只重拍一部分时**（例如 `capture_ui.py home export_colors seal_colors`），这一轮的记录会并进上一轮的
  `capture/manifest.json`，没重拍的步骤沿用上一轮的记录，清单里的 `partial` 记下这次跑了哪些步骤
  （`home` 每次都会跑，并重拍 `01-home.png`）。软件界面没有变化、只是要补对比页「遮罩颜色」用的导出件时，
  跑这三个步骤再跑 `build_assets.py` 就够了；每个换颜色的导出件都会自动与黑色那份比对，只差颜色才算通过。
- 改了首屏要重拍首屏相关的截图；改了导航或共用样式，桌面端的截图每张顶部都有吸顶导航，要全部重拍。
- 换了图但文件名没变，浏览器会显示缓存里的旧图：升缓存键，或在图片地址后面临时加 `?r=时间戳`。
- `capture/manifest.json` 会进公开仓库，`capture_ui.py` 写它之前会把本机路径换成占位符；换电脑后留意一下。

### 4.8 更新设计计划书（内部文档）

计划书在 `docs/internal/`，不进仓库，换电脑时随整个文件夹拷贝。

```bash
bash tools/docx/build.sh                 # 约 2 分钟，产物在 docs/internal/
python tools/docx/render_check.py docs/internal/PrivacyGuard官网设计计划书.pdf <输出目录> 6,13,16
```

- 源文件是 `docs/internal/plan.json`。改它时按开头的文字找条目，不要用写死的下标；全部改完再写回文件。
- `render_check.py` 的页码是**物理页**（含封面和目录），多页写成一个逗号分隔的参数。
- LibreOffice 转 PDF 会丢个别行尾的悬挂标点，`build.sh` 最后由 `repair_pdf.py` 逐段核对并补回；
  交付前仍要逐段比对文字。
- 补字用的小字体（`tools/docx/fonts/`）**不进仓库**：它是从系统的微软雅黑、黑体裁出来的，商业字体的衍生文件不能对外分发。
  `build.sh` 发现缺字体时，如果 `tools/local.env` 配了 `PYTHON_FONTTOOLS`，会自动用 `make_punct_fonts.py` 生成一份；
  没配就在补字那一步停下并提示。这时手动运行一次
  `<装有 fontTools 的 Python> -X utf8 tools/docx/make_punct_fonts.py`，再重跑 `build.sh`。
- 目录树这类等宽的行别太长：中文说明控制在 20 个字左右，超了会在 PDF 里折行。正文里能不放长网址就不放，
  它会把上一行的字距拉得很开。
- 写进文档的数字和事实，落笔前逐项回查。

## 5. 发布流程

1. `python tools/check_site.py` → 必须「全部通过」。
2. 浏览器里按 1440 和 390 两个宽度看过改动的地方。
3. `CHANGELOG.md` 加一条。
4. 复查并提交：
   ```bash
   git status                 # 确认没有多带文件
   git diff                   # 复查改动
   git add <具体的路径>        # 不要不加检查就 git add .
   git commit
   git push
   ```
5. 一两分钟后打开 <https://lizilaywer.github.io/privacyguard-site/>，强制刷新（Ctrl+F5）确认。
   也可以在 <https://github.com/lizilaywer/privacyguard-site/actions> 看「发布网站」是否通过。

**回滚**：用 `git revert <提交>` 生成一个反向提交再推送，不改写历史。
要整体退回某个网站版本：`git checkout site-vX.Y.Z -- site`，检查后提交。

**网站版本号**：攒成一个新的网站版本时，在 `CHANGELOG.md` 里写上版本号和日期，并执行 `git tag site-vX.Y.Z && git push origin site-vX.Y.Z`。

## 6. 自动流程

| 流程 | 什么时候运行 | 做什么 |
|---|---|---|
| 发布网站（`pages.yml`） | 每次推送到 `main`；也可以手动运行 | 先跑 `check_site.py`，通过后把 `site/` 上传并发布到 GitHub Pages（上传之后先等 GitHub 能查到这份文件，再发布）。没有改动网站内容的推送也会走一遍（几十秒） |
| 同步版本信息（`sync-releases.yml`） | 每半小时排队，也可手动运行 | 运行 `sync_releases.py`，生成内容有变化就一起提交，调用「发布网站」检出新提交 |

用自动流程自己的身份推送的提交不会再触发别的流程（GitHub 的防循环规则），所以同步流程在提交之后直接调用发布流程，
而不是等推送事件。两个流程的文件都在 `.github/workflows/`，改之前先看一遍文件开头的说明。

**「发布到 GitHub Pages」这一步失败时**，先看报错。如果是 `No artifacts named "github-pages" were found` 或
`Multiple artifacts named "github-pages"`，那是 GitHub 上传文件环节的偶发毛病，和网站内容无关（2026-12-10 一天遇到三次）。
**不要点「Re-run failed jobs」**：重跑会再上传一份文件，于是报「同名文件有两份」而再次失败。
改为手动运行一次「发布网站」，新的运行有自己的文件。手动运行也可能撞上同一个毛病（2026-12-10 第一次手动运行失败了，
隔几分钟再运行一次才成功），先看那一次运行里「等上传的文件登记好」这一步的输出。这期间线上仍是上一次成功发布的内容，网站不受影响。

流程里，上传之后、发布之前有一步「等上传的文件登记好」：GitHub 偶尔在文件传完之后要过一会儿才能在列表里查到它，
而发布那一步查不到就直接报错。这一步每 5 秒查一次，查到了才往下走，最多等两分钟；等不到会给出警告并照常交给发布步骤
（也就是回到老样子，不会因为这一步本身把发布卡住）。

## 7. 环境依赖

| 要做的事 | 需要 |
|---|---|
| 改文字、样式、脚本；发布前检查 | Git、任意 Python 3.9 及以上、一个浏览器 |
| 运行版本同步脚本 | 同上，并且能访问 `api.github.com` |
| 重拍软件截图 | PrivacyGuard 源码仓库和它的虚拟环境；目前按 Windows 写的（系统字体路径、软件位置都在 `tools/local.env`） |
| 裁小字体 | 装了 fontTools 的 Python（PrivacyGuard 的虚拟环境里没有） |
| 重建设计计划书 | Git Bash、Node 和 docx 库、LibreOffice、PyMuPDF |
| 自动化验收（可选） | 任何浏览器自动化工具；也可以人工逐屏看 |

每台电脑第一次用时：`cp tools/local.env.example tools/local.env`，按这台电脑修改里面的路径。

## 8. 换电脑，或者多人（多个助手）同时改

- **每台电脑一份克隆**：`git clone https://github.com/lizilaywer/privacyguard-site.git`。
- 不进仓库的东西不在克隆里：`docs/internal/`（计划书和 `plan.json`、AI 记忆交接包 `ai-memory/`）、`preview/`、`archive/`、
  `tools/local.env`。要带走就从旧电脑拷过去，或者干脆把整个项目文件夹拷过去。
  `capture/_sandbox/` 里是临时下载的安装包（约 700MB），不用拷；`tools/docx/fonts/` 和 `capture/samples/_fonts/`
  是由系统字体裁出来的小字体，换电脑后在本机重新生成（见 4.7、4.8）。
- 行尾已经由 `.gitattributes` 统一成 LF，Windows 和 macOS 都不用再设置；不要打开 `core.autocrlf`。
- **同一个项目文件夹，同一时间只让一个助手改。** 两个助手同时改同一个文件夹，会互相覆盖对方的文件。
  另一个助手应当在自己的一份克隆里改，开始前先 `git pull --ff-only`。
- 开始工作时 `git status` 不干净，就停下来弄清楚是谁的改动，不要替别人提交、还原或暂存。

## 9. 验收清单（改动比较大的时候逐项过）

- [ ] `python tools/check_site.py` 全部通过
- [ ] 桌面宽度（1440）逐屏看过改动涉及的区域
- [ ] 手机宽度（390）看过
- [ ] 921–1180 像素之间没有重叠、没有横向滚动条
- [ ] 首页功能区和 `tools/frag_features.html` 同步：运行 `python tools/splice.py` 之后 `git diff` 没有变化
- [ ] 版本号、下载链接、SHA-256、国内网盘地址在两个页面上一致
- [ ] 禁用脚本时（`<html>` 带 `no-js` 类）页面内容仍然完整
- [ ] `CHANGELOG.md` 已写；已提交、已推送；线上已确认更新

## 10. 已知情况与注意事项

- 首页「01 · 眼见为实」和「02 · 它能做什么」现在都是白底、首尾相接。这是对调区块时按「底色不变」的要求保留的。
- macOS 版的国内网盘线路还没挂：网盘上现有的 macOS 包不是 GitHub 上的正式包，换好之后再补页面。
- 「开发者的话」那段第一人称文案是起草的，需要本人过目、改定。
- `github.io` 在大陆有过间歇性不通的时候。页面不依赖任何第三方资源，已经尽量轻；
  公众号菜单和文章可以作为备用入口。
- 网站不做访问统计。想知道下载量，看 GitHub Releases 上附件的下载次数。

## 11. 写在页面上的事实，来源是什么

| 事实 | 来源 |
|---|---|
| 两个安装包的大小、发布日期、下载地址、SHA-256 | 软件仓库的 GitHub Releases（`sync_releases.py` 自动读取；2026-12-10 与下载到的文件核对过） |
| macOS 首次打开的步骤 | Apple 官方说明《在 Mac 上安全地打开 App》<https://support.apple.com/zh-cn/102445>（2026-12-10 查阅）。安装包只做了临时签名、没有公证，是读包里主程序的签名信息得到的。**没有在真实的 Mac 上实测过** |
| 「右键点打开」在 macOS 15 起不再管用 | 网上的公开资料，说法一致；Apple 的说明里只写了「在尝试打开这个 App 后」去隐私与安全性里点。所以页面上把它写成「macOS 14 也可以试试」 |
| 国内网盘 Windows 包与 GitHub 版一致 | 2026-12-10 把网盘包下载下来，解压后的 5,222 个文件与 GitHub 正式包逐个比对，全部相同 |
| 微信里打开网盘地址要先「在浏览器中打开」 | 2026-12-10 查看网盘分享页的页面代码时看到的：在微信内置浏览器里点下载会提示先在浏览器中打开 |
