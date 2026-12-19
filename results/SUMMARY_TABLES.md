# Bảng tổng hợp số liệu kết quả (`results/`)

Tổng hợp từ các thư mục và file kết quả thực tế trong `results/`:
- `runs_b1_test` (3 file, B1 thử nghiệm 5s/file)
- `runs_b1_full` (1000 file, B1 cơ bản 10s/file, `ratio = 0.6`)
- `runs_gate1_sample` (6 file, B4 mẫu 105s/file)
- `runs_b4_full` (1000 file, B4 đầy đủ Cổng 1, 105s/file)
- `circle_test.json` + `circle_sol.json` (B2 case có hình tròn)
- `D4/runs_d4_full` (1000 file, AI-Guided Hybrid Portfolio / Plan D4, 105s/file, xem mục 6)

Bảng chi tiết từng file (1000 dòng) đã được xuất kèm trong thư mục này:
- `b1_vs_b4_comparison.csv` (so sánh trực tiếp B1 vs B4 trên từng file trong 1000 file)
- `runs_b4_full/b4_results.csv` (bảng chi tiết 1000 file của B4)
- `runs_b1_full/b1_results.csv` (bảng chi tiết 1000 file của B1)
- `D4/runs_d4_full/d4_results.csv` và `d4_vs_b4_comparison.csv` (bảng chi tiết 1000 file của D4, so với B1 và B4)

---

## 1. Tổng hợp so sánh giữa các đợt chạy

| Đợt chạy | Số file | Hợp lệ (`valid`) | File 0 điểm | File > 110 s | Tổng `n` | Tổng `WA` ($\text{mm}^2$) | `utilization` TB | `wall_s` max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `runs_b1_test` (B1, 5s) | 3 | 3 / 3 | 0 | 0 | 56 | 11,288,040.96 | 58.19% | 6.246 s |
| `runs_b1_full` (B1, 10s) | 1,000 | 1,000 / 1,000 | 0 | 0 | 13,315 | 3,829,877,841.77 | 57.45% | 12.953 s |
| `runs_gate1_sample` (B4, 105s) | 6 | 6 / 6 | 0 | 0 | 128 | 10,913,849.79 | 79.79% | 104.345 s |
| `runs_b4_full` (B4, 105s — **Cổng 1**) | **1,000** | **1,000 / 1,000** | **0** | **0** | **17,818** | **2,057,757,847.36** | **77.14%** | **104.615 s** |
| `D4/runs_d4_full` (D4 AI-Guided, 105s) | **1,000** | **1,000 / 1,000** | **0** | **0** | **18,487** | **1,813,472,513.90** | **79.85%** | **102.859 s** |
| `circle_test` (B2 hình tròn + đa giác) | 1 | 1 / 1 | 0 | 0 | 28 | 253,513.34 | 78.87% | — |

---

## 2. So sánh B1 vs B4 trên cùng 1,000 file (`runs_b1_full` vs `runs_b4_full`)

| Chỉ số | B1 (`runs_b1_full`) | B4 (`runs_b4_full`) | Chênh lệch (B4 − B1) |
|---|---:|---:|---:|
| Tổng số bộ (`sum_n`) | 13,315 | 17,818 | **+4,503 bộ (+33.82%)** |
| Tổng `WA` ($\text{mm}^2$) | 3,829,877,841.77 | 2,057,757,847.36 | **−1,772,119,994.41 (−46.27%)** |
| `utilization` trung bình | 57.45% | 77.14% | **+19.69 điểm %** |
| `utilization` trung vị | 57.92% | 77.44% | **+19.52 điểm %** |
| `utilization` thấp nhất → cao nhất | 45.01% → 60.00% | 66.17% → 85.37% | — |
| Số file B4 thắng / hòa / thua B1 | — | — | **1,000 / 0 / 0** |

---

## 3. Kiểm tra an toàn hình học & thời gian của B4 (`runs_b4_full`, 1,000 file)

| Tiêu chí | Kết quả thực đo | Ngưỡng yêu cầu | Trạng thái |
|---|---|---|---|
| Số file 0 điểm (`n = 0` hoặc `valid = false`) | **0 / 1,000** | 0 | ĐẠT |
| Số file vượt 110 s | **0 / 1,000** | 0 | ĐẠT |
| `wall_s` (min / trung vị / TB / max) | 25.466 s / 103.712 s / 103.530 s / **104.615 s** | ≤ 110 s | ĐẠT |
| `min_gap` (min / trung vị / max) | **1.008638 mm** / 1.010040 mm / 1.023308 mm | ≥ 1.000000 mm − 1e-6 | ĐẠT |
| `max_fit_deviation` lớn nhất | **9.343e-11 mm** | ≤ 1e-6 mm | ĐẠT |
| Số file có kích hoạt `crop_to_L` cứu bộ | **134 / 1,000** | — | — |

---

## 4. Chi tiết các case lẻ đã chạy

### 4.1. Case `runs_b1_test` (B1, 3 file đầu, 5s/file)

| File | `n_checked` / `n_target` | `utilization` | `WA` ($\text{mm}^2$) | `wall_s` | `ok` |
|---|---:|---:|---:|---:|---|
| `set_000000.json` | 21 / 21 | 58.55% | 3,730,505.47 | 5.301 s | `true` |
| `set_000001.json` | 16 / 16 | 56.83% | 3,885,359.07 | 6.193 s | `true` |
| `set_000002.json` | 19 / 19 | 59.20% | 3,672,176.42 | 6.246 s | `true` |

### 4.2. Case `runs_gate1_sample` (B4, 6 file đầu, 105s/file)

| File | `n` | `utilization` | `WA` ($\text{mm}^2$) | `min_gap` (mm) | `wall_s` | `valid` |
|---|---:|---:|---:|---:|---:|---|
| `set_000000.json` | 29 | 80.85% | 1,723,078.98 | 1.010450 | 102.262 s | `true` |
| `set_000001.json` | 22 | 78.14% | 1,967,368.72 | 1.010068 | 103.536 s | `true` |
| `set_000002.json` | 26 | 81.01% | 1,709,294.05 | 1.009812 | 103.983 s | `true` |
| `set_000003.json` | 16 | 77.88% | 1,990,662.50 | 1.011543 | 103.885 s | `true` |
| `set_000004.json` | 14 | 80.79% | 1,729,175.88 | 1.009863 | 104.345 s | `true` |
| `set_000005.json` | 21 | 80.06% | 1,794,269.66 | 1.010015 | 103.088 s | `true` |

### 4.3. Case hình tròn B2 (`circle_test.json` + `circle_sol.json`)

| File | `n` | `utilization` | `WA` ($\text{mm}^2$) | `min_gap` (mm) | `max_fit_deviation` | `error_count` | `valid` |
|---|---:|---:|---:|---:|---:|---:|---|
| `circle_test.json` | 28 | 78.87% | 253,513.34 | 1.012260 | 5.853e-11 | 0 | `true` |

---

## 5. Top 10 file `utilization` cao nhất và thấp nhất trong `runs_b4_full`

### 5.1. Top 10 cao nhất

| File | `n` | `utilization` | `WA` ($\text{mm}^2$) | `min_gap` (mm) | `wall_s` |
|---|---:|---:|---:|---:|---:|
| `set_000295.json` | 31 | 85.37% | 1,317,154.38 | 1.009729 | 103.608 s |
| `set_000313.json` | 35 | 85.12% | 1,338,969.93 | 1.010112 | 102.530 s |
| `set_000409.json` | 37 | 83.42% | 1,491,918.48 | 1.009853 | 104.281 s |
| `set_000917.json` | 31 | 83.38% | 1,495,752.30 | 1.009541 | 103.114 s |
| `set_000645.json` | 25 | 83.23% | 1,509,337.05 | 1.010080 | 103.566 s |
| `set_000952.json` | 16 | 83.04% | 1,526,681.47 | 1.010040 | 103.180 s |
| `set_000994.json` | 15 | 82.86% | 1,542,521.73 | 1.009865 | 103.170 s |
| `set_000113.json` | 11 | 82.85% | 1,543,860.97 | 1.011654 | 103.121 s |
| `set_000311.json` | 25 | 82.73% | 1,553,894.38 | 1.009959 | 103.900 s |
| `set_000428.json` | 24 | 82.70% | 1,556,753.19 | 1.009629 | 103.626 s |

### 5.2. Top 10 thấp nhất

| File | `n` | `utilization` | `WA` ($\text{mm}^2$) | `min_gap` (mm) | `wall_s` |
|---|---:|---:|---:|---:|---:|
| `set_000951.json` | 6 | 66.17% | 3,044,970.36 | 1.014333 | 104.517 s |
| `set_000056.json` | 6 | 66.54% | 3,011,851.42 | 1.018629 | 104.520 s |
| `set_000485.json` | 7 | 67.32% | 2,941,653.92 | 1.010554 | 104.505 s |
| `set_000480.json` | 7 | 67.49% | 2,925,740.44 | 1.009974 | 104.521 s |
| `set_000507.json` | 7 | 67.70% | 2,907,332.04 | 1.010095 | 104.515 s |
| `set_000685.json` | 7 | 67.71% | 2,905,776.08 | 1.011027 | 104.523 s |
| `set_000659.json` | 5 | 67.98% | 2,881,876.96 | 1.010221 | 104.013 s |
| `set_000914.json` | 8 | 68.29% | 2,854,145.33 | 1.010154 | 104.513 s |
| `set_000777.json` | 9 | 69.04% | 2,786,852.27 | 1.012641 | 104.511 s |
| `set_000974.json` | 9 | 69.17% | 2,774,545.09 | 1.010589 | 104.521 s |

---

## 6. AI-Guided Hybrid Portfolio (Plan D4) trên 1,000 file (`D4/runs_d4_full`, 19/12/2026)

Cấu hình: `scripts/run_d4_full.py`, ngân sách 105 s/file, seed 1, 2 workers × 4 threads, cùng máy và cùng số bài chạy song song với B4, model `D4/pland_results/d4_trained_models.pkl`.

### 6.1. So với hướng ban đầu (B4, Two-Phase Global Sparrow) trên cùng 1,000 file

| Chỉ số | B4 | D4 | Chênh lệch (D4 − B4) |
|---|---:|---:|---:|
| Tổng số bộ (`sum_n`) | 17,818 | 18,487 | **+669 bộ (+3.75%)** |
| Tổng `WA` ($\text{mm}^2$) | 2,057,757,847.36 | 1,813,472,513.90 | **−244,285,333.46 (−11.87%)** |
| `utilization` trung bình | 77.14% | 79.85% | **+2.71 điểm %** |
| `wall_s` trung bình | 103.53 s | 75.37 s | **−28.16 s** |
| `wall_s` lớn nhất | 104.615 s | 102.859 s | −1.756 s |
| Còn cách cận trên chặt D1 (tổng 22,147 bộ) | 19.55% | 16.53% | −3.02 điểm % |
| Số file D4 thắng / hòa / thua B4 | — | — | **488 / 502 / 10** |

10 file thua, mỗi file thua đúng 1 bộ: `set_000009`, `000095`, `000104`, `000108`, `000113`, `000145`, `000282`, `000295`, `000796`, `000920`.

### 6.2. An toàn hình học & thời gian

| Tiêu chí | Kết quả thực đo | Ngưỡng yêu cầu | Trạng thái |
|---|---|---|---|
| File hợp lệ / file 0 điểm | **1,000 / 0** | 1,000 / 0 | ĐẠT |
| Số file vượt 110 s | **0 / 1,000** | 0 | ĐẠT |
| `wall_s` (min / trung vị / TB / max) | 35.389 s / 100.31 s / 75.37 s / **102.859 s** | ≤ 110 s | ĐẠT |
| `min_gap` (min / trung vị / max) | **1.009204 mm** / 1.015000 mm / 1.015235 mm | ≥ 1.000000 mm − 1e-6 | ĐẠT |
| `max_fit_deviation` lớn nhất | **9.641e-11 mm** | ≤ 1e-6 mm | ĐẠT |
| `utilization` (thấp nhất → cao nhất) | 67.98% (`set_000659`) → 87.35% (`set_000789`) | — | — |

### 6.3. Từng pha đóng góp bao nhiêu (đọc từ cột `note`)

| Mốc | Tổng `n` | So với B4 | Thắng / hòa / thua B4 |
|---|---:|---:|---:|
| Sau Pha 1 (xếp khối lặp ăn khớp) | 18,401 | +583 | 462 / 492 / 46 |
| Kết quả cuối (sau Pha 2 và Pha 3) | 18,487 | +669 | 488 / 502 / 10 |

Pha 2 và Pha 3 tăng thêm 86 bộ ở 85/1,000 file. Phần lớn lợi thế so với B4 đến từ xếp khối lặp.

### 6.4. Sample-30 trong lần chạy này

| Chỉ số (30 file) | B4 | D4 (lần chạy 1,000 file) |
|---|---:|---:|
| Tổng số bộ | 530 | **551** |
| `utilization` trung bình | 77.09% | 79.68% |
| `wall_s` trung bình | 103.70 s | 69.08 s |
| Thắng / hòa / thua B4 | — | 13 / 16 / 1 |

Báo cáo ngày 18/12 ghi 546 bộ cho Sample-30. Đó là lần chạy khác (model cũng train trên cả 1,000 file, gồm cả Sample-30), nên không trộn hai số này với nhau.

### 6.5. Lưu ý khi dùng số liệu

- **Không phải kết quả trên dữ liệu chưa thấy:** model ghi `n_train = 1000`, tức là đã train trên cả 1,000 file, gồm cả Sample-30. Kiểm định chéo 5-fold: sai số trung bình 2.33 điểm %, R² = 0.076, độ chính xác phân loại 62.8%.
- **Chưa đo riêng phần đóng góp của AI trên 1,000 file:** chưa có lần chạy tắt AI (D5) trên đủ 1,000 file, nên không được ghi +669 bộ là nhờ AI.
- **Không có hình tròn:** cả 1,000 file huấn luyện chỉ có đa giác.
- **Lời giải từng file không nằm trong repo** (`sol_set_*.json` bị gitignore). Cột `valid` do checker chính xác ghi ngay lúc chạy. Đã chạy lại 4 file chọn ngẫu nhiên (`set_000121`, `000327`, `000514`, `000974`) với cùng model và cấu hình: 4/4 cùng số bộ, 4/4 hợp lệ.
- **Phiên bản scikit-learn:** model được lưu bằng 1.9.1 và không nạp được bằng 1.10.0, nên `requirements.txt` đã ghim `scikit-learn==1.9.1` (cần Python ≥ 3.11).
