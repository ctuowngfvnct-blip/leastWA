# Kế hoạch đội 5 người: IT Hackathon 2026

Dựng từ `docs/design.md` (nguồn chuẩn cho quyết định và số liệu).

## 1. Các mốc cứng

Theo Thể lệ Điều 8, 9, 12 và đề thi.

| Thời điểm | Việc |
|---|---|
| **20/12 23:59** | Hạn nộp **proposal vòng loại** (mẫu `01 - Hồ sơ đăng ký IT Hackathon.doc`, không nộp code). Đội tự đặt hạn **19/12 tối** |
| 21/12 | Giám khảo chấm ý tưởng, chọn tối đa 10 đội |
| 22/12 | Công bố danh sách chung kết, buổi hướng dẫn của BTC |
| **trước 08:00 26/12** | Code viết trước cuộc thi phải **public và khai báo** (không được điểm sáng tạo, kỹ thuật) |
| 08:00 26/12 | Công bố đề chung kết và phần **"phát triển thêm"** |
| 09:00 26/12 → 11:00 27/12 | Thi 24+ giờ trên **repo mới**, commit ít nhất mỗi 2 giờ, luôn có ≥ 1 người ở khu vực thi |
| trước 11:15 27/12 | Nộp repo + README, slide ≤ 12 trang, video ≤ 3 phút; bản tag lúc hết giờ là bản chấm |
| 13:00 27/12 | Thuyết trình 5 phút + hỏi đáp 3 phút |

- **Đã xác nhận bằng văn bản:** BTC cho dùng lại lõi MIT (sparrow), không yêu cầu tự build từ đầu.
- **Sản phẩm chung kết phải kế thừa sản phẩm vòng loại**, nên mục B6 của proposal phải đăng ký đủ rộng (xem nhóm E).
- Điểm chung kết: sáng tạo 20, **kỹ thuật & AI 25**, khả thi & giá trị 20, sản phẩm & demo 15, thuyết trình 10, AI có trách nhiệm & tuân thủ 10.
- Xếp hạng bộ giải: tổng WA trên bộ test; bộ test sai hoặc quá 2 phút tính WA = L × W; bằng WA thì xét thời gian chạy.

## 2. Nguyên tắc chung

- **Đến 20/12, cả 5 người tập trung build lõi** (bộ giải, checker, benchmark) và **cùng viết proposal**. Wireframe, slide, video, pitch để chung kết phân lại.
- **Thứ tự ưu tiên** (design.md D9, D10):
  1. Không bao giờ 0 điểm.
  2. Dùng hết thời gian và nhiều seed để giành n+1.
  3. Khi pipeline sparrow xong, thử các hướng khác, so với sparrow và cận trên. Chỉ cải tiến khi còn khoảng cách lớn; giữ hướng có số liệu tốt hơn.
- **Python cho wrapper và checker**, dùng Shapely (lõi C), `STRtree`, NumPy; không viết vòng lặp hình học bằng Python thuần.
- **Bộ giải nhận JSON, trả JSON** (CLI và hàm Python), để GUI nào cũng gọi được và các hướng so sánh được trên cùng khung benchmark.
- **Hai repo:** `leastWA` (code trước cuộc thi) public trước 26/12; repo chung kết tạo mới ngày 26/12. Tài liệu thi và proposal không đưa lên repo public.
- **Không viết code GUI trước 26/12. Không dựa vào phần cứng** (đội không có camera).
- Mỗi thay đổi bộ giải phải qua **cổng benchmark** trước khi gộp. Mỗi người tự commit; khai báo công cụ AI theo mẫu BTC.

## 3. Thành viên

| Thành viên              | Thế mạnh   | Lịch rảnh mỗi tuần |
| ----------------------- | ---------- | ------------------ |
| Tường (**trưởng nhóm**) | [ĐIỀN SAU] | [ĐIỀN SAU]         |
| Trúc                    | [ĐIỀN SAU] | [ĐIỀN SAU]         |
| Vân                     | [ĐIỀN SAU] | [ĐIỀN SAU]         |
| Công                    | [ĐIỀN SAU] | [ĐIỀN SAU]         |
| An                      | [ĐIỀN SAU] | [ĐIỀN SAU]         |

Không bắt buộc điền; ai muốn thì tự ghi. Cả 5 người đều có máy ≥ 8 nhân. Tường là đầu mối với BTC và giữ repo `leastWA`.

## 4. Cách chia việc

- **Nhóm A–D: tự chọn.** Mỗi người đọc danh sách. Nhận ở nhiều nhóm cũng được.
- **Nhóm E (proposal): ai cũng phải làm.** Mỗi người nhận ít nhất một mục.
- Task chỉ coi là xong khi đạt cột "Xong khi". Tường rà danh sách mỗi tối, nhắc task chưa ai nhận.

### Nhóm A: Nền tảng (12–14/12, làm trước)

| #   | Task                                                                                          | Xong khi                                                     | Người nhận |
| --- | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------ | ---------- |
| A1  | Cấu trúc repo `leastWA`, script cài đặt (Rust, build sparrow, `requirements.txt`), README     | Cả 5 máy chạy được 1 file                                    | Tường      |
| A2  | Checker vector chính xác (Shapely + `STRtree`, hình tròn thật, ε = 1e-6, kiểm tra xoay + dời) | Khớp `check.py` và web demo BTC trên ≥ 20 layout, < 1 s/file |            |
| A3  | Ca biên cho checker: chạm nhau, khe đúng 1 mm, mảnh lật, thiếu đỉnh, ra ngoài tấm             | Checker bắt đúng mọi ca                                      |            |
| A4  | Đọc đề, ghi output (≥ 9 chữ số, đúng thứ tự đỉnh, hình tròn chỉ ghi tâm)                      | Output qua checker                                           |            |
| A5  | Benchmark phân tán: file chia theo `index mod 5`, mỗi máy 2 job × 3 luồng, script gộp kết quả | Một lượt 1000 file ≈ 3 giờ ra một bảng chung                 |            |
| A6  | Bộ mẫu nhanh 50 file + dữ liệu thử có hình tròn (train không có)                              | Có sẵn trong repo                                            |            |
| A7  | Trình xem layout: vẽ SVG từ output, tô đỏ chỗ vi phạm khe                                     | Mở được mọi output, thấy ngay lỗi                            |            |
| A8  | Đo thời gian từng bước (đọc đề, sparrow, biến đổi, checker, ghi file)                         | Bảng thời gian, chỉ ra đoạn chậm                             |            |
| A9  | Một lệnh chạy test checker và bộ mẫu nhỏ trước khi gộp                                        | Báo đạt/không đạt                                            |            |

### Nhóm B: Pipeline sparrow không bao giờ 0 điểm (13–15/12)

| #   | Task                                                                      | Xong khi                                               | Người nhận |
| --- | ------------------------------------------------------------------------- | ------------------------------------------------------ | ---------- |
| B1  | Wrapper: đề → input sparrow (`min_item_separation = 1.01`) và gọi sparrow | Chạy được trên bộ mẫu                                  |            |
| B2  | Hình tròn → đa giác đều ngoại tiếp 32–64 cạnh, map ngược ra tâm           | Qua checker với hình tròn thật                         |            |
| B3  | Áp biến đổi lên đỉnh gốc; lùi về n − 1 khi checker báo lỗi                | Không có output sai                                    |            |
| B4  | Tìm n v1: thử an toàn 0,76 × cận, rồi n dự đoán, hạn cứng ≈ 105 s         | **Cổng 1:** 1000 file, 0 file 0 điểm, 0 file quá 110 s |            |

### Nhóm C: Giành n+1 với sparrow (15–18/12)

| # | Task | Xong khi | Người nhận |
|---|---|---|---|
| C1 | Dùng thời gian dư: nhiều seed, thử tiếp n+1 theo chiều dài sparrow đạt được | **Cổng 2:** tổng n ≥ Cổng 1, vẫn 0 file 0 điểm | |
| C2 | Xoay liên tục vs tập góc rời rạc | Bảng so sánh n và thời gian | |
| C3 | Dao động giữa các seed, số luồng tối ưu, chạy thử 2 luồng | Bảng số liệu | |
| C4 | Cập nhật bảng "sparrow so với cận trên" sau mỗi cổng | Bảng cập nhật | |

### Nhóm D: Thử các hướng khác (sau Cổng 1, khoảng 15–19/12)

Mỗi hướng chạy trên cùng khung benchmark (A5) và checker (A2), báo cáo n, WA, thời gian, % so với cận. Giữ hướng tốt hơn, dừng sớm hướng kém rõ.

| # | Hướng | Gợi ý | Người nhận |
|---|---|---|---|
| D1 | Cận trên chặt hơn | Cận hình học, ví dụ mảnh lớn không xếp chồng theo chiều rộng | |
| D2 | Engine khác để so | BLF + NFP, hoặc prototype engine cũ (≈ 70 % vải) | |
| D3 | Xếp theo khối lặp | Xếp 1–2 bộ thật chặt rồi lặp khối dọc tấm | |
| D4 | Mô hình AI (tùy chọn) | Dự đoán n tối đa hoặc tham số; giữ chỉ khi ablation có ích | |
| D5 | Hướng do thành viên đề xuất | Ghi vào đây trước khi làm | |

### Nhóm E: Proposal (bắt buộc, 16–19/12)

Ai cũng phải nhận ít nhất một mục. Câu chuyện kinh doanh, AI có trách nhiệm và khai báo giấy phép nằm trong các mục dưới đây.

| Mục | Nội dung | Nguồn | Người nhận |
|---|---|---|---|
| A1–A5 | Tên nhóm, tên đề tài (Việt + Anh), trưởng nhóm, thành viên | | Tường |
| B1 | Tổng quan: nesting 2D (NFP, BLF, overlap minimization như sparrow, AI), ngành may Việt Nam | design.md §6, D8 | |
| B2 | Ý tưởng, cấp thiết, tính mới; không tuyên bố "đầu tiên"; camera chỉ là hướng mở rộng | design.md §8, D8 | |
| B3 | Kết quả sơ khởi: số liệu mới nhất so với cận trên | design.md §5, nhóm C, D | |
| B4 | Tài liệu tham khảo: sparrow, jagua-rs, bài báo, dataset; ghi giấy phép MIT | | |
| B5 | Kế hoạch, phương pháp: bộ giải, checker, benchmark, ứng dụng; AI có trách nhiệm | design.md §3–4 | |
| B6 | Sản phẩm: 1 bộ giải (thư viện + CLI), 1 checker, 1 ứng dụng trực quan hóa và vận hành sơ đồ cắt | | |

Lịch: 16/12 nhận mục, 17/12 bản nháp, 18/12 ghép và cả đội review, **19/12 nộp**.

## 5. Sau vòng loại

### 20–25/12

- Tường: dọn và **public `leastWA` trước 25/12**, khai báo code có sẵn và công cụ AI đã dùng.
- Tiếp tục nhóm C, D nếu còn khoảng cách đáng kể.
- 22/12: dự buổi hướng dẫn của BTC.
- Liệt kê các dạng "phát triển thêm" có thể gặp (GUI/ứng dụng, nhiều tấm vải, vùng lỗi vải, ràng buộc mới, báo cáo tiết kiệm) và cách bộ giải đáp ứng.

### Chung kết 26–27/12 (phân lại vai trò sáng 26/12)

| Giờ | Việc |
|---|---|
| 08:00–09:30 | Đọc đề, chốt phạm vi, tạo repo mới, cấp quyền BTC, phân vai |
| 09:30–15:00 | Khung ứng dụng gọi bộ giải, bắt đầu phần phát triển thêm |
| 15:00–21:00 | Tính năng chính |
| 21:00–03:00 | Hoàn thiện, test end-to-end, ngủ luân phiên |
| 03:00–08:00 | Sửa lỗi, đóng băng tính năng lúc 08:00 |
| 08:00–10:30 | Video, slide, README |
| trước 11:00 | Tag bản cuối, nộp hồ sơ (hạn 11:15) |
| 11:15–13:00 | Tập pitch và câu hỏi phản biện |

## 6. Rủi ro và cách giảm

| Rủi ro | Cách giảm |
|---|---|
| Một lỗi khe → 0 điểm cả bộ test | Checker riêng là trọng tài, khe 1.01, lùi về n − 1 |
| Vượt 2 phút | Hạn cứng 105–110 s, kiểm tra trên máy yếu nhất |
| Đề thật có hình tròn | Dữ liệu thử có hình tròn (A6) |
| Hướng thử tốn thời gian mà không hơn sparrow | Chỉ thử sau Cổng 1, dừng sớm hướng kém |
| Task không ai nhận | Tường rà mỗi tối, nhắc hoặc tự nhận |
| Proposal viết vội | Bắt đầu 16/12, ghép 18/12, nộp 19/12 |
| Phần "phát triển thêm" khác dự đoán | Bộ giải nhận/trả JSON; B6 đăng ký đủ rộng |

## 7. Còn chờ

- Cách BTC đo thời gian chạy và cấu hình máy chấm.
