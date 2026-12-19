# Đề xuất Đề tài (Bản chỉnh sửa khả thi & có số liệu thực chứng)

**Tên đề tài (gợi ý):**
- **Tiếng Việt:** Hệ thống tối ưu hóa xếp rập hoàn chỉnh 2D bất quy tắc theo bộ với bảo đảm hình học chính xác và định hướng ứng dụng sản xuất may mặc
- **Tiếng Anh:** *Complete-Set 2D Irregular Strip Packing with Exact Geometric Verification and Adaptive Search Budgeting*

---

## B. MÔ TẢ ĐỀ TÀI

### B1. Tổng quan tình hình nghiên cứu trong và ngoài nước

Bài toán lập sơ đồ cắt vải (*Garment Marker Making*) thuộc lớp bài toán xếp hình bất quy tắc hai chiều trên dải băng có chiều rộng cố định (*2D Irregular Strip Packing Problem – 2DISPP*), một bài toán tối ưu hóa tổ hợp – hình học thuộc lớp NP-khó. Qua khảo sát các nghiên cứu hiện có, bài toán được tiếp cận theo ba hướng chính:

1. **Hướng hình học tính toán truyền thống (No-Fit Polygon – NFP):** Các công cụ phổ biến như SVGnest, Deepnest và nhiều nghiên cứu thuộc cộng đồng ESICUP (Bennell & Oliveira, 2008) tiền xử lý NFP kết hợp thuật toán di truyền (GA) hoặc tìm kiếm cục bộ. Tuy nhiên, khi các chi tiết rập có số đỉnh lớn (từ 96 đến 256 đỉnh) và nhiều vùng lõm sâu, việc dựng NFP tốn nhiều thời gian và dễ phát sinh suy biến hình học.
2. **Hướng giải quyết va chạm liên tục (Collision-Driven Packing – Sparrow / jagua-rs, 2024–2025):** Bộ giải mã nguồn mở **Sparrow** (giấy phép MIT, phát triển trên nền **jagua-rs**) kết hợp Tìm kiếm cục bộ có dẫn hướng (*Guided Local Search – GLS*), chiến lược Phá vỡ – Tái tạo (*Ruin & Recreate*) và cơ chế nén chiều dài dải (*Strip Compression*). Sparrow đạt mật độ xếp vượt trội trên đa giác bất quy tắc, nhưng về bản chất chỉ tối thiểu hóa chiều dài dải cho một tập mảnh cố định, chưa trực tiếp giải bài toán **tối đa hóa số bộ hoàn chỉnh $n$** trên khổ vải cố định $L \times W$, chưa hỗ trợ trực tiếp hình tròn nguyên bản và không có cơ chế tự đảm bảo khe hở tuyệt đối trước sai số $\varepsilon = 10^{-6}\text{ mm}$ (một vi phạm nhỏ dẫn tới toàn bộ lời giải bị tính 0 điểm).
3. **Hướng tích hợp học máy & ứng dụng công nghiệp may mặc:** Trong thực tiễn ngành may Việt Nam, bên cạnh bài toán tăng tỉ lệ sử dụng vải, bài toán mở rộng là né các vùng vải lỗi trên bàn cắt và hỗ trợ người vận hành kiểm duyệt sơ đồ cắt (*human-in-the-loop*). Các nghiên cứu học máy dẫn đường tìm kiếm (dự đoán tham số, chọn thứ tự/góc xoay hoặc phân bổ ngân sách tìm kiếm) có giá trị khi kết hợp cùng bộ giải hình học mạnh và được kiểm chứng bằng thí nghiệm bỏ-đi (*ablation study*).

---

### B2. Ý tưởng khoa học, tính cấp thiết và tính mới

**Tính cấp thiết:** Trên khổ vải cố định $L = 6000\text{ mm}, W = 1500\text{ mm}$, mục tiêu là xếp được nhiều **bộ hoàn chỉnh** $n$ nhất để tối thiểu hóa diện tích vải thừa $WA = L \cdot W - n \cdot A_{\text{bộ}}$, giữ khe hở tối thiểu giữa mọi cặp mảnh $g = 1\text{ mm}$ (không áp dụng khe với mép vải), không lật mảnh, sai số cho phép $\varepsilon = 10^{-6}\text{ mm}$ và tổng thời gian chạy $\le 120\text{ s}$/bài. Chỉ một lỗi khe hoặc một mảnh vượt mép sẽ khiến toàn bộ lời giải bị chấm $n = 0$.

**Ý tưởng khoa học và Đóng góp cụ thể** (không tuyên bố "đầu tiên", tập trung vào tổ hợp kỹ thuật giải quyết triệt để điểm nghẽn thực tế):

1. **Kiến trúc tìm kiếm hai tầng thích nghi theo ngân sách thời gian (*Adaptive Outer-Search + Collision-Driven Core*):**
   - **Tầng trong** kế thừa có kiểm soát bộ giải **Sparrow / jagua-rs** (giấy phép MIT, ghim phiên bản cố định) làm lõi GLS + Ruin & Recreate, thiết lập biên an toàn khe `min_item_separation = 1.01 mm` để bù sai số dấu phẩy động `f32` của engine, đồng thời nới chiều cao dải thêm $2 \times 1.00\text{ mm}$ và dịch ngược tọa độ sau khi xếp để thu hồi phần lề mép vải không cần khe.
   - **Tầng ngoài** tự động tìm $n$ tối đa trong hạn cứng $\approx 105\text{ s}$: khởi đầu bằng lần thăm dò an toàn ở $\lfloor 0.76 \times \text{cận diện tích} \rfloor$, ước lượng $n_{\text{pred}} = \lfloor L \cdot n_0 / L_0 \rfloor$ từ chiều dài thực đo, và kích hoạt cơ chế **cắt tỉa cứu bộ (`crop_to_L`)** nếu một lần thử $n$ cao bị tràn chiều dài $L$, kết hợp lùi an toàn về nghiệm hợp lệ tốt nhất trước đó.
2. **Biểu diễn hình tròn bảo toàn khe & Bộ kiểm tra vector chính xác (*Exact Vector Checker*):**
   - Hình tròn bán kính $r$ được chuyển thành **đa giác đều ngoại tiếp 48 cạnh** (có $r_{\text{ngoại tiếp}} = r / \cos(\pi/48)$, bao trọn hoàn toàn hình tròn thật) để đưa vào Sparrow, sau đó ánh xạ ngược chính xác về tọa độ tâm (`center`).
   - Toàn bộ nghiệm (cả đa giác gốc và **hình tròn thật**) đều được kiểm tra lại bằng **Exact Vector Checker** xây dựng trên `Shapely/GEOS + STRtree` (tính khoảng cách Euclid chính xác, khớp biến đổi cứng $\varepsilon = 10^{-6}\text{ mm}$). Mọi nghiệm không qua checker đều bị loại bỏ, đảm bảo **không bao giờ xuất kết quả 0 điểm**.
3. **Học máy có kiểm chứng (Ablation-Gated ML) & Giao diện JSON mở rộng cho sản xuất:**
   - Nghiên cứu mô hình học máy nhẹ dựa trên đặc trưng hình học của bộ rập để dự đoán cận $n$ khả thi, chọn tập góc xoay (liên tục vs rời rạc) hoặc phân bổ thời gian đa hạt giống (*multi-seed*); chỉ giữ lại thành phần AI nếu thí nghiệm ablation chứng minh cải thiện số bộ $n$ hoặc thời gian chạy.
   - Toàn bộ bộ giải giao tiếp qua chuẩn **JSON (Thư viện Python + CLI)**, sẵn sàng tích hợp với ứng dụng trực quan hóa và các ràng buộc mở rộng trong thực tế sản xuất may mặc (nhiều tấm vải, né vùng lỗi vải, báo cáo tiết kiệm vải với sự phê duyệt của người vận hành).

---

### B3. Kết quả nghiên cứu sơ khởi

Đội đã hoàn thiện bộ giải nền tảng, bộ kiểm tra vector chính xác và chạy thực nghiệm trên toàn bộ **1.000 bộ dữ liệu chuẩn** (`set_000000.json` – `set_000999.json`, mỗi file $L = 6000\text{ mm}, W = 1500\text{ mm}$) cùng bộ kiểm thử có hình tròn thật:

| Phương án / Đợt chạy | Số file | Hợp lệ (`valid`) | File 0 điểm | File > 110 s | Tổng `n` | Tổng `WA` ($\text{mm}^2$) | Tỉ lệ vải TB (`utilization`) | Thời gian max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Baseline B1** (Sparrow đơn lượt 10 s, $n = \lfloor 0.6 \times \text{cận} \rfloor$) | 1.000 | 1.000 / 1.000 | 0 | 0 | 13.315 | 3.829.877.841,77 | 57,45% | 12,953 s |
| **Pipeline B4 (Cổng 1)** (tìm $n$ thích nghi + `crop_to_L` + checker, hạn 105 s) | **1.000** | **1.000 / 1.000** | **0** | **0** | **17.818** | **2.057.757.847,36** | **77,14%** | **104,615 s** |
| **Kiểm thử B2 hình tròn** (`circle_test`: đa giác lõm + chữ nhật + hình tròn) | 1 | 1 / 1 | 0 | 0 | 28 | 253.513,34 | 78,87% | 12–15 s |

**Các chỉ số kỹ thuật nổi bật đo được trên 1.000 file của Pipeline B4:**
- **Hiệu quả vượt trội so với baseline B1:** Thắng B1 trên cả **1.000 / 1.000 file**, tăng **+4.503 bộ (+33,82%)**, giảm **1.772.119.994,41 $\text{mm}^2$** diện tích vải thừa (**−46,27% WA**).
- **Phân bố tỉ lệ sử dụng vải:** Trung vị **77,44%**, cao nhất đạt **85,37%** (`set_000295.json`, 31 bộ), thấp nhất **66,17%**.
- **Độ an toàn hình học & thời gian:**
  - `min_gap` nhỏ nhất toàn bộ 1.000 file là **1,008638 mm** (luôn lớn hơn ngưỡng $1,000000 - 10^{-6}\text{ mm}$).
  - Sai số khớp biến đổi cứng lớn nhất là **$9{,}343 \times 10^{-11}\text{ mm}$** (nhỏ hơn ngưỡng $\varepsilon = 10^{-6}\text{ mm}$ tới $10^4$ lần).
  - Cơ chế `crop_to_L` đã cứu thành công các bộ hợp lệ trên **134 / 1.000 file** khi lần thử $n$ cao vượt chiều dài $L$.
- **Dư địa cải tiến:** So với cận trên diện tích (~82,5% trên các lượt chạy thử nghiệm dài), khoảng cách còn lại khoảng 1–2 bộ ở các file khó, là mục tiêu cho chiến lược **đa hạt giống (multi-seed)** và tối ưu tham số ở giai đoạn tiếp theo.

---

### B4. Tài liệu tham khảo

1. Gardeyn, J., & Vanden Berghe, G. (2024–2025). *Sparrow: Collision-Driven 2D Irregular Strip Packing* và *jagua-rs* (MIT License). KU Leuven. https://github.com/JeroenGar/sparrow
2. Bennell, J. A., & Oliveira, J. F. (2008). The geometry of nesting problems: A tutorial. *European Journal of Operational Research*, 184(2), 397–415.
3. Gillies, S., et al. *Shapely: Manipulation and analysis of geometric objects* (dựa trên thư viện C/C++ GEOS).
4. Bộ dữ liệu huấn luyện IT Hackathon 2026 (1.000 mẫu rập 2D). https://github.com/miqua2308/ITHackathon

---

### B5. Kế hoạch và phương pháp nghiên cứu

#### B5.1. Mục tiêu
- Đảm bảo **100% lời giải hợp lệ về mặt hình học** (0 file 0 điểm, sai số khớp cứng và khe cắt kiểm chứng bởi Exact Vector Checker $\le 10^{-6}\text{ mm}$ cho cả đa giác lõm và hình tròn thật).
- Tối đa hóa tổng số bộ hoàn chỉnh $n$ (giảm thiểu $WA$) trong giới hạn thời gian $< 110\text{ s}$/file trên CPU thông thường.
- Tổ chức phần mềm theo kiến trúc mô-đun JSON độc lập để mở rộng nhanh sang ứng dụng trực quan hóa và bài toán phát triển thêm ở Vòng Chung kết.

#### B5.2. Nội dung thực hiện
1. **Nội dung 1 — Chuẩn hóa I/O và Bộ kiểm tra vector chính xác (Exact Vector Checker):** Xây dựng bộ đọc/ghi JSON chuẩn cuộc thi (xuất $\ge 10$ chữ số thập phân, giữ đúng thứ tự đỉnh gốc, hình tròn chỉ xuất tâm) và checker vector dùng `Shapely + STRtree` kiểm tra toàn bộ ca biên (khe đúng 1 mm, mảnh tràn mép, biến đổi cứng, bộ thiếu mảnh, hình tròn thật) trong $< 0{,}25\text{ s}$/file.
2. **Nội dung 2 — Pipeline tìm $n$ bất khả xâm phạm & Xử lý hình tròn:** Triển khai wrapper chuyển đổi đa giác ngoại tiếp 48 cạnh cho hình tròn, cơ chế khôi phục lề biên vải, tìm $n$ thích nghi (`0.76 × cận` → `n_pred`), `crop_to_L` và lùi về $n$ hợp lệ tốt nhất trong hạn cứng $105\text{ s}$.
3. **Nội dung 3 — Chiến lược giành $n+1$ và Thí nghiệm AI có kiểm chứng:** Khảo sát chiến lược chia thời gian đa hạt giống (multi-seed), so sánh tập góc xoay rời rạc và liên tục, đồng thời thử nghiệm mô hình dự đoán $n_{\max}$ / tham số (chỉ giữ lại nếu vượt qua kiểm chứng ablation trên cùng khung benchmark 1.000 file).
4. **Nội dung 4 — Ứng dụng trực quan hóa và Vận hành sơ đồ cắt (Vòng Chung kết):** Xây dựng ứng dụng web/giao diện gọi bộ giải qua JSON, hiển thị sơ đồ cắt vector phân màu theo `set_id`, tô nổi bật vị trí khe hở gần ngưỡng, thống kê diện tích/tỉ lệ tiết kiệm vải và hỗ trợ người vận hành duyệt sơ đồ cắt cùng các ràng buộc phát triển thêm.

---

### B6. Sản phẩm của đề tài

1. **01 Bộ giải xếp rập hoàn chỉnh (Thư viện Python + CLI chuẩn JSON):** Nhận đầu vào JSON bài toán, xuất lời giải JSON tối đa hóa số bộ hoàn chỉnh $n$ trong giới hạn thời gian cấu hình ($\le 105\text{ s}$), sử dụng lõi Sparrow/jagua-rs (MIT).
2. **01 Bộ kiểm tra hợp lệ hình học chính xác (Exact Vector Checker):** Kiểm chứng độc lập cả đa giác lõm và hình tròn thật với độ chính xác $\varepsilon = 10^{-6}\text{ mm}$.
3. **01 Ứng dụng trực quan hóa và vận hành sơ đồ cắt vải:** Cho phép tải đề, chạy bộ giải, kiểm tra hợp lệ, hiển thị trực quan sơ đồ cắt theo từng bộ sản phẩm, thống kê tiết kiệm vải và hỗ trợ người vận hành duyệt kết quả.
