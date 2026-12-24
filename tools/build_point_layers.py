"""受保護樹木、空氣品質淨化區、喬木觀察紀錄 CSV → protected_trees.json、air_zones.json、tree_observations.json（供 index.html 的點位圖層使用）。

用法： python -I tools/build_point_layers.py <受保護樹木csv> <淨化區csv> <觀察紀錄csv> <輸出資料夾> [取得日期 YYYY-MM-DD]

受保護樹木、觀察紀錄 CSV 為 UTF-8（含 BOM）；淨化區 CSV 為 cp950，「經緯度」欄為「緯度,經度」。
輸出格式： {version, date, source, fields:[欄位名…], points:[[值…], …]}；前兩欄固定為 lon、lat（WGS84）。
只輸出下列指定欄位；受保護樹木的 address 欄不輸出（部分為私人住宅門牌）。
tree_observations.json 一個座標一列：[lon, lat, [[樹種索引, 日期, 授權索引, GBIF occurrence key], …]]，
另有 species:[[中文名, 學名]…]、licenses:[…]；高公局紀錄的 GBIF key 為空字串。
"""
import csv
import json
import os
import sys

PROT_SOURCE = '桃園市政府農業局「桃園市受保護樹木資料」'
AIR_SOURCE = '桃園市政府環境保護局（空氣品質淨化區）'


def coord(lon, lat):
    x, y = float(lon), float(lat)
    if not (120.9 <= x <= 121.6 and 24.5 <= y <= 25.2):
        raise SystemExit('座標超出桃園市範圍：%s, %s' % (lon, lat))
    return [x, y]


def protected_rows(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            yield coord(r['lon'], r['lat']) + [r[k].strip() for k in
                                               ('tree_id', 'species', 'district', 'height_m', 'dbh_m', 'girth_m')]


def air_rows(path):
    with open(path, encoding='cp950', newline='') as fh:
        for r in csv.DictReader(fh):
            lat, lon = r['經緯度'].split(',')
            yield coord(lon, lat) + [r[k].strip() for k in
                                     ('公園名稱', '淨化區類型', '維護管理單位', '座落位置地址', '核定面積')]


OBS_SOURCE = '交通部高速公路局「國道植物生態調查資料」、GBIF（CC0、CC BY 4.0、CC BY-NC 4.0）'


def observations(path):
    species, licenses, places = [], [], {}
    with open(path, encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            sp = [r['zh_name'].strip(), r['scientific_name'].strip()]
            lic = r['license'].strip()
            if sp not in species:
                species.append(sp)
            if lic not in licenses:
                licenses.append(lic)
            key = r['record_id'].strip() if r['source'] == 'GBIF' else ''
            if r['source'] == 'GBIF' and not key.isdigit():
                raise SystemExit('GBIF record_id 不是數字：%s' % key)
            places.setdefault(tuple(coord(r['lon'], r['lat'])), []).append(
                [species.index(sp), r['date'].strip(), licenses.index(lic), key])
    for records in places.values():
        records.sort(key=lambda x: x[1], reverse=True)   # 新的在前
    rows = [list(k) + [v] for k, v in places.items()]
    return rows, {'species': species, 'licenses': licenses, 'records': sum(map(len, places.values()))}


def write(outdir, name, date, source, fields, rows, extra=None):
    rows = list(rows)
    if not rows:
        raise SystemExit('%s：沒有資料' % name)
    out = os.path.join(outdir, name)
    with open(out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(dict({'version': 1, 'date': date, 'source': source, 'fields': fields, 'points': rows}, **(extra or {})),
                  fh, ensure_ascii=False, separators=(',', ':'))
        fh.write('\n')
    print('%s：%d 筆，%d bytes' % (name, len(rows), os.path.getsize(out)))


def main(prot, air, obs, outdir, date='2026-12-24'):
    write(outdir, 'protected_trees.json', date, PROT_SOURCE,
          ['lon', 'lat', 'id', 'species', 'district', 'height', 'dbh', 'girth'], protected_rows(prot))
    rows, extra = observations(obs)
    write(outdir, 'tree_observations.json', date, OBS_SOURCE, ['lon', 'lat', 'records'], rows, extra)
    print('觀察紀錄 %d 筆' % extra['records'])
    write(outdir, 'air_zones.json', date, AIR_SOURCE,
          ['lon', 'lat', 'name', 'type', 'unit', 'address', 'area'], air_rows(air))


if __name__ == '__main__':
    if len(sys.argv) not in (5, 6):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
