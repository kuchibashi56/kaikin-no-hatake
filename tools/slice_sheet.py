# 3×3 などに並べて作ってもらった1枚の画像を、1個ずつに切り分ける。
#
#   python tools/slice_sheet.py sheet.png ore iron cuore copper steel charcoal glass clay brick
#   python tools/slice_sheet.py sheet.png 低木 … --out img/node
#
# 置き場所は種別ごとに分ける。アイテムと採取場所で同じ名前（stone など）が
# あるため、ひとつの入れ物に混ぜると上書きしてしまう。
#   img/item/<名前>.png   物・道具・設備・住民
#   img/node/<名前>.png   採取場所
#   img/area/<名前>.png   エリア
#   img/seed/<名前>.png   種
#
# 名前は左上から右へ、上の段から順に並べる。IMAGE_PROMPTS.md の
# 枠に書いてある順そのまま。
#
# やっていること
#   1. 背景でない所がどの帯に並んでいるかを縦横それぞれ測る
#   2. 帯と帯の真ん中で切る（等分しない）
#   3. 升目ごとに、背景でない所を探して切り詰める
#   4. 正方形の背景に中央で置き直し、決めた大きさに縮める
#
# 等分しないのは、絵が上に寄って描かれることがあるため。
# 6個の絵でも下に余白が残り、半分で切ると段の境目が
# 絵の真ん中を通ってしまう。帯の数が合わないときは等分に戻し、
# そうしたことを画面に出す。
#
# 切り詰めたくないときは --no-trim。背景が別の色のときは --bg '#000000'。

import argparse
import math
import os
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit('Pillow が入っていません。 python -m pip install Pillow')

BG = '#14110e'


def hex2rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def profile(im, bg, tol, axis):
    """背景でない点の数を、軸ごとに数える"""
    w, h = im.size
    px = im.load()
    out = []
    rng = range(h) if axis == 'y' else range(w)
    oth = range(w) if axis == 'y' else range(h)
    for i in rng:
        c = 0
        for j in oth:
            r, g, b = (px[j, i] if axis == 'y' else px[i, j])[:3]
            if (abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])) > tol:
                c += 1
        out.append(c)
    return out


def bands(vals, floor, minlen):
    """中身のある区間。短すぎる出っ張りは数えない"""
    res, st = [], None
    for i, v in enumerate(vals):
        if v > floor and st is None:
            st = i
        elif v <= floor and st is not None:
            if i - st > minlen:
                res.append((st, i))
            st = None
    if st is not None and len(vals) - st > minlen:
        res.append((st, len(vals)))
    return res


def cuts(im, bg, tol, axis, want, full):
    """帯と帯の真ん中で切る線。帯の数が合わなければ None"""
    small = im.resize((max(1, im.size[0] // 8), max(1, im.size[1] // 8)), Image.LANCZOS)
    vals = profile(small, bg, tol, axis)
    other = small.size[0] if axis == 'y' else small.size[1]
    # 1/8 に縮めた上で、8点（元の64px）より短い出っ張りは数えない。
    # 手持ちの13枚をこの値で測ったとき、12枚すべてで段と列の数が合った
    bs = bands(vals, max(2, other // 40), 8)
    if len(bs) != want:
        return None, len(bs)
    k = 8 if axis == 'y' else 8
    edges = [0]
    for a, b in zip(bs, bs[1:]):
        edges.append(int((a[1] + b[0]) / 2.0 * k))
    edges.append(full)
    return edges, len(bs)


def content_box(im, bg, tol):
    """背景でない所を囲む枠。見つからなければ None"""
    px = im.load()
    w, h = im.size
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y][:3]
            if (abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2])) > tol:
                if x < x0:
                    x0 = x
                if y < y0:
                    y0 = y
                if x > x1:
                    x1 = x
                if y > y1:
                    y1 = y
    if x1 < 0:
        return None
    return (x0, y0, x1 + 1, y1 + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sheet', help='まとめて作ってもらった1枚の画像')
    ap.add_argument('names', nargs='+', help='左上から読む順の名前')
    ap.add_argument('--cols', type=int, default=3)
    ap.add_argument('--rows', type=int, default=0, help='既定は名前の数から決める')
    ap.add_argument('--out', default='img/item')
    ap.add_argument('--size', type=int, default=256, help='1枚の出来上がりの辺')
    ap.add_argument('--pad', type=float, default=0.10, help='周囲の余白の割合')
    ap.add_argument('--bg', default=BG)
    ap.add_argument('--tol', type=int, default=24, help='背景と見なす色の幅')
    ap.add_argument('--no-trim', action='store_true')
    ap.add_argument('--force', action='store_true', help='あるファイルを上書きする')
    a = ap.parse_args()

    bg = hex2rgb(a.bg)
    rows = a.rows or int(math.ceil(len(a.names) / float(a.cols)))
    if rows * a.cols < len(a.names):
        sys.exit('名前が %d 個あるのに %d×%d にしか入りません'
                 % (len(a.names), a.cols, rows))

    im = Image.open(a.sheet).convert('RGB')
    W, H = im.size
    xs, nx = cuts(im, bg, a.tol, 'x', a.cols, W)
    ys, ny = cuts(im, bg, a.tol, 'y', rows, H)
    how = '帯を見て'
    if xs is None or ys is None:
        how = '等分で（帯 横%d 縦%d で数が合わなかった）' % (nx, ny)
        xs = [W * c // a.cols for c in range(a.cols + 1)]
        ys = [H * r // rows for r in range(rows + 1)]
    print('%s %d×%d を %d列×%d段 に %s分けます'
          % (os.path.basename(a.sheet), W, H, a.cols, rows, how))

    if not os.path.isdir(a.out):
        os.makedirs(a.out)

    exist = [n for n in a.names if os.path.exists(os.path.join(a.out, n + '.png'))]
    if exist and not a.force:
        sys.exit('もうあるので止めました（--force で上書き）: ' + ' '.join(exist))

    empty = []
    for i, name in enumerate(a.names):
        c, r = i % a.cols, i // a.cols
        cell = im.crop((xs[c], ys[r], xs[c + 1], ys[r + 1]))
        note = ''
        if not a.no_trim:
            box = content_box(cell, bg, a.tol)
            if box is None:
                empty.append(name)
                note = '  ← 背景だけでした'
            else:
                cell = cell.crop(box)

        # 正方形の背景に中央で置き直す
        inner = int(a.size * (1 - a.pad * 2))
        cell.thumbnail((inner, inner), Image.LANCZOS)
        out = Image.new('RGB', (a.size, a.size), bg)
        out.paste(cell, ((a.size - cell.size[0]) // 2,
                         (a.size - cell.size[1]) // 2))
        p = os.path.join(a.out, name + '.png')
        out.save(p)
        print('  %-10s %s%s' % (name, p, note))

    print('%d 枚を %s に書き出しました' % (len(a.names), a.out))
    if empty:
        print('中身が無かった升目: %s' % ' '.join(empty))
        print('列数や段数が合っていないか、画像の並びが違うかもしれません。')


if __name__ == '__main__':
    main()
