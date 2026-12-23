# 数据结构与构建口径

## 题目对象（D 列表元素）

```python
q(id=1, kind='选择', score=5, mod='高数', chapter='一元函数积分学',
  topic='主考点 · 方法/陷阱', diff=2, dlabel='基础', answer='B',
  stem=r'''2027 题干 LaTeX（可含 <br>、$$...$$、\begin{cases}）''',
  opts=[r'''A. ...''', r'''B. ...''', r'''C. ...''', r'''D. ...'''],   # 填空/解答为 None 或省略
  review=r'''点评：关键步骤 + 易错点，KaTeX 可用 $...$''',
  main=dict(no='例88', meta='2020-3 · 4分 · P86',
            stem=r'''主原型完整题干（含选项，可用 <div class="optgrid"><span>A. …</span>…</div>）''',
            tie=r'''同构点：一句话讲清共同考点+共同动作'''),
  others=[('例18','2013-2','4分','P35'), ...])   # 4–8 条：(例号, 年份卷种, 分值, P书页)
```

- `id` 1..22 连续，顺序=卷面题号；`mod ∈ {'高数','线代','概率'}`（模板按此上色）。
- `kind ∈ {'选择','填空','解答'}`；选择题必须给 `opts` 四项和 `answer`（A/B/C/D）；填空/解答 `answer` 写结果或“证明题（见点评）”。
- `meta` 与 `others` 的年份卷种写法：`2020-3`、`2018-1,2,3`、`2018-1,3`、`1987-3`，`1970-1` 等一律 `YYYY-卷种`。
- `review` 里可用 `<br>` 分段；不要把 `'''` 三个单引号写进内容（如三阶导写 `f^{(3)}` 代替 `f'''`）。
- 复用/修订时如改了 `others` 的页码或例号，同时重跑截图流水线，保证 key 一致。

## 构建脚本模板

```python
import os, re, json, copy, base64
BASE = os.path.dirname(os.path.abspath(__file__))
# ... 组装 D（22 项） ...
assert len(D) == 22

allrefs = []
for x in D:
    m = re.match(r'(\d{4})-([0-9,]+)', x['main']['meta'])
    year, paper = int(m.group(1)), m.group(2)
    allrefs.append((x['main']['no'], x['main']['meta'], x['main']['no'], 'main', x['mod'], year, '3' in paper.split(',')))
    for (no, yr, sc, pg) in x['others']:
        year = int(yr.split('-')[0]); paper = yr.split('-')[1]
        allrefs.append((no, yr, no, 'other', x['mod'], year, '3' in paper.split(',')))
stats = dict(total=len(allrefs), unique=len(set(r[0]+'|'+r[1] for r in allrefs)),
             s3=sum(1 for r in allrefs if r[6]),
             years=(min(r[5] for r in allrefs), max(r[5] for r in allrefs)),
             recent=sum(1 for r in allrefs if r[5] >= 2022),
             bymod={k: sum(1 for r in allrefs if r[4] == k) for k in ['高数','线代','概率']},
             byyear={}, diff={k: sum(1 for x in D if x['diff'] == k) for k in range(1,6)})
for r in allrefs: stats['byyear'][r[5]] = stats['byyear'].get(r[5], 0) + 1
ans = {}
for x in D:
    if x['kind'] == '选择': ans[x['answer']] = ans.get(x['answer'], 0) + 1
stats['ans'] = ans

# 其余原型题干 base64 内嵌（key = '|'.join(others 元组)）
stems = {}
man = os.path.join(BASE, 'stems_manifest.json')
if os.path.exists(man):
    for k, v in json.load(open(man, encoding='utf-8')).items():
        fp = os.path.join(BASE, 'stems', v['file'])
        if os.path.exists(fp):
            stems[k] = 'data:image/jpeg;base64,' + base64.b64encode(open(fp,'rb').read()).decode()

payload = dict(questions=D, stats=stats, stems=stems)
js = json.dumps(payload, ensure_ascii=False).replace('</', '<\\/')
tpl = open(os.path.join(BASE, 'template.html'), encoding='utf-8').read()
out = tpl.replace('/*__DATA__*/', 'const PAYLOAD = ' + js + ';')
open(os.path.join(BASE, '2027数X真题原型题溯源.html'), 'w', encoding='utf-8').write(out)
print('written', len(out), stats)
```

## 模板需替换的静态文案（复制 `assets/template.html` 后）

- `<title>`、`.kicker`（`2027 考研数学（X）· 真题溯源`）、`<h1>`（`2027 数X真题的"前世"`）。
- hero `.sub` 里的"数学（三）"→"数学（X）"、KPI 文案 `2027 数三真题（选择10 / 填空6 / 解答6）`。
- `.srcbar` 的来源说明（数三卷/PDF 版）、footer 第 3 条"2027 题面"来源说明。
- 汇总区标题可留 `附 · 其余原型题汇总`。动态数字（kTotal、kTotalLab、kS3、kCover、count 等）全由 JS 从 `PAYLOAD.stats` 现算，不需改。

## 模板行为（验收要覆盖）

- 顶部筛选条：科目（全部/高数/线代/概率）+ 难度（全部/★–★★/★★★/★★★★），显示"显示 n / 22 题"。
- 题卡：右列主原型（`main.stem`+`tie`）+ 其余原型 chips；**chip 是链接** `#sp<idx>` 指到文末汇总对应条目。
- 文末汇总：按 `pg` 升序分组（左 `P.xx` 页标），每条 = 标题行（例号/年份/分值/→第 N 题）+ 题干截图（`stems[key]`，无则只显示标题）；科目筛选；`收起题干/展开题干` 按钮；点条目跳 `#q<id>` 题卡（若被筛选隐藏先复位），条目标题可闪黄框；从题卡 chip 跳汇总时若汇总被筛/被收起会自动复位并展开。
- 图片懒加载 `loading="lazy"`，`alt` 为例号+年份+题干。

## 验收脚本（Playwright）

```python
from playwright.sync_api import sync_playwright
import pathlib
url = pathlib.Path('2027数X真题原型题溯源.html').resolve().as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True)
    pg = b.new_page(viewport={'width': 1280, 'height': 900}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url, wait_until='load', timeout=60000); pg.wait_for_timeout(3000)
    print('errs', errs, 'cards', pg.locator('.card').count(),
          'katex-error', pg.evaluate("document.querySelectorAll('.katex-error').length"),
          'imgs', pg.locator('#sumList .pimg img').count(), 'cnt', pg.inner_text('#sumCnt'))
    # 断言: cards==22；imgs == len(all others)；katex-error==0；errs==[]
    # 再测: #stemToggle 收起/展开；#q2 a.chip 跳汇总、#sumList .pitem 跳题卡；科目筛选隐藏/复位
```

- 截图看点：题卡左右两栏、主原型长公式换行、汇总区图片清晰、移动端（390×844）截图。
- 最终大小：约 50–60KB（纯文本版）/ 2.5–3.5MB（内嵌 100+ 张题干图版）。

## 发布后的固定回复要求

- 给链接；粗体写 **前往「设置—数据管理—应用」中管理。**
- `present_files` 只传发布返回的 `.wbapp_*.genie`（连同回复说明由 `deploy` 返回的 message/guidance 决定）；不要把 HTML、脚本等一起塞进 present_files。
