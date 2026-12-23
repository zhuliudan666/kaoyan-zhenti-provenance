# -*- coding: utf-8 -*-
"""几何检测书页左栏的“例N”胶囊标签块（黑底“例”块 + 白底数字框），不依赖 OCR。
用法: python blocks.py 43 44 ...   # 输出每页块列表 JSON
环境变量: KAOYAN_BOOK_PDF 参考书 PDF；KAOYAN_WORK 工作目录（默认当前目录）
"""
import os, sys, json
import numpy as np
import cv2
import pymupdf

PDF = os.environ.get('KAOYAN_BOOK_PDF', r'E:\考研辅导\真题分类\27版（87-26年真题）考研数学真题分类一本通.pdf')
WORK = os.environ.get('KAOYAN_WORK', os.getcwd())
DOC = pymupdf.open(PDF)
DPI = 200

def render(pdfpage_no, dpi=DPI):
    pix = DOC[pdfpage_no - 1].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width).copy()

def read_txt(pdfpage_no):
    out = []
    p = os.path.join(WORK, 'ocr', 'txt', f'p{pdfpage_no:03d}.txt')
    with open(p, encoding='utf-8') as f:
        for ln in f:
            y, x, t = ln.rstrip('\n').split('\t', 2)
            out.append((int(y), int(x), t.strip()))
    return out

def block_of(img, y0, y1, bl, search_w=300):
    """判断行块是否为“例N”胶囊：行块内有一段宽约 1.0~2.6 倍行高的实心黑块。"""
    h = y1 - y0
    if h < 22 or h > 70:
        return None
    xr = img[y0:y1, bl:bl + search_w]
    black = (xr < 95).mean(axis=0)
    ink = (xr < 170).mean(axis=0)
    xs = np.where(ink > 0.05)[0]
    if len(xs) == 0 or xs[0] > 140:
        return None
    s = int(xs[0])
    sm = np.convolve(black, np.ones(9, np.float32) / 9.0, 'same')
    mask = sm > 0.16
    j = s; last = s; gap = 0
    while j < len(mask) and j < s + 3.0 * h:
        if mask[j]:
            last = j; gap = 0
        else:
            gap += 1
            if gap > 4:
                break
        j += 1
    w = last - s + 1
    if not (0.95 * h <= w <= 2.6 * h):
        return None
    return (bl + s, bl + last)

def body_left_of(lines):
    xs = [x for y, x, t in lines if not t.startswith('例') and x > 100]
    if not xs:
        return 150
    hist = {}
    for x in xs:
        k = round(x / 4.0)
        hist[k] = hist.get(k, 0) + 1
    k = max(hist, key=lambda a: hist[a])
    return int(k * 4)

def detect(pdfpage_no):
    img = render(pdfpage_no)
    lines = read_txt(pdfpage_no)
    sc = DPI / 140.0
    body_left = body_left_of(lines)
    H, W = img.shape
    bl = max(int((body_left - 112) * sc), int(W * 0.02))
    br = int((body_left + 8) * sc)
    band = img[:, bl:br]
    dark = (band < 140).sum(axis=1)
    rows = dark > 6
    runs = []
    y = 0
    while y < H:
        if rows[y]:
            y0 = y
            while y < H and (rows[y] or (y + 5 < H and rows[y:y + 6].any())):
                y += 1
            if 22 <= y - y0 <= 70 and y0 > H * 0.045 and y < H * 0.975:
                runs.append((y0, y))
        else:
            y += 1
    blocks = []
    for (y0, y1) in runs:
        bb = block_of(img, y0, y1, bl)
        if bb:
            blocks.append(dict(y0=int(y0), y1=int(y1), x0=int(bb[0]), x1=int(bb[1])))
    return blocks

if __name__ == '__main__':
    pages = [int(a) for a in sys.argv[1:]]
    res = {}
    for pp in pages:
        res[str(pp)] = detect(pp)
    print(json.dumps(res))
