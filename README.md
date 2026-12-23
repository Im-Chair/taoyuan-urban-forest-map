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
