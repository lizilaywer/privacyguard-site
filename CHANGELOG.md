# 变更记录

**这个文件记录网站每一次变化，最新的在最上面。每次改动都必须在这里加一条。**
别的 AI 助手、别的电脑上的协作者，是靠这个文件和 `docs/DEVLOG.md` 知道你改了什么的。
没有记录的改动，下一个人可能会把它当成垃圾清掉。

## 怎么写一条

1. 还没定版本号的改动，写在最上面的「未发布」里；攒成一个新的网站版本时，把它改成版本号加日期，并打标签 `site-vX.Y.Z`。
2. 分「新增 / 变更 / 修复 / 移除」四类，没有的类别省略。
3. 每条写清楚**读者能看到的变化**，一条一件事。「涉及文件」里列出改动或新增的文件，方便别人回查。
4. 为什么这样改、怎么验证的、踩过的坑，写到 `docs/DEVLOG.md`，不写在这里。
5. 提交信息里提到这一条（比如「见 CHANGELOG 1.3.4」），把记录和提交对应起来。

---

## 未发布

### 变更

- 2026-12-31 从 GitHub 正式发布同步 v40.4.7 的 Windows x64 和 macOS arm64 下载、摘要和图文记录。经典外观版单独下载，保留 v40.4.6 等历史版本。涉及 `site/assets/data/releases.json`、首页、下载页、更新记录和 `docs/DEVLOG.md`。

### 新增

- 软件 v40.4.7 首屏可切换复核、提取和截去的清风蓝实拍画面，也能回看旧版配色演示。下载页增加经典界面版入口、两套首页与工作台实拍对照，更新记录可对照提取原文与截去预览。涉及四个页面、`site/assets/img/v40.4.7/`、`site/assets/css/site.css`、`site/assets/js/site.js`、`tools/frag_features.html`、`tools/release_pages.py`、`tools/test_sync_releases.py` 和开发记录。主版本下载、发布日期和校验值仍由公开发布数据生成。

- 软件 v40.4.6 更新记录增加虚构移交清单的去水印前后对照，首页说明页外副本并链接到对照。涉及 `tools/frag_features.html`、`tools/release_pages.py`、`tools/test_sync_releases.py`、`site/assets/img/watermark-before.png`、`site/assets/img/watermark-after.png`、首页、更新记录和开发日志。下载地址和校验值由正式发布数据同步。

- 软件 v40.4.5 更新记录增加签字复核示例。首页说明橙框需要确认，原合同示意图保留手工补框的说明。涉及 `site/index.html`、`site/updates.html`、`site/assets/img/ink-review.png`、`tools/frag_features.html`、`tools/release_pages.py`、`tools/test_sync_releases.py` 和 `docs/DEVLOG.md`。

- 软件 v40.4.4 的更新记录增加「本页抗水印补查」复核栏实图。虚构样页中的橙框只圈住 5000，点击可查看完整复核栏。涉及 `tools/release_pages.py`、`tools/test_sync_releases.py`、`site/assets/img/watermark-review.png`、`site/assets/css/site.css`、四页样式缓存键和 `docs/DEVLOG.md`。
- 软件 v40.4.3 的更新记录可以切换「打开时」和「去水印后」两张实拍图。首页增加直达对照的入口，说明需要本人确认、可以撤销，原有跨行示例保留。涉及 `tools/frag_features.html`、`tools/release_pages.py`、`tools/test_sync_releases.py`、`site/assets/img/watermark-open.png`、`site/assets/img/watermark-result.png`、`site/assets/css/site.css`、`site/assets/js/site.js`、四个页面与 `docs/DEVLOG.md`。

- 软件 v40.4.2 的更新记录和首页展示同一张方向复核实拍。点击放大可看到原本横放的第 2 页和两处“凭证”的绿框。首页补充跨行词需确认的说明。涉及 `tools/frag_features.html`、`tools/release_pages.py`、`tools/test_sync_releases.py`、`site/index.html`、`site/assets/img/scan-direction.png` 和 `docs/DEVLOG.md`。

- 软件 v40.4.1 的更新记录配上跨行确认实图。点击图片可以放大查看两处“提交”的上下两段。涉及 `tools/release_pages.py` 和 `site/assets/img/wrap-confirm.png`。

## [1.4.0] - 2026-12-26

### 新增

- 四页导航可进入「更新记录」。可切换查看虚构扫描件的跨行姓名原文和导出结果，按正式发布、开发记录筛选，或直接分享某条记录。
- 补录从 2026 年 4 月至软件 v40.4.0 的 12 条记录。历史下载按平台标明发布页，已撤回版本单独警示。

### 变更

- 首页和下载页提供 v40.4.0 的 Windows x64 与 macOS Apple Silicon 便携包。国内网盘单列 Windows v40.3.7 旧版，标明独立校验值。
- 网站定时读取正式发布和源码更新日志，统一生成版本、链接、大小、校验命令、复制按钮、版本表及图文时间线。可在发布时立即触发同步。

### 修复

- 下载页无需运行脚本即可展示完整结果。避免页面打开时只更换下载地址而继续展示旧摘要。
- 自动同步提交新内容时，检查和部署都使用新提交，防止部署回旧页面。

### 涉及文件

`site/{index,download,privacy,updates}.html`、`site/assets/{css/site.css,js/site.js,data/releases.json,img/wrap-*.png}`、
`tools/{bump_cache,check_site,test_check_site,sync_releases,release_pages,test_sync_releases}.py`、
`.github/workflows/{pages,sync-releases}.yml`、`AGENTS.md`、`README.md`、`CHANGELOG.md`、`docs/{DEVLOG,HANDBOOK}.md`。

---

## [1.3.1] - 2026-12-11

这一版改动线上网站的有四样：「01 · 眼见为实」的遮罩颜色切换、PDF 演示的角标文字、手机上的「菜单」按钮，
以及最窄屏幕上的三处修正（见「修复」的最下面三条）。其余几项只是仓库里的工具和记录。

### 新增

- 首页「01 · 眼见为实」加「遮罩颜色」切换，和首屏是同一张卡（黑、白、自选），两张卡各选各的。
  点选后对比图「脱敏后」一侧换成软件用那种遮罩颜色**实际导出**的结果，两个页签都适用；
  左侧文案补了一句“遮罩不一定是黑的”。
- 手机和平板上的导航：窗口 920 像素及以下，顶栏放不下导航链接，以前直接隐藏，手机上只剩标题和下载按钮。
  现在首页和下载页的顶栏多一个「菜单」按钮，点开后入口竖排在顶栏下方（首页六个，下载页五个）；
  点任一入口收起并跳到那一节，点旁边、按 Esc 也会收起。桌面宽度下不显示这个按钮，样子不变；
  禁用脚本时也不显示，和以前一样。
- 网站内容沿用软件的许可证：仓库加入 GNU GPL v3 全文（`LICENSE`），`README.md` 的「许可」一节写明授权范围。

### 修复

- 发布流程（`pages.yml`）：上传网站文件之后，先等 GitHub 的文件列表里能查到它，再交给 Pages（每 5 秒查一次，最多等两分钟，
  等不到就照常往下走）。以前发布那一步在文件刚传完时就去查，偶尔查不到，直接报「No artifacts named "github-pages"」，
  只能手动重跑（2026-12-10 一天三次）。
- 计划书的逐段核对（`tools/docx/repair_pdf.py`）：某一段开头的几个字在全文里别处也出现过时，会把它对到错误的页、
  报一串「对不上」。现在在所有候选位置里取与段首连续对得上最多字的那一个。
- 发布流程去掉「只有改到某些路径才运行」的条件，推送到 `main` 一律先检查再发布（新建仓库的第一次推送没有触发过）。
- 重建计划书时缺少补字用的小字体，会在一长串报错里失败。现在 `build.sh` 在配了 `PYTHON_FONTTOOLS` 时自动生成；
  没配就在补字那一步停下，并提示运行 `tools/docx/make_punct_fonts.py`。
- 只重拍一部分截图步骤时，不再用这一轮的局部结果盖掉整份 `capture/manifest.json`：没重拍的步骤沿用上一轮的记录，
  清单里用 `partial` 记下这次跑了哪些步骤。以前这样操作之后，`build_assets.py` 会找不到裁图用的基准点。
- 最窄的屏幕上（320 像素一类的旧手机），手机导航的「菜单」按钮会把标题「脱敏卫士」盖住一部分。
  这是加「菜单」按钮时带出来的，375 像素及以上的手机不受影响。现在窗口 354 像素及以下标题小一号、间距收紧，
  标题、「菜单」、下载按钮都放得下。
- 「01 · 眼见为实」的页签在 320 像素宽的手机上超出屏幕（原有问题）：第二个页签「合同签署页（印章 · 手印）」全称太长。
  现在 354 像素及以下只写“合同签署页”（读屏读的仍是全称）；355–380 像素时页签的左右留白收窄一点，全称放得下。
- 下载按钮把页面撑宽（原有问题）：320 像素宽时首页下载区的两张卡片、下载页的“国内网盘下载 Windows 便携版”按钮
  都比屏幕宽，页面能左右晃。现在 380 像素及以下，按钮里的文字放不下一行时分成两行（“下载 Windows / 便携版”），
  按钮随内容变高；放得下时和原来一样是一行、52 像素高。

### 变更

- 首页上 PDF 演示的角标从“虚构示例”改写“扫描件虚构示例”，共 13 处：首屏主图、对比图的两个页签、
  三个旗舰功能的画面、五张功能卡片，提醒看的人这是扫描件 / PDF 的处理画面。
  「Word 并排对照」的卡片和「为什么需要」里的示例文书不是 PDF 演示，仍写“虚构示例”。
  手机宽度下首屏的角标往左挪了一点，免得压到页面标题。
- 截图流水线多两个步骤 `export_colors`、`seal_colors`（`tools/capture_ui.py`）：把对比页两页的遮罩换成白色、
  深蓝再各导出一份，并与黑色那份逐页比对，确认只有颜色不同；`build_assets.py` 据此多生成 4 张图。
  软件界面没有变化时，补这几种颜色只需跑这两个步骤，不必整轮重拍。
- 计划书插图（`tools/docx/make_slices.py`）：编号改成跟随首页从上到下的顺序（功能区在「为什么需要」之前）；
  新增一张「国内下载与版本记录」；下载区和下载页的裁切范围按上线后的版面重新取。
- `AGENTS.md` 写明两件事：官网在单独的项目对话里维护，软件仓库的对话不处理网站修改；
  本机如有 AI 记忆交接包 `docs/internal/ai-memory/`，第一次接手时读一遍。
- `docs/HANDBOOK.md`：补充标点小字体不进仓库、换电脑后怎么重新生成。

### 移除

- `tools/docx/fonts/` 下三个从系统字体裁出来的标点小字体不再进仓库。微软雅黑、黑体是商业字体，
  裁出来的文件不能对外分发，也不在 GPL-3.0 的授权范围内。它们从来没有发布到线上（只有 `site/` 会发布）。
  2026-12-10 晚上经用户批准改写了一次仓库历史，把这三个文件从历史提交里也清除了——这是 `AGENTS.md`「不改写历史」
  规定的唯一一次例外；此前记录里的提交编号是改写前的编号。经过见 `docs/DEVLOG.md`。

### 涉及文件

- `LICENSE`、`README.md`、`.gitignore`、`AGENTS.md`
- `tools/docx/repair_pdf.py`、`tools/docx/make_slices.py`、`tools/docx/build.sh`、`tools/docx/make_punct_fonts.py`、
  `tools/docx/fonts/`（移出）、`.github/workflows/pages.yml`
- `docs/HANDBOOK.md`、`docs/DEVLOG.md`
- 遮罩颜色切换：`site/index.html`、`site/assets/css/site.css`、`site/assets/js/site.js`；
  `site/download.html`、`site/privacy.html`（只是缓存键跟着变）；
  `site/assets/img/after-p1-white.webp`、`after-p1-custom.webp`、`after-p2-white.webp`、`after-p2-custom.webp`（新增）；
  `capture/export/after-text-white.pdf`、`after-text-custom.pdf`、`after-seal-white.pdf`、`after-seal-custom.pdf`（新增）；
  `capture/manifest.json`、`capture/asset_provenance.json`；`tools/capture_ui.py`、`tools/build_assets.py`
- 角标文字：`site/index.html`、`tools/frag_features.html`、`site/assets/css/site.css`、`site/privacy.html`、`AGENTS.md`；
  `site/download.html`（只是缓存键跟着变）
- 发布流程的等待步骤：`.github/workflows/pages.yml`、`docs/HANDBOOK.md`
- 手机导航菜单：`site/index.html`、`site/download.html`、`site/assets/css/site.css`、`site/assets/js/site.js`；
  `site/privacy.html`（只是缓存键跟着变）
- 最窄屏幕上的修正：`site/index.html`、`site/assets/css/site.css`；
  `site/download.html`、`site/privacy.html`（只是缓存键跟着变）

---

## [1.3.0] - 2026-12-10 上线版

网站第一次发布到 <https://lizilaywer.github.io/privacyguard-site/>。

### 新增

- 国内下载：Windows 版可以走国内网盘线路 `https://t3.znas.cn/xRCEjhldkdj`。
  首页 Windows 卡片的主按钮下方加了入口，「国内下载」小卡片和「下载慢或打不开」小卡片指向说明；
  下载页的「国内下载」一节写明文件名、大小、SHA-256（网盘版是重新压缩的，校验值与 GitHub 版不同）、
  「先新建文件夹再解压」和微信里要先「在浏览器中打开」。macOS 的国内线路标为「整理中」。
- macOS 首次打开说明：安装包只做了临时签名、没有经过苹果公证，第一次打开会被拦下。
  下载页「首次打开遇到提示怎么办」改成完整的步骤：点「完成」→「系统设置」→「隐私与安全性」→
  向下滚动点「仍要打开」→ 再点「打开」，并附 Apple 官方说明的链接。
  首页和下载页的 macOS 卡片都加了这条提示，点「详细步骤」跳到说明。
- 页面头部补了 `canonical` 和 `og:url`，分享卡片图改成绝对地址。
- 发布前检查 `tools/check_site.py`：断链、标签配对、两页的国内地址与校验值是否一致、
  有没有本机路径和占位内容等；配了回归测试 `tools/test_check_site.py`。
- 版本信息同步 `tools/sync_releases.py`：从软件仓库的 GitHub Releases 生成 `releases.json`。
- 两个自动流程：推送后自动检查并发布网站（`pages.yml`）；每天同步一次版本信息，有变化就提交并重新发布（`sync-releases.yml`）。
- 协作规则和文档：`AGENTS.md`、`README.md`、本文件、`docs/HANDBOOK.md`（操作手册）、`docs/DEVLOG.md`（开发记录）。

### 变更

- 首页「它能做什么」与「为什么需要」对调：功能区移到前面，编号跟着位置走
  （02 · 它能做什么、03 · 为什么需要）。两个区块各自的底色和样式不变。
- 功能区有了独立的结束标记 `<!-- /功能 -->`，`tools/splice.py` 改为只替换两个标记之间的内容。
- 目录整理：原来的 `prototype/` 改名为 `site/`；设计计划书和它的源文件移到 `docs/internal/`（不进仓库）；
  脚本里写死的本机路径改为从 `tools/local.env` 读取（每台电脑配一次）。
- `site/assets/data/releases.json` 改为生成文件，不再手工维护。
- 样式缓存键 `site.css` 从 v30 升到 v31。

### 移除

- 「开发者的话」外面的草稿虚线框和「文案草稿 · 待你确认」角标。文字内容没有变，仍待本人过目。

### 涉及文件

- `site/index.html`、`site/download.html`、`site/privacy.html`、`site/assets/css/site.css`、`site/assets/data/releases.json`
- `tools/`：新增 `sync_releases.py`、`check_site.py`、`test_check_site.py`、`paths.py`、`local.env.example`；修改 `splice.py`、`bump_cache.py`、`build_assets.py`、`capture_ui.py`、`og_preview.html`、`frag_features.html`、`docx/` 下的构建脚本
- `.github/workflows/pages.yml`、`.github/workflows/sync-releases.yml`
- `AGENTS.md`、`README.md`、`CHANGELOG.md`、`docs/HANDBOOK.md`、`docs/DEVLOG.md`、`.gitignore`、`.gitattributes`

---

## [1.2.0] - 2026-12-10

（回填。当时还没有建 Git 仓库，依据内部计划书第一章和 `archive/` 里的留档整理。）

### 新增

- 首屏「遮罩颜色」切换：黑、白、自选三档，点选后主图换成软件在那种遮罩颜色下的实拍。
- 首屏主图下方的「脱敏进度」栏，页面加载后演示一遍「扫描 → 完成」。这是界面示意，不是截图。
- 画框功能由三张静态图改成循环播放的动效（一轮约十秒）：拖框、确认窗口的四个状态、处理结果、第 2 页跟着出现；可以暂停，鼠标停在画面上也会暂停。
- 截取重组区的轻动效，以及右上角的「刑事卷宗 · 拆分重组」角标；首屏副文案补了一句刑事卷宗的拆分、重组。
- 顶部导航加「关于汪立律师」，指向 <https://www.lawyerwangli.com/>，在新标签页打开。窗口宽度 1100 像素及以上显示在导航里，更窄时入口在页脚。

### 修复

- 窄窗口（921–1100 像素）下的三处毛病：左下提示条与「脱敏结果」卡相压、顶部导航折成两行、主图变矮后颜色卡挤出边界。

---

## [1.1.0] - 2026-12-09

（回填。）

### 变更

- 口号改为「先脱敏，再上传。」；首屏两个按钮直接指向 Windows 和 macOS 安装包。
- 首页功能区重做：原来平铺的六项，改成三个旗舰功能（画框后全文统一处理、遮盖并替换、截取重组）加十五张卡片。
- 网站里的示例文档全部换成脚本生成的虚构内容，含虚构人物、单位、号码的截图一律压「虚构示例」角标；隐私说明页新增一节说明这个做法。
- 下载页的版本记录如实标注 v40.3.5「已撤回并删除，存在问题，请勿使用」；Windows 便携版改为以 `v40.3.7-windows` 标签单独发布，两个页面各加一条版本说明。

### 新增

- 「国内备用下载」占位，标「筹备中」。
- 三条常见问题：替换文字、AI 读到什么、截取结果能否继续处理。

### 修复

- 手机端逐屏核对，修正角标重叠、图片被裁、版本记录表过窄等几处窄屏问题。
- 第一版样例的字体处理方式会触发软件的导出隐患（遮罩右侧相邻字符被删）。样例重新生成，截图与导出件全部重拍并逐字核对。

---

## [1.0.0] - 2026-12-09

（回填。）

### 新增

- 第一版：设计计划书（封面、目录、十章正文、两个附录）和三页原型（首页、下载页、隐私说明）。
- 确定网站定位（让没听过这个软件的人两分钟内决定下载）、口号、视觉方向（纸、墨、印，加软件本身的信任蓝），
  以及「不加载任何第三方字体、脚本和统计代码」的做法。
