---
name: kaoyan-zhenti-provenance
description: 为考研数学真题制作「历年原型题溯源」HTML 页面：把某年某卷（数一/数二/数三，22 道题）逐题回到《考研数学真题一本通（1987—2026）》找主原型与其余同源原型、写答案与难度点评，生成带筛选、双向跳转和“其余原型题干原书截图”的交互页面，可发布为在线链接。触发词：真题溯源、原型题、历年原型题、找原型题、数一/数二/数三真题溯源、年份+卷种+真题溯源。
agent_created: true
---

# 考研数学真题原型题溯源

把一份考研数学真题（通常 22 题：选择 10 + 填空 6 + 解答 6）做成一份自包含 HTML《XX 年数X真题原型题溯源》。核心是：**每道 2027 题 → 找到同一本分类真题书里的“主原型”（完整题干）+ 若干“其余原型”（题号/年份/分值/页码），并给其余原型逐条附上原书题干裁剪图。**

## 总原则

- **每份卷子独立成篇**：数一、数二、数三是独立工作，写评价/点评/交付说明时不拿另一卷作比较，也不引用另一卷的数据。
- **页码口径**：书页码 = PDF 页 − 7（`pdf = book + 7`）；卡片写书页码 `Pxx`。
- **原型优先真题**：主原型优先选同构（同问法/同结构）的真题，其次兼顾近年/卷种；所有题干、答案、点评必须落到原书/原题可核对，不编数字。
- **难度刻度**：★ 送分 / ★★ 基础 / ★★★ 中档 / ★★★★ 较难 / ★★★★★ 压轴（通常无 ★★★★★）。`diff` 存 1–5，`dlabel` 存中文标签。
- **其余原型数量**：每题 4–8 条（`others` 列表），宁准勿滥；每条要在原书上逐条核过 `例号/年份/分值/页码`。

## 环境与路径

- 参考书：`E:\考研辅导\真题分类\27版（87-26年真题）考研数学真题分类一本通.pdf`（343 页，PDF 第 1 页为封面；PDF 页 = 书页 + 7）。
- 待溯源试卷：如 `E:\考研辅导\数一27\27考研真题(数学一).pdf`（3 页，有文字层但公式乱序，必须渲染成图来读）。
- 工作目录：当前项目根目录（保存 `template.html`、`build_data*.py`、`ocr/`、`blocks*.json`、`page_maps*.json`、`stems*/`、成品 HTML）。
- 依赖：Python 3 + `pymupdf`、`numpy`、`cv2`、`rapidocr_onnxruntime`（OCR）、`playwright`（截图验收）。Windows Git Bash 下用 `cd "D:/..."`（别用 `$((p-7))` 处理带前导 0 的页码）。
- 脚本环境变量：`KAOYAN_BOOK_PDF`（默认 `E:\考研辅导\真题分类\27版（87-26年真题）考研数学真题分类一本通.pdf`）、`KAOYAN_WORK`（默认当前目录）。

## 流程

### Phase 0 读卷（得到 22 道题的准确题面）

1. 用 pymupdf 把试卷 PDF 每页 `dpi=190` 渲染成 PNG，按纵向切 3 段（约 `0–780 / 740–1520 / 1480–H`，留重叠），逐段 `ViewImage` 读题；题干/选项关键区域再局部裁剪放大。
2. 记下每题：`kind`（选择/填空/解答）、`score`、`chapter`、`topic`、`stem`（LaTeX）、`opts`（选择题 4 项）、`answer`、`review`（关键步骤 + 易错点）。
3. 自己先把 22 题做一遍，答案和解析要经得起核对。

### Phase 1 找原型

1. OCR 书（若工作区没有 `ocr/txt/pNNN.txt`）：`python scripts/ocr_book.py --pdf "$KAOYAN_BOOK_PDF" --out ocr`。OCR 只做**粗定位**（年份/例号/关键词），公式会乱码，不能直接抄。
2. 按章节范围检索候选（逐行正则搜 `ocr/txt/pNNN.txt`，行格式 `y<TAB>x<TAB>text`）。先看书目录定位章节，再看该节例题清单（年份+分值+题干片段）。
3. 选 1 条主原型 + 4–8 条其余原型，覆盖“同问法/同结构”的年份。用 `scripts/qcrop.py <pdf页> <例号> out.png [块序号]` 裁出候选原书整题（含选项），`ViewImage` 读图，**以图为准**核对例号、年份、分值，再转写 LaTeX 题干。
4. 同页可能有两轮例号（不同小节各自从例1编号）。OCR 的例号可能把 `例D/例②/例2]` 认错，匹配不上时看 contact sheet 人工定块序号。
5. 写 `tie`（同构点）：一句话讲清“本题与 2027 题的共同考点 + 共同动作”。

### Phase 2 组数据 & 生成页面

- 复制 `assets/template.html`（改标题/卷种等静态文案）到工作区；按 `references/data_schema.md` 写 `build_data_<卷>.py`。
- 每题 `main`：`no / meta / stem / tie`；`others` 为 `(例号, 年份卷种, 分值, P页码)`，顺序即展示顺序。
- 生成时把 `questions + stats + stems` 序列化进模板 `/*__DATA__*/` 占位，输出成品 HTML（如 `2027数一真题原型题溯源.html`）。
- Playwright 校验：`card` 数 = 22、`#sumList .pimg img` 数 = 其余原型数、`katex-error` = 0、无裸 `$`、`pageerror` 为空，筛选/收起展开/双向跳转可用。

### Phase 3 其余原型题干截图（文末汇总区）

1. 用 `scripts/blocks.py` 的 `detect(pdf页)` 检测每页的“黑底白字 例N 胶囊”标签块（左栏黑色实心块 + 白底数字框；块按 `y0` 排序）。
2. 对新页生成 contact sheet（每块带 #序号，2 页一张），`ViewImage` 读出 `{块序号: 例号}` 写进 `page_maps*.json`；注意页内换节会重新从 1 编号（如 7,8,9,1,2…）。
3. 合并映射后跑 `scripts/make_stems.py`（`stems_config.json` 可配 `cont` 跨页、`picks` 多解歧义）：
   - 切块上界 = 标签块 `y0 − 14`；下界 = 与下一块间空白行带中点（无则下一块 `y0 − 8`）；最后一题切到 `content_bottom + 10`。
   - 去页脚：页底 `y0 > 0.90H` 且行带横向跨度 `< 200px` 的窄块（页码）。
   - 跨页续接：仅当本题是全页最后一块、且下一页顶部确有续行时加 `cont[key] = 下一页pdf页`；续接片取下一页首块之前、页眉之后的行带（行带间距 ≤32px，遇大空白/下一个标签停）。逐条人工看，宁缺毋错。
4. 质检：`<80px` 短题与页尾块拼 QA sheet 看；跨页题单独看；发现截断或混入下题就修映射/`cont`。
5. `stems*/` 的 JPG 以 base64 data URI 内嵌进 payload 的 `stems`（key = `例号|年份|分值|页码`，与 `others` 元组 join('|') 一致）。

### Phase 4 发布与交付

- 本地交付：`present_files` 打开成品 HTML。
- 公开发布（用户明确说“公开/发链接”时）：
  1. 成品复制到 `site_xx/index.html`，`</head>` 前插入统计脚本 `<script async src="https://cdn.jsdelivr.net/npm/@tencent-ai/workbuddy-analytics@latest/lib/analytics.global.js"></script>`。
  2. `workbuddy_sites_deploy`：`action=deploy, language=static, entryHtml=index.html, userAskedToPublish=true, directory=<site_xx>, appName=<中文名>, domainPrefix=<kaoyan-mathX-2027>`。
  3. curl 回读确认标题/图片数/统计脚本都在；`present_files` 只传返回的 `.genie` 路径；回复给链接并用粗体写 **前往「设置—数据管理—应用」中管理。**

## 资源导航

- `assets/template.html`：成品模板（筛选条、题卡、难度/年份图、文末汇总带题干截图、收起展开、双向锚点、跳转自动复位筛选）。改 `title/h1/hero` 年份卷种与 KPI 文案即可复用。
- `scripts/ocr_book.py`：整本书 OCR（140dpi + RapidOCR，输出 `ocr/txt/pNNN.txt`）。
- `scripts/blocks.py`：例N胶囊块几何检测（`render`, `detect`, `block_of`）。
- `scripts/qcrop.py`：按 pdf 页 + 例号/块序号 裁单题 PNG。
- `scripts/make_sheets.py`：页→块索引对照 sheet。
- `scripts/make_stems.py`：批量裁其余原型题干 + manifest（读 `page_maps.json`、`stems_config.json`）。
- `references/BOOK_NOTES.md`：该书章节页码、OCR 坑、选原型与点评写法。
- `references/data_schema.md`：数据结构、统计口径、校验脚本示例。

## 底线

- 年份、分值、页码、例号、答案以原书截图/原卷为准；不确定就回看原图，不编造。
- “共 N 条 / 近五年 X 条”等数字从数据自动算，不手写死数。
- 公开发布是外部动作，用户明确要求时才做。
