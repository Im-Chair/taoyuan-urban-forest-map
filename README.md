# taoyuan-urban-forest-map
桃園市都市林圖資套疊工具（試作）


## 樹籍圖層

- 資料來源：桃園市政府養護工程處「桃園市樹木普查資料庫」（https://itree.oram.gov.tw），2026-12-23 擷取，170,640 株（不含僅見於清單之列）。固碳量沿用來源值，單位與計算期間來源未註明。
- 重新產生：`python -I tools/build_trees.py <csv路徑> <輸出資料夾> [擷取日期]`（只用 Python 標準函式庫）。更新資料後，請同步修改 `index.html` 內寫死的株數與擷取日期（勾選框文字、`D.notes.splice` 那一則）。
- `trees.bin` 格式：zlib 壓縮；解壓後依序為 uint32（小端序）檔頭長度 L、L bytes 的 UTF-8 JSON（`version, n, e0, n0, date, source, species`，以空白補齊至 4 bytes 對齊），其後為各 n 筆的分面資料：
  - `E`、`N`：uint32，(TWD97 座標 − e0 或 n0) × 10
  - `C`：uint32，固碳量（來源值）× 10
  - `S`：uint16，樹種索引
  - `D`：uint16，胸徑 cm × 100
  - `H`：uint16，樹高 m × 100
  - `G`：uint8，生長狀況（1 良好、2 枯死、3 斷頭、4 不良、5 危木、0 未知）


## 校園樹木圖層

- 資料來源：教育部校園樹木資訊平台（https://edutreemap.moe.edu.tw/trees/），2026-12-24 取得，桃園市 273 校中 264 校有樹木點位，共 63,123 株。平台未載明授權條款，可否對外引用待向教育部確認。龍華科技大學等少數學校在平台地圖上點位不全。無樹高、胸徑資料。
- 重新產生：`python -I tools/build_school_trees.py <csv路徑> <輸出資料夾> [取得日期]`（只用 Python 標準函式庫，座標轉換沿用 `tools/build_trees.py`）。更新資料後，請同步修改 `index.html` 內寫死的校數、株數與取得日期。
- `school_trees.bin` 格式：zlib 壓縮；解壓後依序為 uint32（小端序）檔頭長度 L、L bytes 的 UTF-8 JSON（`version, n, e0, n0, date, source, species, schools, notes`，以空白補齊至 4 bytes 對齊），其後為各 n 筆的分面資料：
  - `E`、`N`：uint32，(TWD97 座標 − e0 或 n0) × 10
  - `K`：uint16，學校索引
  - `S`：uint16，樹種索引
  - `M`：uint16，備註索引（0 = 無備註）


## 受保護樹木、空氣品質淨化區圖層

- 受保護樹木：桃園市政府農業局「桃園市受保護樹木資料」，政府資料開放授權條款第1版，2026-12-24 取得，共 595 株。座標基準來源未註明，視為 WGS84。
- 空氣品質淨化區：桃園市政府環境保護局，政府資料開放授權條款第1版，2026-12-24 取得，共 158 處。核定面積單位來源未明示，照原值顯示。
- 重新產生：`python -I tools/build_point_layers.py <受保護樹木csv> <淨化區csv> <觀察紀錄csv> <輸出資料夾> [取得日期]`（只用 Python 標準函式庫）。更新資料後，請同步修改 `index.html` 內寫死的筆數與取得日期（`PL` 的 `label`、`D.notes.splice` 那一則）。
- `protected_trees.json`、`air_zones.json` 格式：`{version, date, source, fields, points}`，`points` 每列依 `fields` 排列，前兩欄為 `lon`、`lat`（WGS84）。受保護樹木不含地址欄。
- 新增其他點位圖層：產生同格式的 JSON，並在 `index.html` 的 `PL` 加一筆設定。


## 喬木觀察紀錄圖層（非單株普查）

交通部高速公路局「國道植物生態調查資料」（政府資料開放授權條款第1版）1,162 筆，以及 GBIF 植物出現紀錄 6,714 筆（CC BY-NC 4.0 6,053 筆、CC0 340 筆、CC BY 4.0 321 筆；主要來自 iNaturalist Research-grade Observations），2026-12-24 取得。只挑出喬木，是否為喬木含人工判斷；這是觀察紀錄，不是單株普查，沒有紀錄不代表沒有樹。標示 CC BY-NC 的紀錄不得作商業使用；每筆 GBIF 紀錄附原始連結。

本 repo 的 `tree_observations.json` 含 CC BY-NC 4.0 授權的紀錄，再利用時不得作商業使用，並須標示來源。

GBIF 來源資料集：

- [iNaturalist Research-grade Observations](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)
- [Alien plant presence dataset from the point-radius plot surveys in 2010-2015 in Taiwan](https://www.gbif.org/dataset/e1f3be55-9f45-474c-8374-502b236e0ad0)
- [台灣中油_生態地圖APP成果 The result of the ecological map APP from CPC Corporation Taiwan](https://www.gbif.org/dataset/c507b38c-4650-4db0-931d-43363f273578)
- [Pl@ntNet automatically identified occurrences](https://www.gbif.org/dataset/14d5676a-2c54-4f94-9023-1e8dcd822aa0)
- [Pl@ntNet observations](https://www.gbif.org/dataset/7a3679ef-5582-4aaa-81f0-8c2545cafc81)
- [A global database for the distributions of crop wild relatives](https://www.gbif.org/dataset/07044577-bd82-4089-9f3a-f4a9d2170b2e)

- 重新產生：與受保護樹木、淨化區同一支 `tools/build_point_layers.py`。更新資料後，請同步修改 `index.html` 內寫死的筆數、日期與資料集清單。
- `tree_observations.json`：一個座標一列 `[lon, lat, [[樹種索引, 日期, 授權索引, GBIF occurrence key], …]]`，另有 `species`（中文名、學名）與 `licenses`。
- 地圖在第 15 級以下併成方格顯示，放大後顯示各記錄點。
- GBIF 各筆紀錄的授權與原始頁面（`https://www.gbif.org/occurrence/<key>`）可在地圖點選視窗與環域匯出清單中查看。


## 已蒐集但沒有座標、未上圖的資料

兩份皆為政府資料開放授權條款第1版；植樹年份來源未註明；縣市名稱為改制前寫法。

### 僑務委員會「愛臺十二建設-綠色造林」植栽統計

來源：https://data.gov.tw/dataset/7029 （桃園相關 6 列）

| 計畫名稱 | 區域說明 | 植栽面積（平方公尺） | 喬木 | 灌木 |
|---|---|---|---|---|
| 大溪慈湖造林計畫 | - | 4608 | 145 | 0 |
| 桃園縣龜山棒球場公家樹育成計畫 | - | 10000 | 1500 | 0 |
| 桃園縣南崁溪河岸公園公家樹計畫（第一期） | - | 36000 | 249 | 0 |
| 桃園縣南崁溪河岸公園公家樹計畫（第三期） | 龜山鄉 | 3000 | 77 | 10600 |
| 桃園縣南崁溪河岸公園公家樹計畫（第三期） | 桃園市 | 20000 | 185 | 33090 |
| 桃園縣南崁溪河岸公園公家樹計畫（第三期） | 蘆竹鄉 | 5000 | 112 | 6910 |

### 僑務委員會「海外僑胞百校植樹愛臺灣計畫」植栽統計

來源：https://data.gov.tw/dataset/7030 （含「桃園」11 列）

| 提案單位 | 需求學校 | 植栽面積（平方公尺） | 喬木 | 灌木 |
|---|---|---|---|---|
| 桃園縣政府 | 自強國中 | 863.64 | 2 | 250 |
| 桃園縣政府 | 大崗國小 | 22 | 5 | 0 |
| 桃園縣政府 | 經國國中 | 20000 | 400 | 600 |
| 桃園縣政府 | 過嶺國中 | 210 | 42 | 0 |
| 桃園縣政府 | 樹林國小 | 50 | 0 | 970 |
| 桃園縣政府 | 草漯國中 | 70 | 1250 | 0 |
| 桃園縣政府 | 保生國小 | 315 | 17 | 427 |
| 桃園縣政府 | 仁和國小 | 3000 | 29 | 0 |
| 桃園縣政府 | 雙龍國小 | 1000 | 30 | 0 |
| 桃園縣政府 | 文欣國小 | 500 | 43 | 774 |
| 桃園縣政府 | 四維國小 | 909 | 31 | 3877 |


## 森林面圖層（農業部林業及自然保育署）

| 圖層 | 資料集 | 版本 | 網站資料檔 |
|---|---|---|---|
| 保安林 | [全臺保安林分布概略圖（9928）](https://data.gov.tw/dataset/9928) | 1151 | `forest_protection.bin` |
| 國有林造林地 | [國有林造林地籍圖（173018）](https://data.gov.tw/dataset/173018) | 1141 | `forest_plantation.bin` |
| 林型分布 | [第四次森林資源調查全島森林林型分布圖（57873）](https://data.gov.tw/dataset/57873) | 清單日期 2025-02-13 | `forest_type.bin` |
| 國有林林班界 | [國有林事業區林班地籍圖（172388）](https://data.gov.tw/dataset/172388) | 1147 | `forest_compartment.bin` |

授權：政府資料開放授權條款－第1版。下載日期：2026-12-24。已依桃園市 13 區裁切（跨區多邊形切開），四層預設不顯示，勾選時才載入。

已知限制：

- 僅供示意，不能作為地籍、管制或面積認定依據。
- 林型圖為全國尺度調查、邊界經 25 m 簡化，不適合宗地層級判讀（其餘三層簡化容差 5 m）。
- 林班界是由地籍宗地合併而來，未保留宗地編號，不是官方林班圖；略去面積未滿 1 公頃的 12 個碎片（與鄰市界線不一致造成），網站顯示 107 塊。
- 造林地僅含國有林造林地；海拔上下限皆為 0 代表未填。
- 點選顯示的面積是簡化前的數字，且為該行政區內的部分。
- 環域分析的森林面積以 10 m 像元中心由簡化後的多邊形計算。
- 各資料的調查與更新年份不同，不宜直接相互比較。
- 「可計算圖層」中的保安林與本節保安林來源相同（概略圖 1151），前者用於敏感區占比，本節圖層用於查看各號保安林屬性。

重新產生：`python -I tools/build_forest_layers.py <GeoJSON資料夾> <輸出資料夾> [取得日期]`（只用 Python 標準函式庫）。更新資料後，請同步修改 `index.html` 內寫死的圖徵數、版本與日期。檔案格式為 zlib 壓縮的 JSON，欄位與幾何編碼見腳本開頭說明。


## 這次沒能取得的資料

- 交通部公路局省道常見樹種（108268）：主機回 502。
