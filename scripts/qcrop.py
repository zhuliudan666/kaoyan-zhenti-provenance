# -*- coding: utf-8 -*-
"""qcrop.py PDFPAGE 例号 OUT [IDX]：按标签块裁出单个例题图（PNG，原分辨率约 200dpi 宽 1000+）"""
import sys, os, re, json
import numpy as np, cv2
import blocks as B

WORK = B.WORK
CACHE = os.path.join(WORK, 'blocks_cache.json')
_cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}

def get_blocks(pp):
    k = str(pp)
    if k not in _cache:
        _cache[k] = B.detect(pp)
        json.dump(_cache, open(CACHE, 'w', encoding='utf-8'))
    return sorted(_cache[k], key=lambda b: b['y0'])

def find_idx(pp, num):
    lines = B.read_txt(pp)
    sc = 200 / 140.0
    cands = []
    for y, x, t in lines:
        t = t.strip()
        if not t.startswith('例'):
            continue
        m = re.match(r'例\s*([0-9lIO\[\]\(\)D?①-⑩]{1,3})', t)
        if not m:
            continue
        tok = m.group(1)
        d = re.sub(r'\D', '', tok)
        if d and int(d) == num:
            cands.append(y * sc)
    bl = get_blocks(pp)
    if not bl:
        return None
    if cands:
        y = cands[0]
        best = min(range(len(bl)), key=lambda i: abs((bl[i]['y0'] + bl[i]['y1']) / 2 - y))
        return best
    return None

def crop_block(pp, idx):
    img = B.render(pp)
    bl = get_blocks(pp)
    b = bl[idx]
    H, W = img.shape
    # footer/content bottom via runs
    rows = (img[:, 70:W - 55] < 150).sum(axis=1) > 8
    ys = np.where(rows)[0]
    # runs
    rr = []
    if len(ys):
        s = p = ys[0]
        for y in ys[1:]:
            if y - p <= 3: p = y
            else: rr.append((int(s), int(p))); s = p = y
        rr.append((int(s), int(p)))
    rr = [r for r in rr if r[0] > H * 0.05 and r[1] < H - 5]
    cbot = int(H * 0.94)
    while rr:
        y0, y1 = rr[-1]
        sub = img[y0:y1 + 1, 70:W - 55]
        cols = np.where((sub < 150).any(axis=0))[0] + 70
        if y0 > H * 0.90 and cols.max() - cols.min() < 200:
            rr.pop(); continue
        cbot = y1; break
    top = max(0, b['y0'] - 14)
    later = [x for x in bl if x['y0'] > b['y0'] + 5]
    if later:
        lo, hi = b['y1'] + 4, min(H - 5, later[0]['y0'] + 40)
        best = None; y = lo
        while y < hi:
            if not rows[y]:
                s = y
                while y < hi and not rows[y]: y += 1
                if y - s >= 8: best = (s, y)
            else: y += 1
        bottom = (best[0] + best[1]) // 2 if best else later[0]['y0'] - 8
    else:
        bottom = cbot + 10
    sub = img[top:bottom, :]
    ink = (sub < 150).sum(axis=0)
    xs = np.where(ink > 2)[0]
    xs = xs[(xs > 30) & (xs < W - 30)]
    x0, x1 = (int(xs.min()) - 16, int(xs.max()) + 16) if len(xs) else (0, W)
    x0 = max(0, x0); x1 = min(W, x1)
    crop = img[top:bottom, x0:x1]
    # 限制最宽 1400，便于查看
    if crop.shape[1] > 1400:
        sc = 1400.0 / crop.shape[1]
        crop = cv2.resize(crop, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    return crop

if __name__ == '__main__':
    pp = int(sys.argv[1]); num = int(sys.argv[2]); out = sys.argv[3]
    if len(sys.argv) > 4:
        idx = int(sys.argv[4])
    else:
        idx = find_idx(pp, num)
    bl = get_blocks(pp)
    if idx is None:
        print('no idx; blocks y0:', [(i, b['y0']) for i, b in enumerate(bl)])
        sys.exit(1)
    crop = crop_block(pp, idx)
    cv2.imwrite(out, crop)
    print('saved', out, crop.shape, 'page', pp, 'bookP', pp - 7, 'idx', idx, 'block', bl[idx])
