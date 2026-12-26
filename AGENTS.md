# AGENTS.md

**给所有会改动这个项目的人和 AI 助手看的规则。动手之前请读完（约 5 分钟）。**
规则约束的是文件放在哪里、怎么留下记录、怎么提交，不约束具体怎么写、怎么设计。

---

## 1. 这个项目是什么

PrivacyGuard（脱敏卫士）的官网，一个纯静态的小网站，共四页。

| 页面 | 文件 | 说明 |
|---|---|---|
| 首页 | `site/index.html` | 介绍、效果演示、功能、下载 |
| 下载页 | `site/download.html` | 两个平台的安装包、校验值、首次打开说明、国内下载 |
| 更新记录 | `site/updates.html` | 软件更新、跨行对比、历史发布与开发记录 |
| 隐私说明 | `site/privacy.html` | 网站自身的隐私说明（不进搜索引擎） |

- 线上地址：<https://lizilaywer.github.io/privacyguard-site/>
- 仓库：<https://github.com/lizilaywer/privacyguard-site>（**公开仓库**）
- 软件本体在另一个仓库 `lizilaywer/PrivacyGuard`。**本仓库里不放、也不改软件代码。**
- 官网单独维护：软件仓库那边的对话不处理网站的修改，这里也不改软件。两边各有各的 AI 助手记忆，只保留共用的那部分。
- 本仓库的内容与软件一样采用 **GNU GPL v3** 许可，全文在 `LICENSE`，授权范围写在 `README.md` 的「许可」一节。
  随之而来的一条：**商业字体的衍生文件不能放进仓库**（比如从系统字体裁出来的小字体），需要的在本机重新生成。
- 没有构建工具、没有第三方依赖，改完即发布。

项目 owner 是汪立（执业律师，软件的独立开发者），不是专业程序员，靠 AI 助手维护这个网站。
所以他通常会同时让几个 AI 助手、在几台电脑上改这个项目——这份规则就是为这种协作方式准备的。

## 2. 五条底线

1. **公开仓库，放进去的全世界都看得到。** 真实案卷、内部文档、密钥、本机路径、个人隐私，
   一律不进仓库。拿不准就不要放，先问用户。`tools/check_site.py` 会拦常见的几类，但它拦不住全部。
2. **不删别人的东西。** 删除、移动、改名、覆盖任何一个“不是你这次新建的文件”之前，先查来历：
   `git log --oneline -- 路径`、`CHANGELOG.md`、`docs/DEVLOG.md`。
   觉得已经过时的文件，移到 `archive/<日期-原因>/`，不要直接删；拿不准就先留着并告诉用户。
   **“清理”“整理”类的要求，默认只列清单、不动手，等用户确认。**
3. **没有记录的改动不算完成。** 每次改动 = 一条 `CHANGELOG.md` 条目 + 一次 Git 提交；
   过程里有决定、有踩坑、或者没做完，再写一条 `docs/DEVLOG.md`。下一个人（或下一个 AI）
   靠这些知道你改了什么、为什么改，才不会把你的改动当成垃圾清掉。
4. **推送就是发布。** `git push` 到 `main` 之后一两分钟，线上就换成新内容了。提交可以随时做；
   推送之前必须通过检查（见第 5 节第 3 步）。
5. **对外和不可逆的动作先问用户。** 包括：改版本号、下载地址、校验值这类对外的承诺；
   打标签；删除网上的东西；改仓库设置。永远不做的事：强制推送、改写已经推送过的历史。

## 3. 文件放哪里（只有这些位置）

| 目录 | 放什么 | 进仓库 | 发布到线上 |
|---|---|---|---|
| `site/` | 网站本身。**只有这个目录会发布** | 是 | **是** |
| `tools/` | 生成、检查、截图的脚本（`local.env` 除外） | 是 | 否 |
| `capture/` | 软件实拍原图、虚构样例文档、导出结果、素材清单 | 部分 | 否 |
| `docs/` | 操作手册 `HANDBOOK.md`、开发记录 `DEVLOG.md` | 是 | 否 |
| `docs/internal/` | 设计计划书及其源文件、AI 记忆交接包（内部内容） | **否** | 否 |
| `preview/` | 验收截图、计划书插图（过程文件） | 否 | 否 |
| `archive/` | 淘汰文件的留档（只读的历史） | 否 | 否 |

新文件先想清楚属于哪一类再落盘：

- 会出现在网站上的 → `site/`
- 脚本 → `tools/`
- 给协作者看的说明和记录 → `docs/` 或根目录的 `CHANGELOG.md`
- 只是过程中的截图、探测图、临时文件 → `preview/` 或 `capture/_` 开头的目录（都不进仓库）
- **不要在根目录随手放文件。**

`capture/` 里进仓库的只有 `raw/`、`samples/`（不含 `_fonts/`）、`export/`、`asset_provenance.json`、
`manifest.json`、`stage_geometry.json`。完整的忽略规则见 `.gitignore`，每个目录的细节见 `docs/HANDBOOK.md`。

## 4. 开工前（每次都做，两分钟）

```bash
git status              # 工作区应当是干净的
git pull --ff-only      # 拿到别人（或别的 AI）刚推送的改动
```

- `git status` 不干净，说明有人改了还没提交。**不要清理、不要暂存（stash）、不要还原。**
  先在 `docs/DEVLOG.md` 里找有没有说明；找不到就问用户。
- 读 `CHANGELOG.md` 最上面的一两条，知道最近改了什么。要动别人的东西，再翻对应的 `docs/DEVLOG.md`。

## 5. 一次修改的标准流程

1. **改**（按第 6 节分清哪些能直接改、哪些要先改来源）
2. **本地预览**：在 `site/` 目录里起一个本地服务，用浏览器打开看
   ```bash
   cd site && python -m http.server 8765 --bind 127.0.0.1
   # 浏览器打开 http://127.0.0.1:8765/index.html
   ```
3. **检查**（Python 3.9 及以上即可，不需要安装任何包；在项目根目录运行）
   ```bash
   python tools/check_site.py        # 必须“全部通过”，否则不要推送
   ```
   改了样式或版式，还要在浏览器里按桌面宽度（1440）和手机宽度（390）各看一遍改动的位置。
4. **记录**：在 `CHANGELOG.md` 最上面加一条（格式见该文件开头的说明）。
5. **提交并推送**（规则见第 7 节）。推送后打开线上地址确认已经更新。

## 6. 哪些文件不能直接改

下面这些是**生成的**。直接改输出文件，下次有人重新生成时就会丢：

| 输出 | 来源 | 要改应该改哪里 |
|---|---|---|
| `site/assets/data/releases.json` | `tools/sync_releases.py`（每半小时同步正式包和软件主分支的版本日志） | 不手改；要变的是软件仓库的发布 |
| 两个下载区的 `data-rel`、下载页版本表与更新记录时间线 | `tools/sync_releases.py` 和 `tools/release_pages.py` | 先改生成器，按手册 4.4 重新生成并检测 |
| 首页 `<!-- 功能 -->` 到 `<!-- /功能 -->` 之间的内容 | `tools/frag_features.html` + `python tools/splice.py` | 改 `tools/frag_features.html`，再运行 `python tools/splice.py` |
| `site/assets/img/` 里的 `.webp`、`logo.png`、`wx-qrcode.png`、`apple-touch-icon.png`、`favicon.ico` | `tools/build_assets.py`（来自 `capture/` 和软件仓库） | 重跑截图流水线，见 `docs/HANDBOOK.md` |
| `capture/manifest.json`、`asset_provenance.json`、`stage_geometry.json` | `tools/capture_ui.py` / `tools/build_assets.py` | 同上 |
| `docs/internal/` 里的计划书 `.docx` / `.pdf` | `docs/internal/plan.json` + `tools/docx/build.sh` | 改 `plan.json` 再重建 |

`splice.py` 会把两个标记**之间**的内容整段替换掉，所以这两个 HTML 注释必须一直紧贴着功能区的前后，
中间不能放别的东西。

另外两条：

- **改了 `site/assets/css/site.css` 之后运行 `python tools/bump_cache.py css`；改了 `site.js` 之后运行
  `python tools/bump_cache.py js`。** 这会给四个页面的缓存键加一，否则访问者看到的还是旧文件。
- 两个页面里重复的内容必须保持一致：国内网盘地址、两个安装包的下载链接和 SHA-256、
  macOS 首次打开的提示。`check_site.py` 会核对前两项，第三项靠自觉。

## 7. 提交规范

**在 `main` 上直接提交。** 这是一个小项目，不做长期的平行分支。改动很大时可以先开 `work/<主题>` 分支，
合并进 `main` 后删掉。

提交信息的格式：

```text
类型(范围): 一句话说清改了什么

为什么改、改完有什么影响。一句话能说清时可以省略。

Assisted-by: 用的工具和模型
```

- **类型**：`feat` 新增功能或区块｜`content` 文字、图片、链接｜`fix` 修错｜`style` 样式调整｜
  `docs` 文档和记录｜`tools` 脚本｜`ci` 自动流程｜`chore` 其他杂项
- **范围**：`site`｜`tools`｜`docs`｜`ci`｜`repo`
- **`Assisted-by`** 一行让后来的人知道这是哪个助手做的，回查时找得到上下文。
  人自己改的就不写这一行。
- 一次提交只做一件事，不同主题分开提交。
- 提交前看一眼 `git status` 和 `git diff --cached`，确认没有带进不该公开的文件。

推送被拒绝（说明别人刚推送过）：`git pull --rebase`，解决冲突后再推。**不要强推。**

**网站版本号**：改动攒成一个新的网站版本时，在 `CHANGELOG.md` 里加上版本号，并打一个标签
`site-vX.Y.Z`。主版本号用于重排版式，次版本号用于新增区块或页面，末位用于文字和细节的调整。

## 8. 本机配置

每台电脑的路径都不一样，所以本机的路径集中写在一个不进仓库的文件里：

```bash
cp tools/local.env.example tools/local.env    # 然后按这台电脑的情况修改
```

里面有 PrivacyGuard 源码仓库的位置、用哪个 Python、LibreOffice 在哪里等。
只改网站文字不需要配置这些；重拍截图和重建计划书才需要，见 `docs/HANDBOOK.md`。

## 9. 需要一直记住的事实

- 网站里的示例文档、截图里出现的人名、单位、地址、号码**全部是脚本生成的虚构内容**，
  并压了“虚构示例”角标（PDF 的演示写作“扫描件虚构示例”，Word 那张仍写“虚构示例”）。换配图也只能用虚构样例，真实案卷永远不进网站、不进仓库。
- 给网站截软件的图，只能渲染软件自己的窗口（`QWidget.grab()`），**不要抓整个屏幕**，
  也不要触发软件里的「取色遮罩」功能（它会截整个屏幕）。
- 安装包不放在网站里，都指向软件仓库的 GitHub Releases。国内网盘是备用线路，
  网盘上的 Windows 包是重新压缩过的，校验值与 GitHub 版不同，页面上要分开写清楚。
- 做完一件事要向用户汇报实际情况：做了什么、验证了什么、没验证什么、还剩什么要用户决定。

## 10. 更多

- 怎么做各种常见修改、截图流水线、环境依赖、换电脑怎么办：`docs/HANDBOOK.md`
- 每次改动的清单：`CHANGELOG.md`
- 为什么这样改、踩过的坑、没做完的事：`docs/DEVLOG.md`
- **AI 助手第一次接手这个项目**：本机如果有 `docs/internal/ai-memory/`（不进仓库），那是 2026-12-10 之前
  做这个网站时留下的经验，按主题分成了几个文件。请读一遍，把仍然适用的存进你自己的记忆；
  发现过时的内容直接改掉或删掉。此后网站的记忆由网站自己的对话维护，不再写回软件那一侧。
