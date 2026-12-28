"""農業部森林面圖層 GeoJSON → forest_*.bin（供 index.html 的森林圖層使用）。

用法： python -I tools/build_forest_layers.py <GeoJSON資料夾> <輸出資料夾> [取得日期 YYYY-MM-DD]

讀取 protection_forest、plantation、forest_type、forest_compartment 四個 .geojson（WGS84，
已依行政區切分，屬性含 district、area_ha）。林班層略去 area_ha < 1 的碎片（與鄰市界線不一致造成）。

輸出 = zlib( UTF-8 JSON )：{version, date, dataset, scale, fields:[欄位名…], features:[[屬性值…, 幾何]]}
幾何一律為 MultiPolygon：[多邊形][環] = [x0, y0, dx1, dy1, …]（經緯度 × scale 之整數，首點為絕對值、其後為差值；
省略與首點重複的終點）。只輸出下列指定欄位。
"""
import json
import os
import sys
import zlib

SCALE = 100000
LAYERS = [
    # 輸入檔名, 輸出檔名, data.gov.tw 編號, 欄位, 篩選
    ('protection_forest', 'forest_protection.bin', 9928, ['pf_id', 'local_name', 'type', 'area_ha', 'district'], None),
    ('plantation', 'forest_plantation.bin', 173018,
     ['species', 'forest_year', 'year_ad', 'station', 'elev_low', 'elev_high', 'area_ha', 'district'], None),
    ('forest_type', 'forest_type.bin', 57873, ['type_name', 'area_ha', 'district'], None),
    ('forest_compartment', 'forest_compartment.bin', 172388,
     ['working_circle', 'compartment', 'branch', 'area_ha', 'district'], lambda p: p['area_ha'] >= 1),
]


def ring(coords):
    pts = [(int(round(x * SCALE)), int(round(y * SCALE))) for x, y in (c[:2] for c in coords)]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    out, px, py = [], 0, 0
    for x, y in pts:
        out += [x - px, y - py]
        px, py = x, y
    return out


def geometry(g):
    polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    if g['type'] not in ('Polygon', 'MultiPolygon'):
        raise SystemExit('不支援的幾何類型：%s' % g['type'])
    return [[ring(r) for r in poly] for poly in polys]


def main(indir, outdir, date='2026-12-24'):
    total = 0
    for name, out_name, dataset, fields, keep in LAYERS:
        with open(os.path.join(indir, name + '.geojson'), encoding='utf-8') as fh:
            feats = json.load(fh)['features']
        rows = [[f['properties'].get(k) for k in fields] + [geometry(f['geometry'])]
                for f in feats if keep is None or keep(f['properties'])]
        data = json.dumps({'version': 1, 'date': date, 'dataset': dataset, 'scale': SCALE, 'fields': fields,
                           'features': rows}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        out = os.path.join(outdir, out_name)
        with open(out, 'wb') as fh:
            fh.write(zlib.compress(data, 9))
        total += os.path.getsize(out)
        print('%s：%d / %d 筆，%d bytes' % (out_name, len(rows), len(feats), os.path.getsize(out)))
    print('合計 %d bytes' % total)


if __name__ == '__main__':
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
