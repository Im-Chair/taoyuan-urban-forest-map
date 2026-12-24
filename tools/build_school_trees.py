"""校園樹木 CSV → school_trees.bin（供 index.html 的校園樹木圖層與環域分析使用）。

用法： python -I tools/build_school_trees.py <csv路徑> <輸出資料夾> [取得日期 YYYY-MM-DD]

school_trees.bin = zlib( uint32LE 檔頭長度 L | L bytes UTF-8 JSON（以空白補齊到 4 位元組對齊） | 分面資料 )
檔頭：version, n, e0, n0, date, source, species[樹種名稱], schools[[校名, 行政區]], notes[備註（第 0 筆為空字串）]
分面資料（小端序，各 n 筆，依序）：
  E  uint32  (TWD97 E - e0) * 10
  N  uint32  (TWD97 N - n0) * 10
  K  uint16  學校索引（檔頭 schools）
  S  uint16  樹種索引（檔頭 species）
  M  uint16  備註索引（檔頭 notes；0 = 無備註）
"""
import array
import collections
import csv
import importlib.util
import json
import os
import struct
import sys
import zlib

SOURCE = '教育部校園樹木資訊平台（https://edutreemap.moe.edu.tw/trees/）'


def load_twd97():
    """座標轉換沿用 build_trees.py 的 twd97（python -I 不會自動把腳本資料夾加入匯入路徑）。"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build_trees.py')
    spec = importlib.util.spec_from_file_location('build_trees', path)
    mod = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(mod)
    return mod.twd97


def main(src, outdir, date='2026-12-24'):
    twd97 = load_twd97()
    rows, skip = [], {'no_coord': 0, 'out_of_range': 0}
    with open(src, encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            try:
                lon, lat = float(r['lon']), float(r['lat'])
            except ValueError:
                skip['no_coord'] += 1
                continue
            if not (120.9 <= lon <= 121.6 and 24.5 <= lat <= 25.2):
                skip['out_of_range'] += 1
                continue
            e, n = twd97(lon, lat)
            note = r['note'].strip()
            rows.append((e, n, r['school_id'], r['species_name'].strip() or '未註明',
                         '' if note == '無' else note, r['school_name'].strip(), r['district'].strip()))
    if not rows:
        raise SystemExit('沒有可用的校園樹木資料')
    # 依 250 m 網格排序（利於壓縮）
    rows.sort(key=lambda r: (int(r[1] // 250), int(r[0] // 250), r[1], r[0]))
    e0 = int(min(r[0] for r in rows)) - 1
    n0 = int(min(r[1] for r in rows)) - 1

    def table(values):
        count = collections.Counter(values)
        return sorted(count, key=lambda k: (-count[k], k))

    info = {r[2]: [r[5], r[6]] for r in rows}
    ids = sorted(info)
    species = table(r[3] for r in rows)
    notes = [''] + table(r[4] for r in rows if r[4])
    ik = {k: i for i, k in enumerate(ids)}
    isp = {k: i for i, k in enumerate(species)}
    inote = {k: i for i, k in enumerate(notes)}

    def plane(code, values):
        a = array.array(code, values)
        assert a.itemsize == {'I': 4, 'H': 2}[code]
        if sys.byteorder == 'big':
            a.byteswap()
        return a.tobytes()

    body = b''.join([
        plane('I', (int(round((r[0] - e0) * 10)) for r in rows)),
        plane('I', (int(round((r[1] - n0) * 10)) for r in rows)),
        plane('H', (ik[r[2]] for r in rows)),
        plane('H', (isp[r[3]] for r in rows)),
        plane('H', (inote[r[4]] for r in rows)),
    ])
    head = json.dumps({'version': 1, 'n': len(rows), 'e0': e0, 'n0': n0, 'date': date, 'source': SOURCE,
                       'species': species, 'schools': [info[k] for k in ids], 'notes': notes},
                      ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    head += b' ' * (-len(head) % 4)
    out = os.path.join(outdir, 'school_trees.bin')
    with open(out, 'wb') as fh:
        fh.write(zlib.compress(struct.pack('<I', len(head)) + head + body, 9))
    print('株數 %d，學校 %d，樹種 %d，備註 %d，略過 %s，輸出 %s（%d bytes）'
          % (len(rows), len(ids), len(species), len(notes) - 1, skip, os.path.basename(out), os.path.getsize(out)))


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
