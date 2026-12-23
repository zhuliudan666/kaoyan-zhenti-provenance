# -*- coding: utf-8 -*-
import os, json
import numpy as np
import cv2
import blocks as B

WORK = B.WORK
OUT = os.path.join(WORK, 'sheets')
os.makedirs(OUT, exist_ok=True)
import glob
allb = {}
for _bf in sorted(glob.glob(os.path.join(WORK, 'blocks*.json'))):
    if os.path.basename(_bf) == 'blocks_cache.json':
        continue
    for _k, _v in json.load(open(_bf, encoding='utf-8')).items():
        if isinstance(_v, list) and (_k not in allb or len(_v) > len(allb[_k])):
            allb[_k] = _v

def page_col(pp):
    img = B.render(pp)
    arr = allb[str(pp)]
    tiles = []
    for i, b in enumerate(arr):
        h = b['y1'] - b['y0']
        x0 = max(0, b['x0'] - 16); x1 = min(img.shape[1], b['x1'] + int(2.6 * h) + 10)
        crop = img[max(0, b['y0'] - 12):b['y1'] + 12, x0:x1]
        crop = cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR)
        s = 1.45
        crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
        canvas = np.full((crop.shape[0] + 16, crop.shape[1] + 96, 3), 255, np.uint8)
        canvas[8:8 + crop.shape[0], 90:90 + crop.shape[1]] = crop
        cv2.putText(canvas, '#%d' % i, (4, crop.shape[0] // 2 + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 220), 2, cv2.LINE_AA)
        tiles.append(canvas)
    w = max([t.shape[1] for t in tiles] + [360])
    top = np.full((46, w, 3), 255, np.uint8)
    cv2.putText(top, 'P%d (pdf %d)  n=%d' % (pp - 7, pp, len(arr)), (6, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (20, 20, 20), 2, cv2.LINE_AA)
    col = [top]
    y = 0
    for t in tiles:
        if t.shape[1] < w:
            t = np.hstack([t, np.full((t.shape[0], w - t.shape[1], 3), 255, np.uint8)])
        col.append(t)
    return np.vstack(col)

if __name__ == '__main__':
    pages = sorted(int(k) for k in allb)
    sheets = [pages[i:i + 2] for i in range(0, len(pages), 2)]
    for si, pair in enumerate(sheets):
        cols = [page_col(pp) for pp in pair]
        H = max(c.shape[0] for c in cols)
        cols = [np.vstack([c, np.full((H - c.shape[0], c.shape[1], 3), 255, np.uint8)]) for c in cols]
        sheet = np.hstack([cols[0], np.full((H, 12, 3), 230, np.uint8), cols[1]] + ([np.full((H, 12, 3), 230, np.uint8), cols[2]] if len(cols) > 2 else []))
        if si % 3 == 0:
            pass
        fn = os.path.join(OUT, 'sheet_%02d_%s.png' % (si + 1, '-'.join('p%d' % p for p in pair)))
        cv2.imwrite(fn, sheet)
        print(fn, sheet.shape)
