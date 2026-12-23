# kaoyan-zhenti-provenance

WorkBuddy 技能：考研数学真题「历年原型题溯源」。

给定某年数一/数二/数三真题与《27版（87-26年真题）考研数学真题分类一本通》，为该卷 22 道题逐题找到：
- 1 条主原型（完整题干、年份卷种、分值、书页）
- 4–8 条其余原型（题号 + 原书题干裁剪截图）
- 每题答案与难度点评

并生成一份可筛选、可双向跳转、可收起题干的自包含 HTML；文末「其余原型题汇总」按书页分组并附原书题干截图。

详见 `SKILL.md`；实现细节与踩坑记录见 `references/`，可复用脚本见 `scripts/`。

## 目录

- `SKILL.md` — 技能入口与完整流程
- `assets/template.html` — 成品 HTML 模板
- `scripts/ocr_book.py` — 整本参考书 OCR 建索引
- `scripts/blocks.py` — 例N胶囊标签几何检测
- `scripts/qcrop.py` — 单题原书裁剪
- `scripts/make_sheets.py` — 页→块对照 sheet
- `scripts/make_stems.py` — 批量裁其余原型题干
- `references/BOOK_NOTES.md` — 参考书结构、OCR/裁图/跨页坑
- `references/data_schema.md` — 数据结构、统计口径与验收脚本
