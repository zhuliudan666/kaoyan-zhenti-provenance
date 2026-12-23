# -*- coding: utf-8 -*-
"""整本参考书 OCR：逐页渲染 140dpi + RapidOCR，输出 <out>/pages/pNNN.png 与 <out>/txt/pNNN.txt（每行 y<TAB>x<TAB>text）。
用法: python ocr_book.py --pdf BOOK.pdf --out ocr [--dpi 140] [--workers 8] [--pages 1-343]
说明: 只为“粗定位”（年份/例号/关键词）。公式符号会乱码，一切以原图为准。
"""
import os, argparse, time
import pymupdf
from multiprocessing import Pool

_doc = None; _ocr = None

def init(pdf, dpi):
    global _doc, _ocr
    import pymupdf as _p
    from rapidocr_onnxruntime import RapidOCR
    _doc = _p.open(pdf)
    _ocr = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)

def work(args):
    i, out, dpi = args
    txt_path = os.path.join(out, 'txt', f'p{i+1:03d}.txt')
    if os.path.exists(txt_path) and os.path.getsize(txt_path) > 0:
        return i
    img_path = os.path.join(out, 'pages', f'p{i+1:03d}.png')
    if not os.path.exists(img_path):
        pix = _doc[i].get_pixmap(dpi=dpi)
        pix.save(img_path)
    res, _ = _ocr(img_path)
    lines = []
    if res:
        for box, txt, score in res:
            y = sum(p[1] for p in box) / 4.0
            x = min(p[0] for p in box)
            lines.append((y, x, txt))
    lines.sort(key=lambda t: (round(t[0] / 14.0), t[1]))
    with open(txt_path, 'w', encoding='utf-8') as f:
        for y, x, t in lines:
            f.write(f'{int(y)}\t{int(x)}\t{t}\n')
    return i

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--pdf', default=os.environ.get('KAOYAN_BOOK_PDF', r'E:\考研辅导\真题分类\27版（87-26年真题）考研数学真题分类一本通.pdf'))
    ap.add_argument('--out', default='ocr')
    ap.add_argument('--dpi', type=int, default=140)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--pages', default='')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'pages'), exist_ok=True)
    os.makedirs(os.path.join(a.out, 'txt'), exist_ok=True)
    n = pymupdf.open(a.pdf).page_count
    if a.pages:
        lo, hi = a.pages.split('-'); rng = list(range(int(lo) - 1, int(hi)))
    else:
        rng = list(range(n))
    t0 = time.time()
    with Pool(a.workers, initializer=init, initargs=(a.pdf, a.dpi)) as pool:
        for k, i in enumerate(pool.imap_unordered(work, [(i, a.out, a.dpi) for i in rng])):
            if (k + 1) % 20 == 0:
                print('done', k + 1, round(time.time() - t0, 1), flush=True)
    print('ALL DONE', len(rng), round(time.time() - t0, 1))
