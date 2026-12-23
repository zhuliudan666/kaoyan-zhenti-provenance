# -*- coding: utf-8 -*-
"""批量裁出“其余原型题”的题干截图（每张含标签+题干+选项，跨页题可拼接），输出 stems/*.jpg 与 manifest。
用法:
  python make_stems.py --data build_data.py --maps page_maps.json --out stems --manifest stems_manifest.json [--config stems_config.json]
输入:
  --data     数据脚本（定义 D 列表，元素含 others=[(例号,年份,分值,'P页码'),...], mod），脚本前缀在 `assert len(D)` 前执行
  --maps     页映射 JSON: {"pdf页": {"块序号": 例号}}；多份文件可用逗号分隔，后者覆盖前者
  --blocks   块 JSON 文件（默认工作区 blocks*.json 合并，页面键为 str(pdf页)，值为 detect() 的块数组）
  --config   可选 {"cont": {key: 下一页pdf页}, "picks": {key: 块序号}}（key = 例号|年份|分值|页码）
环境: KAOYAN_BOOK_PDF, KAOYAN_WORK（默认当前目录）
"""
import os, sys, json, glob, argparse
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blocks as B

WORK = B.WORK

def load_targets(data_path):
    import importlib.util
    sys.path.insert(0, os.getcwd())
    spec = importlib.util.spec_from_file_location('_kaoyan_data', os.path.abspath(data_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = []
    for x in mod.D:
        for (no, yr, sc, pg) in x['others']:
            out.append(dict(qid=x['id'], no=no, yr=yr, sc=sc, pg=pg, mod=x['mod']))
    return out

# ---------- 图像几何 ----------
_img = {}
def page_img(pp):
    if pp not in _img:
        _img[pp] = B.render(pp)
    return _img[pp]

def ink_rows(img):
    H, W = img.shape
    return (img[:, 70:W - 55] < 150).sum(axis=1) > 8

def runs_of(mask, gap=2):
    ys = np.where(mask)[0]
    out = []
    if len(ys) == 0: return out
    s = ys[0]; p = ys[0]
    for y in ys[1:]:
        if y - p <= gap + 1: p = y
        else: out.append((int(s), int(p))); s = p = y
    out.append((int(s), int(p)))
    return out

def content_bottom(img):
    H, W = img.shape
    rr = [r for r in runs_of(ink_rows(img), 3) if r[0] > H * 0.06 and r[1] < H - 5]
    while rr:
        y0, y1 = rr[-1]
        sub = img[y0:y1 + 1, 70:W - 55]
        cols = np.where((sub < 150).any(axis=0))[0] + 70
        if y0 > H * 0.90 and cols.max() - cols.min() < 200:   # 页脚（窄）
            rr.pop(); continue
        return y1
    return int(H * 0.94)

def x_span(img, y0, y1):
    rows = img[y0:y1, :]
    xs = np.where((rows < 150).sum(axis=0) > 2)[0]
    xs = xs[(xs > 30) & (xs < img.shape[1] - 30)]
    if len(xs) == 0: return 0, img.shape[1]
    return int(xs.min()), int(xs.max())

def crop_region(img, y0, y1, padx=16):
    H, W = img.shape
    y0 = max(0, int(y0)); y1 = min(H, int(y1))
    x0, x1 = x_span(img, y0, y1)
    return img[y0:y1, max(0, x0 - padx):min(W, x1 + padx)]

def cut_between(img, cur_y1, next_y0):
    """在当前块底部与下一标签之间找最靠下的空白行带，取中点切割。"""
    H = img.shape[0]; rows = ink_rows(img)
    lo, hi = int(cur_y1) + 4, min(H - 5, int(next_y0) + 40)
    best = None; y = lo
    while y < hi:
        if not rows[y]:
            s = y
            while y < hi and not rows[y]: y += 1
            if y - s >= 8: best = (s, y)
        else: y += 1
    return (best[0] + best[1]) // 2 if best else int(next_y0) - 8

def continuation_piece(img2, b1_y0, gap_max=32):
    """下一页顶部、首个标签块之前的续接内容；无则 None。"""
    H = img2.shape[0]
    rr = [r for r in runs_of(ink_rows(img2), 3) if r[1] > 105]      # 去页眉
    pre = [r for r in rr if r[1] < b1_y0 - 4]
    if not pre: return None
    top = pre[0][0] - 10; bot = pre[0][1]
    for r in pre[1:]:
        if r[0] - bot <= gap_max: bot = r[1]
        else: break
    return crop_region(img2, top, bot + 10)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--maps', required=True)
    ap.add_argument('--blocks', default='')
    ap.add_argument('--out', default='stems')
    ap.add_argument('--manifest', default='stems_manifest.json')
    ap.add_argument('--config', default='stems_config.json')
    ap.add_argument('--jpgq', type=int, default=72)
    a = ap.parse_args()
    OUT = os.path.join(WORK, a.out)
    os.makedirs(OUT, exist_ok=True)
    MAPY = {}
    for mf in a.maps.split(','):
        d = json.load(open(os.path.join(WORK, mf) if not os.path.isabs(mf) else mf, encoding='utf-8'))
        for pk, pv in d.items():
            MAPY.setdefault(int(pk), {}).update({int(i): v for i, v in pv.items()})
    files = a.blocks.split(',') if a.blocks else sorted(glob.glob(os.path.join(WORK, 'blocks*.json')))
    blocks = {}
    for bf in files:
        bf = bf if os.path.isabs(bf) else os.path.join(WORK, bf)
        if not os.path.exists(bf): continue
        d = json.load(open(bf, encoding='utf-8'))
        for pk, pv in d.items():
            if isinstance(pv, list) and (pk not in blocks or len(pv) > len(blocks[pk])):
                blocks[pk] = pv
    for k in blocks: blocks[k] = sorted(blocks[k], key=lambda b: b['y0'])
    cfg = {}
    if a.config and os.path.exists(os.path.join(WORK, a.config)):
        cfg = json.load(open(os.path.join(WORK, a.config), encoding='utf-8'))
    CONT = cfg.get('cont', {}); PICKS = cfg.get('picks', {})

    T = load_targets(a.data)
    manifest = {}; miss = []; info = []
    for k, t in enumerate(T):
        n = int(t['no'][1:]); pg = int(t['pg'][1:]); pp = pg + 7
        key = '|'.join([t['no'], t['yr'], t['sc'], t['pg']])
        m = MAPY.get(pp, {})
        idxs = [i for i, v in m.items() if v == n]
        if len(idxs) != 1:
            if key in PICKS: idxs = [int(PICKS[key])]
            else: miss.append((k, key, 'idx', idxs)); continue
        idx = idxs[0]
        blks = blocks.get(str(pp), [])
        if idx >= len(blks): miss.append((k, key, 'noblock')); continue
        b = blks[idx]; img = page_img(pp); H, W = img.shape
        cbot = content_bottom(img)
        top = b['y0'] - 14
        later = [x for x in blks if x['y0'] > b['y0'] + 5]
        bottom = cut_between(img, b['y1'], later[0]['y0']) if later else cbot + 10
        pieces = [crop_region(img, top, bottom)]
        if key in CONT:
            pp2 = int(CONT[key]); img2 = page_img(pp2)
            b1 = blocks[str(pp2)][0]
            pc = continuation_piece(img2, b1['y0'])
            if pc is not None and pc.shape[0] > 10: pieces.append(pc)
        wmax = max(p.shape[1] for p in pieces); gap = 16
        out_h = sum(p.shape[0] for p in pieces) + gap * (len(pieces) - 1)
        canvas = np.full((out_h, wmax), 255, np.uint8); y = 0
        for p in pieces:
            canvas[y:y + p.shape[0], 0:p.shape[1]] = p; y += p.shape[0] + gap
        sc = 1000.0 / canvas.shape[1]
        if abs(sc - 1) > 0.02:
            canvas = cv2.resize(canvas, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        fn = 's%03d_%s.jpg' % (k, t['no'].replace('例', 'ex'))
        cv2.imwrite(os.path.join(OUT, fn), canvas, [cv2.IMWRITE_JPEG_QUALITY, a.jpgq])
        manifest[key] = dict(file=fn, w=int(canvas.shape[1]), h=int(canvas.shape[0]), n=len(pieces))
        info.append(dict(k=k, key=key, qid=t['qid'], pp=pp, idx=idx, ny0=b['y0'], ny1=b['y1'], bottom=bottom, cbot=cbot, last=not later, h=int(canvas.shape[0])))
    json.dump(manifest, open(os.path.join(WORK, a.manifest), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(info, open(os.path.splitext(os.path.join(WORK, a.manifest))[0] + '_info.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('total', len(T), 'done', len(manifest), 'miss', miss)
    sus = [i for i in info if i['last'] or i['h'] < 80 or i['h'] > 560]
    print('check visually (last/short/tall):', len(sus))
    for i in sus: print(' ', i['key'], 'pp', i['pp'], 'h', i['h'], 'last', i['last'])
