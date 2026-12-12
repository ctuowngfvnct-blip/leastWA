# Thiết kế: bộ giải xếp rập cho IT Hackathon 2026

Đây là nguồn chuẩn cho thiết kế. `docs/plan.md` sẽ được dựng từ file này.
Cập nhật lần cuối 12/12/2026. Phần brainstorming cũ mà file này thay thế được tóm tắt ở mục "Các quyết định đã bị thay thế".

## 1. Bài toán (theo đề thi, `02 - Đề thi IT Hackathon 2026.docx`)

- Một tấm vải `L = 6000` mm × `W = 1500` mm, giống nhau ở mọi file.
- Một **bộ** gồm nhiều loại mảnh, mỗi loại có số lượng cố định. Tối đa 30 loại và 40 mảnh mỗi bộ. Mảnh là đa giác đơn (3–256 đỉnh, có thể lõm, không có lỗ) **hoặc hình tròn** (cho bán kính; chỉ nộp tâm).
- Mục tiêu: xếp được nhiều bộ **hoàn chỉnh** `n` nhất. Điểm `WA = L·W − n·A_bộ`; WA nhỏ hơn thắng, bằng nhau thì lời giải chạy nhanh hơn thắng. Không được xếp bộ dở dang.
- Xoay: góc bất kỳ trong [0, 2π). **Không được lật** (mảnh trái và mảnh phải là hai loại khác nhau).
- Mảnh nằm trong hình chữ nhật đóng [0, L] × [0, W]; chạm mép được phép. **Khe không áp dụng giữa mảnh và mép vải.**
- **Khe: mọi cặp mảnh cách nhau ≥ g = 1 mm**, kể cả hai mảnh cùng một bộ. Chạm hoặc chồng nhau = khoảng cách 0 = vi phạm. Đúng 1 mm vẫn hợp lệ. Một mảnh được nằm trong chỗ lõm của mảnh khác nếu vẫn giữ đủ khe.
- Đầu ra: tọa độ cuối cùng của từng đỉnh (hình tròn: tâm), giữ đúng thứ tự đỉnh đầu vào. Checker kiểm tra đó chính là đa giác đầu vào sau một phép xoay và một phép dời.
- Checker: hình học vector chính xác trên JSON gốc, số thực double IEEE 754, sai số cho phép ε = 1e-6 mm (khe ≥ g − ε, nằm trong [−ε, L+ε] × [−ε, W+ε], đỉnh lệch ≤ ε). In ít nhất 9 chữ số thập phân và chừa biên an toàn lớn hơn ε. **Chỉ một lỗi khe là n = 0.** Không chấm SVG hay ảnh.
- Giới hạn thời gian: **2 phút cho mỗi file bộ.** Cách đo thời gian sẽ được công bố sau.
- Dữ liệu huấn luyện: github.com/miqua2308/ITHackathon, 1000 file `train/set_000000.json … set_000999.json`, bản trên máy ở `data/ITHackathon/train`. Mỗi bộ có 6–16 loại và 9–40 mảnh, đa giác 4–96 đỉnh, **dữ liệu huấn luyện không có hình tròn** (đề thi thật có thể có).

## 2. Ràng buộc của cuộc thi ảnh hưởng đến thiết kế

- **Đề xuất được chấm ngày 21/12** (nộp trước 20/12, nộp sớm). Vòng chung kết là **24 giờ lập trình**.
- **Code viết trước chung kết không được điểm sáng tạo và kỹ thuật** (45/100 điểm). Toàn bộ code viết trước cuộc thi phải **public trước 26/12** và được khai báo.
- Trong 24 giờ chung kết, nhóm chỉ viết **GUI và ứng dụng** dựa trên code đã có.
- Không biết trước máy chấm: bộ giải phải chạy offline trên CPU thông thường.
- **Việc còn mở:** xin xác nhận **bằng văn bản** từ ban tổ chức (và giảng viên) rằng được dùng lõi bên ngoài có giấy phép MIT (sparrow).

## 3. Các quyết định chính

| # | Quyết định | Lý do |
|---|---|---|
| D1 | **Dùng sparrow nguyên bản, không sửa** (github.com/JeroenGar/sparrow, MIT, Rust, tác giả Jeroen Gardeyn) làm engine xếp. | Là thuật toán strip packing hình bất quy tắc tốt nhất hiện nay; prototype engine tự viết của nhóm yếu hơn rõ (xem §6). |
| D2 | **Cargo git dependency, pin vào một commit**, không fork, không copy-paste. README của repo ghi công sparrow và jagua-rs. | Ghi công MIT rõ ràng, và ban tổ chức thấy chính xác phần code nào là của nhóm. |
| D3 | **Repo code tách khỏi tài liệu thi**: `hackathon\nesting-solver` → github.com/ctuowngfvnct-blip/leastWA (public trước 26/12). Tài liệu, dữ liệu và benchmark để ngoài repo. | Repo public chỉ chứa code. |
| D4 | **Khe qua tham số `min_item_separation = 1.01` của jagua-rs** (trường trong file input). jagua-rs phóng to mỗi mảnh và thu nhỏ tấm vải mỗi bên một nửa giá trị này. | 0,01 mm là biên an toàn cho phép tính f32 của sparrow so với sai số 1e-6 của checker. Khe nhỏ nhất đo được trong các layout benchmark ≈ 1,009 mm. |
| D5 | **Checker vector chính xác của nhóm là trọng tài**, không tin chiều dài sparrow báo. Có vi phạm → lùi về n lớn nhất đã qua checker. | Một vi phạm là 0 điểm. |
| D6 | **Chưa chốt ngôn ngữ cho wrapper và checker.** Python (subprocess + Shapely/GEOS) đang là lựa chọn chính; Rust chỉ giữ cho sparrow. | Nhóm không mạnh Rust; thời gian khởi động subprocess không đáng kể so với 2 phút. |
| D7 | **Mô hình AI là tùy chọn.** Chỉ giữ nếu thí nghiệm bỏ-đi (ablation) chứng minh có ích (n/WA và thời gian, có và không có mô hình). Ứng dụng ứng viên: dự đoán n tối đa, chọn tham số hoặc tập góc xoay để tiết kiệm thời gian. | Sparrow đã mạnh; AI phải chứng minh được giá trị. |
| D8 | **Không tuyên bố "đầu tiên".** AI cho bài toán xếp rập (kể cả large-neighbourhood search có học máy dẫn đường) và cắt vải tránh lỗi bằng camera đều đã có công bố. Chỉ tuyên bố một tổ hợp cụ thể (§8). | Giữ uy tín với giám khảo. |
| D9 | **Thứ tự ưu tiên (giảm rủi ro):** (1) baseline hợp lệ **không bao giờ bị 0 điểm**; (2) chiến lược nhiều seed / dùng thời gian để biến thời gian dư thành n+1; (3) sau đó mới cải tiến thuật toán. | Benchmark cho thấy phần lớn thất thoát đến từ chiến lược tìm n, không phải chất lượng xếp (§5). |

Không có phương pháp chính xác nào bảo đảm tối ưu ở quy mô này (~290–440 mảnh mỗi tấm). Mọi quyết định đều dựa trên benchmark so với cận trên.

## 4. Pipeline (wrapper)

1. Đọc JSON của đề.
2. **Hình tròn:** thay mỗi hình tròn bằng một đa giác đều **ngoại tiếp** (32–64 cạnh) chứa trọn hình tròn thật; xuất **tâm** hình tròn (`center`) từ phép biến đổi.
3. Dựng input strip packing cho sparrow: demand = quantity × n, `strip_height = W`, `min_item_separation = 1.01`, thiết lập xoay (xem bên dưới).
4. **Tìm n ở vòng ngoài.** Sparrow tối thiểu chiều dài dải cho một tập mảnh cố định, nên wrapper phải tìm n lớn nhất mà layout vừa trong L. Bắt đầu gần `floor(L·W / A_bộ)` nhân hệ số nhỏ hơn (≈ 0,76–0,80), rồi chia đôi / bước dựa trên chiều dài sparrow đạt được (`n1 ≈ floor(L · n0 / length0)`).
5. **Tập góc xoay:** xoay liên tục hay rời rạc là đánh đổi giữa tốc độ và chất lượng; cần benchmark.
6. Áp phép xoay + dời cuối cùng lên đỉnh **gốc** (không phải đỉnh đã phóng to hay đơn giản hóa) và in ≥ 9 chữ số thập phân.
7. Chạy checker chính xác với **hình tròn thật**. Có vi phạm → trả về n − 1 (layout gần nhất đã qua checker).
8. Hạn chót cứng thấp hơn hẳn 120 s (mục tiêu xong ở ≈ 100–110 s, dư ≥ 10 s).
9. Chạy hàng loạt cả 1000 file và ghi log n, WA, tỉ lệ sử dụng vải và thời gian cho từng file.

Trạng thái code (12/12): `nesting-solver` build được sparrow (rev `6186a79e`, tức v0.3.0 cộng các commit sau đó) và jagua-rs `=2.0.0`, kèm driver Rust tối giản `src/main.rs` (chỉ để chạy thử). Script benchmark nằm ở `hackathon\benchmark` (ngoài repo): `to_sparrow.py`, `check.py`, `drive.py`, `strict.py`, `strict2.py`, `upper_bound.py`.

## 5. Số liệu benchmark

Máy: Ryzen 7 6800H (8 nhân). Sparrow build release, `target-cpu=native`, seed 1, 3 luồng mỗi job, khe 1.01.

**Cận trên** (`benchmark/upper_bound.py`, cả 1000 file, kết quả ở `upper_bound.json`)
- Cận diện tích ngây thơ `floor(L·W / A_bộ)`: 6,7–44,7 bộ, trung vị 21,4 (giá trị thực).
- **Cận có tính khe** `floor((L+1)(W+1) / A_bộ_phóng)`, mỗi mảnh phóng to 0,5 mm: diện tích chỉ tăng **1–3 %** (trung vị 1,5 %). Bằng cận ngây thơ ở 639 file, thấp hơn 1 bộ ở 361 file. **Khe 1 mm không phải lý do cận bị lỏng**; cận giả định mật độ 100 %.

**Thử nghiệm rộng rãi** (5 file, mỗi giá trị n thử được 120 s riêng): 000000 → 29, 000004 → 14, 000005 → 22, 000009 → 26, 000011 → 9 bộ; dùng **80–84 %** vải; tất cả qua checker.

**Chiến lược v1** (`strict.py`, 25 file, tổng 120 s, hai lần thử 55 s ở 0,82 × cận ± 1): các file có điểm dùng 72–82 % vải (trung vị 79 %), nhưng **7/25 file bị 0 điểm**: 4 file đoán quá cao cả hai lần, 3 file vượt 120 s từ 0,6–1,9 s.

**Chiến lược v2** (`strict2.py`, 10 file khó nhất: thử an toàn ở 0,76 × cận trong 25 s, sau đó thử n1 dự đoán đến hạn 105 s): **không file nào 0 điểm**, tất cả xong trong 99–104 s, nhưng **tổng cộng thiếu 3 bộ so với kết quả tốt nhất đã biết** (000004, 000005, 000574 mỗi file −1).

**Sparrow so với cận**
- Đạt ≈ **82,5 %** cận ngây thơ (từ 77,5 % đến 87,4 %) (phân tích trên cloud, `gap_vs_upper_bound.md`).
- So với cận có tính khe trên 25 file (n tốt nhất qua mọi lần chạy): trung vị **82 %** (75–88 %), thiếu trung vị **4 bộ**.
- 7 file dừng trong khoảng 1,5 % chiều dài cần để thêm một bộ. Dao động giữa các lần chạy (seed) là **2–4 %** chiều dài, nên chạy nhiều seed có khả năng giành được các bộ đó.
- **Dư địa thực tế: khoảng 1–2 bộ mỗi file.** Một engine tốt hơn đạt mật độ 85 % sẽ thêm trung vị 1 bộ (0–3); 88 % thêm 2 bộ (0–4). Nhiều chỗ nhất: 000435 (27 so với cận 36), 000667 (34 so với 41).

**Hệ quả:** đầu tư trước vào chiến lược tìm n và dùng thời gian (không bao giờ 0 điểm, dùng hết thời gian, nhiều seed cho n+1), không phải thay engine xếp.

## 6. Các quyết định đã bị thay thế (lịch sử)

- **11/12, "tự viết engine, sparrow chỉ làm thước đo":** kế hoạch là tự viết bộ xếp, thêm tìm kiếm "thử lại", rồi thêm AI dẫn đường (phương án 1→2), sparrow chỉ dùng để đo khoảng cách. Lý do lúc đó là quy định "giải pháp của chính nhóm" của giảng viên và nhóm không biết Rust.
- **Prototype engine tự viết** (`proto_engine.exe`, 25 file): mọi layout hợp lệ, nhưng biến thể A chỉ đạt trung vị **70 %** vải (kém sparrow 2 bộ, ≈ 6 s) và biến thể B **62 %** (kém 3,5 bộ, ≈ 8,5 s).
- **12/12, được thay bằng D1–D2:** vì code viết trước cuộc thi vốn không được điểm kỹ thuật, và chung kết chỉ viết GUI/ứng dụng, nhóm giữ sparrow làm dependency có pin và tập trung vào wrapper, checker và câu chuyện kinh doanh.
- Các phương án đã cân nhắc và loại: học tăng cường đầu-cuối (quá rủi ro với ~400 mảnh và 2 phút), viết lại phương pháp của sparrow bằng ngôn ngữ khác (phần phát hiện va chạm nhanh là khối việc lớn; Python thuần quá chậm), fork sparrow rồi sửa (bị loại: phần lõi không phải của nhóm, khó tách công lao).

## 7. Lịch

| Ngày | Mục tiêu |
|---|---|
| 11–13/12 | Checker, dependency sparrow, wrapper không bao giờ 0 điểm |
| 14–16/12 | Chiến lược nhiều seed / thời gian, benchmark tập góc xoay, ablation AI (tùy chọn) |
| 17–19/12 | Viết đề xuất với số liệu thật và so sánh trung thực với cận |
| 20/12 | Nộp đề xuất sớm |
| trước 26/12 | Public repo, khai báo toàn bộ code viết trước cuộc thi |
| Chung kết (24 h) | GUI và ứng dụng dựa trên bộ giải |

## 8. Câu chuyện kinh doanh (cho đề xuất)

Camera trên bàn cắt phát hiện lỗi vải; engine xếp **bộ hoàn chỉnh** né các lỗi đó; dashboard hiển thị lượng vải và tiền tiết kiệm được; **người vận hành duyệt** từng layout. Hướng tới sản xuất may mặc Việt Nam (ví dụ quần) và tận dụng thế mạnh AIoT của lab. Việc người duyệt và gán nhãn AI hỗ trợ tiêu chí AI có trách nhiệm. Bộ giải cho cuộc thi giữ riêng; xử lý lỗi vải là một chế độ bổ sung.

## 9. Câu hỏi còn mở

- Xác nhận bằng văn bản rằng được dùng lõi MIT bên ngoài (ban tổ chức và giảng viên).
- Ngôn ngữ cho wrapper/checker (Python hay Rust).
- Xoay liên tục hay tập góc rời rạc; số seed và cách chia thời gian trong 120 s.
- Ban tổ chức đo thời gian chạy thế nào, và máy chấm có bao nhiêu nhân.
- Mô hình AI có vượt qua ablation hay không.
