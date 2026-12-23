"""樹籍 CSV → trees.bin（供 index.html 的樹籍圖層與環域分析使用）。

用法： python -I tools/build_trees.py <csv路徑> <輸出資料夾> [擷取日期 YYYY-MM-DD]

trees.bin = zlib( uint32LE 檔頭長度 L | L bytes UTF-8 JSON（以空白補齊到 4 位元組對齊） | 分面資料 )
分面資料（小端序，各 n 筆，依序）：
  E  uint32  (TWD97 E - e0) * 10
  N  uint32  (TWD97 N - n0) * 10
  C  uint32  固碳量（來源值）* 10
  S  uint16  樹種索引（檔頭 species）
  D  uint16  胸徑 cm * 100
  H  uint16  樹高 m * 100
  G  uint8   生長狀況 1 良好 2 枯死 3 斷頭 4 不良 5 危木（0 未知）
"""
import array
import csv
import json
import math
import os
import struct
import sys
import zlib

SOURCE = '桃園市政府養護工程處「桃園市樹木普查資料庫」（https://itree.oram.gov.tw）'


def twd97(lon, lat):
    """WGS84 經緯度 → TWD97 TM2（EPSG:3826），與 index.html 的 TM.fwd 相同算式。"""
    a, f, k0, l0, fe = 6378137, 1 / 298.257222101, 0.9999, math.radians(121), 250000
    e2 = f * (2 - f)
    ep2, e4, e6 = e2 / (1 - e2), e2 * e2, e2 * e2 * e2
    a0 = 1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256
    a2 = 3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024
    a4 = 15 * e4 / 256 + 45 * e6 / 1024
    a6 = 35 * e6 / 3072
    ph, la = math.radians(lat), math.radians(lon)
    s, c, t = math.sin(ph), math.cos(ph), math.tan(ph)
    n = a / math.sqrt(1 - e2 * s * s)
    tt, cc, x1 = t * t, ep2 * c * c, (la - l0) * c
    m = a * (a0 * ph - a2 * math.sin(2 * ph) + a4 * math.sin(4 * ph) - a6 * math.sin(6 * ph))
    x = fe + k0 * n * (x1 + (1 - tt + cc) * x1 ** 3 / 6
                       + (5 - 18 * tt + tt * tt + 72 * cc - 58 * ep2) * x1 ** 5 / 120)
    y = k0 * (m + n * t * (x1 * x1 / 2 + (5 - tt + 9 * cc + 4 * cc * cc) * x1 ** 4 / 24
                           + (61 - 58 * tt + tt * tt + 600 * cc - 330 * ep2) * x1 ** 6 / 720))
    return x, y


def num(s, scale, limit):
    try:
        v = int(round(float(s) * scale))
    except ValueError:
        return 0
    return min(max(v, 0), limit)


def main(src, outdir, date='2026-12-23'):
    rows, skip = [], {'list_only': 0, 'no_coord': 0, 'out_of_range': 0}
    with open(src, encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            if r['source'] == 'list_only':
                skip['list_only'] += 1
                continue
            try:
                lon, lat = float(r['lon']), float(r['lat'])
            except ValueError:
                skip['no_coord'] += 1
                continue
            if not (120.9 <= lon <= 121.6 and 24.5 <= lat <= 25.2):
                skip['out_of_range'] += 1
                continue
            e, n = twd97(lon, lat)
            g = r['growingType']
            rows.append((e, n, num(r['carbonFixation'], 10, 0xFFFFFFFF), r['speciesName'].strip() or '未註明',
                         num(r['diameter'], 100, 0xFFFF), num(r['high'], 100, 0xFFFF),
                         int(g) if g in ('1', '2', '3', '4', '5') else 0))
    if not rows:
        raise SystemExit('沒有可用的樹籍資料')
    # 依 250 m 網格排序（利於壓縮）
    rows.sort(key=lambda r: (int(r[1] // 250), int(r[0] // 250), r[1], r[0]))
    e0 = int(min(r[0] for r in rows)) - 1
    n0 = int(min(r[1] for r in rows)) - 1
    count = {}
    for r in rows:
        count[r[3]] = count.get(r[3], 0) + 1
    species = sorted(count, key=lambda k: (-count[k], k))
    idx = {k: i for i, k in enumerate(species)}

    def plane(code, values):
        a = array.array(code, values)
        assert a.itemsize == {'I': 4, 'H': 2, 'B': 1}[code]
        if sys.byteorder == 'big':
            a.byteswap()
        return a.tobytes()

    body = b''.join([
        plane('I', (int(round((r[0] - e0) * 10)) for r in rows)),
        plane('I', (int(round((r[1] - n0) * 10)) for r in rows)),
        plane('I', (r[2] for r in rows)),
        plane('H', (idx[r[3]] for r in rows)),
        plane('H', (r[4] for r in rows)),
        plane('H', (r[5] for r in rows)),
        plane('B', (r[6] for r in rows)),
    ])
    head = json.dumps({'version': 1, 'n': len(rows), 'e0': e0, 'n0': n0, 'date': date, 'source': SOURCE,
                       'species': species}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    head += b' ' * (-len(head) % 4)
    out = os.path.join(outdir, 'trees.bin')
    with open(out, 'wb') as fh:
        fh.write(zlib.compress(struct.pack('<I', len(head)) + head + body, 9))
    print('株數 %d，樹種 %d，略過 %s，輸出 %s（%d bytes）' % (len(rows), len(species), skip, out, os.path.getsize(out)))


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
