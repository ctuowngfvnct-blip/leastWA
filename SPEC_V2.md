# Chiến lược proposal: viết cho PPJ, không chỉ cho vòng loại

Dec 17, 2026 · @ctuowngf

## Tóm tắt

Proposal nên viết như một **đề xuất hợp tác R&D có lộ trình và cổng kiểm chứng gửi PPJ**, với bài thi vòng loại là bằng chứng đầu tiên, không phải đích đến.

1. **PPJ không phải doanh nghiệp “chưa số hóa”.** Họ là tập đoàn may dọc (sợi, vải, may, wash) với khoảng 25–28 nhà máy, làm quần jean cho Lee, Wrangler, Dickies, M&S. Họ đã dùng Lectra, Gerber, Optitex, CLO, ERP WFX. Viết “phần mềm giúp xếp sơ đồ tiết kiệm vải” là bán cho họ thứ họ đã mua rồi.
2. **Bộ dữ liệu là đường viền rập quần thật**, tức chính sản phẩm của họ. Đề bài là bài toán thật của xưởng cắt, được đơn giản hóa để chấm được.
3. **Giải thưởng nhỏ (15,5 triệu) nhưng thể lệ có hẳn Điều 21** về quyền ưu tiên đàm phán 60 ngày để phát triển tiếp, li-xăng, ươm tạo, tuyển đội. Đó là thứ họ thật sự mua: một lựa chọn R&D rẻ và một đội kỹ sư.
4. **Đội được chọn và được tài trợ** là đội vừa có số liệu thật trên bài thi, vừa nói được ngôn ngữ xưởng cắt, vừa đưa ra bước thử nhỏ, đo được, không phá hệ thống họ đang chạy.
5. **Không viễn vông** nghĩa là mỗi tầm nhìn đều có: dữ liệu nào cần, KPI nào đo, ai duyệt, khi nào dừng. Tầm nhìn chiếm khoảng 30–40% proposal; phần còn lại vẫn phải chứng minh lõi kỹ thuật, vì Ban Giám khảo 5 người gồm cả giảng viên, chuyên gia AI/CNTT lẫn đại diện doanh nghiệp.

## PPJ là ai, và điều đó nói lên gì

PPJ là nhà sản xuất may mặc tích hợp dọc, đã đầu tư mạnh vào số hóa, đang chịu áp lực chi phí và xanh hóa từ nhãn hàng, và thiếu nhân lực kỹ thuật trong nước.

| Điều đã biết | Nguồn | Điều nó nói lên cho proposal |
| --- | --- | --- |
| Khoảng 25–28 nhà máy, 245 chuyền may, hơn 5.000 lao động, tự nhận top 5 xuất khẩu dệt may Việt Nam | [WFX](https://www.worldfashionexchange.com/customers/ppj.html), [VTI](https://vti.com.vn/vti-deploys-device-and-maintenance-management-system-mms-x-at-ppj-group-textile-factory-chain/) | 1% vải ở quy mô này là tiền thật. Giải pháp phải chạy được ở nhiều nhà máy, không chỉ một máy tính |
| Khách hàng: Lee, Wrangler, Dickies, M&S, Armani, Vineyard Vines…; có 50 máy laser, wash, phòng thí nghiệm | [ppj-international.com](https://ppj-international.com/) | Trọng tâm là quần, đặc biệt denim. Dữ liệu đề là rập quần thật, nên ví dụ trong proposal nên nói về quần jean |
| Đã dùng phần mềm rập Lectra, Gerber, Optitex; 3D CLO, Browzwear; ERP WFX + FastReact; Coats Digital | [ppj-international.com](https://ppj-international.com/), [WFX](https://www.worldfashionexchange.com/customers/ppj.html) | Họ đã có phần mềm xếp sơ đồ thương mại. Đừng hứa thay thế. Hãy là lõi tối ưu mà họ sở hữu, nối được vào ERP, giải các việc phần mềm đóng gói làm chưa tới |
| Lý do lên ERP: dữ liệu vật tư, bán thành phẩm giữa các nhà máy khó theo dõi, báo cáo không nhất quán, lỗi phát hiện muộn | [WFX](https://www.worldfashionexchange.com/customers/ppj.html) | Nỗi đau của họ là dữ liệu và minh bạch giữa nhà máy, không chỉ thuật toán. Kết quả của mình phải thành con số chảy vào hệ thống của họ |
| 2023 thuê VTI làm hệ thống quản lý thiết bị, có bàn về AI và IoT thu thập dữ liệu sản xuất thời gian thực | [VTI](https://vti.com.vn/vti-deploys-device-and-maintenance-management-system-mms-x-at-ppj-group-textile-factory-chain/) | Họ đã quen thuê đối tác làm phần mềm riêng. Một đội sinh viên AIoT là nguồn rẻ hơn cho cùng hướng đó |
| Mục tiêu xanh: 2030 tái chế 30% chất thải rắn, không chôn lấp; 3D giảm gần 30% mẫu vật lý (khoảng 3.000 mẫu/tháng) | [Bộ Công Thương](https://moit.gov.vn/phat-trien-ben-vung/hien-thuc-hoa-muc-tieu-san-xuat-sach-toan-dien-kinh-nghiem-tu-ppj-group.html) | Vải thừa là chất thải rắn. Giảm vải thừa vừa là tiền vừa là chỉ số ESG họ báo cáo cho nhãn hàng. Họ thích kết quả nói bằng số kiểu “giảm 30%, 3.000 mẫu/tháng” |
| Chủ tịch nói nhân lực kỹ thuật trong nước còn thiếu, vẫn phải thuê chuyên gia nước ngoài | [Bộ Công Thương](https://moit.gov.vn/phat-trien-ben-vung/hien-thuc-hoa-muc-tieu-san-xuat-sach-toan-dien-kinh-nghiem-tu-ppj-group.html) | Cuộc thi là kênh tìm người. Đội phải trông như một nhóm có thể tiếp tục làm việc lâu dài |
| Thể lệ: Điều 21 quyền ưu tiên đàm phán 60 ngày (chuyển nhượng, li-xăng, đồng phát triển, ươm tạo, tuyển dụng); giải nào cũng kèm ưu tiên ươm tạo, thực tập; có giải riêng do NTT bình chọn | Thể lệ, Điều 17, 21 | Họ đã viết sẵn đường cho việc phát triển tiếp. Proposal nên chỉ ra bước tiếp theo rõ ràng để họ dùng đường đó |

Vì vậy câu hỏi PPJ đặt ra khi đọc proposal không phải “thuật toán có hay không” mà là “cái này có chạy được ở xưởng cắt của tôi, nối vào hệ thống của tôi, và đáng để tôi bỏ thêm tiền không”.

## PPJ tìm giá trị gì ở cuộc thi

Với 15,5 triệu giải Nhất, PPJ đang mua bốn thứ rẻ hơn nhiều so với thuê một công ty phần mềm. Thứ tự dưới đây là phán đoán của mình từ các nguồn ở trên, không phải lời PPJ nói.

1. **Một lựa chọn R&D rẻ, rủi ro thấp.** Họ ra một bài toán thật, xem 10 đội thử, rồi chỉ đàm phán với đội đáng tiền. Mất ít, có quyền ưu tiên 60 ngày.
2. **Người.** Đội sinh viên giỏi về tối ưu và AI là thứ họ đang thiếu. Giải nào cũng kèm ưu tiên ươm tạo, thực tập.
3. **Một lõi công nghệ họ có thể sở hữu hoặc li-xăng.** Phần mềm như Lectra, Gerber tính phí bản quyền theo máy và là hộp đen. Một lõi mở, chạy trên máy của họ, gọi được từ ERP, là thứ họ không mua được ngoài thị trường với giá sinh viên.
4. **Câu chuyện thương hiệu và ESG.** Hợp tác với trường đại học, giảm chất thải vải bằng AI là nội dung đẹp cho báo cáo bền vững và nhãn hàng.

Điều họ **không** cần: một demo đẹp chạy một lần, một con số “tiết kiệm hàng tỷ” không có cơ sở, hay một hệ thống đòi thay toàn bộ quy trình đang chạy.

### Bài thi khớp với xưởng cắt ở đâu

Đây là điểm mạnh nhất để viết, và phải nói đúng. Xưởng cắt thường làm bài toán ngược với đề: khổ vải cố định, tìm **chiều dài sơ đồ ngắn nhất** cho một tỷ lệ cỡ (marker making), rồi lên kế hoạch số lớp trải và số sơ đồ cho cả đơn hàng (cut order planning). Đề thi cố định tấm vải và tìm số bộ tối đa.

Lõi của đội là Hybrid Portfolio dẫn dắt bởi AI: pha 1 xếp khối lặp ăn khớp để có sàn an toàn, pha 2 tìm kiếm toàn cục để leo thêm n+1, và một mô hình AI nhẹ chia ngân sách thời gian. Thành phần tìm kiếm toàn cục (sparrow trên jagua-rs) **vốn là bộ giải strip packing, tức đúng dạng bài toán chiều dài sơ đồ**; bài thi là một lớp bọc tìm n trên lõi đó. Câu này cho phép viết: “chúng tôi không xây công cụ cho một cuộc thi, chúng tôi xây lõi giải bài toán xưởng cắt làm hằng ngày, và bài thi là phép thử đầu tiên”. Câu đó đúng về kỹ thuật, không phải nói quá.

Giá trị nên trình bày bằng công thức, không bằng số bịa:

```latex
\text{Tiết kiệm/năm} \approx \text{chi phí vải/năm} \times \Delta\text{hiệu suất sơ đồ (điểm \%)}
```

Vải thường chiếm khoảng 50–70% giá thành may ([Apparel Resources](https://apparelresources.com/business-news/manufacturing/fabric-utilization-i-cut-order-planning/)). Mình chưa có số chi phí vải của PPJ, nên proposal chỉ nên đưa công thức và một ví dụ có ghi rõ là giả định, để PPJ tự thay số của họ.

## Đội nào được vào chung kết và được tài trợ tiếp

Vòng loại chấm “ý tưởng sơ bộ” (Thể lệ Điều 8), nên proposal là thứ duy nhất họ thấy. Đội được chọn và được mời đàm phán là đội làm giám khảo tin được sáu điều dưới đây, và mỗi điều phải có bằng chứng trong proposal.

| Họ cần tin rằng | Bằng chứng đội mình đưa được | Viết ở mục |
| --- | --- | --- |
| Đội giải được bài thi, không chỉ nói | Số liệu benchmark thật: số bộ đạt được so với cận trên diện tích, 0 file bị 0 điểm, thời gian dưới 2 phút, checker riêng xác nhận | B3 |
| Đội hiểu xưởng cắt, không chỉ hiểu thuật toán | Dùng đúng từ: sơ đồ, hiệu suất sơ đồ, tỷ lệ cỡ, trải vải, định mức. Chỉ ra bài thi là dạng riêng của marker making | B1, B2 |
| Giải pháp ghép vào hệ thống họ đang có | Lõi nhận JSON, trả JSON; chạy như thư viện, CLI hoặc dịch vụ API; nhập/xuất được định dạng rập từ phần mềm CAD (DXF) ở giai đoạn sau | B5, B6 |
| Rủi ro thử nghiệm thấp | Pilot “chạy bóng” trên đơn hàng cũ, so với sơ đồ họ đã cắt, không đụng vào sản xuất thật; có KPI và điểm dừng | B5 |
| Không vướng pháp lý khi thương mại hóa | Lõi sparrow và jagua-rs giấy phép MIT, cho phép dùng thương mại; khai báo đủ theo Điều 22 | B4, B5 |
| Đội còn ở đó sau cuộc thi | Đội 5 người từ phòng thí nghiệm AIoT có hạ tầng; có kế hoạch 3–6 tháng sau cuộc thi | B5 |

Điều thường làm đội bị loại ở vòng hồ sơ: hứa quá sức (“AI đầu tiên”, “thay thế Lectra”, “tiết kiệm 20% vải”), không có số liệu, hoặc chỉ nói về thuật toán mà không nói nó giúp ai làm gì.

Một lưu ý: theo Điều 14, giám khảo chấm không được biết đội có muốn hợp tác với nhà tài trợ hay không. Vì vậy proposal nói về **giá trị và lộ trình**, không cần viết “chúng tôi mong được PPJ tài trợ”.

## Proposal chất lượng mà không viễn vông

Một proposal tốt ở đây có một mạch duy nhất: **bài toán thật của xưởng cắt → lõi đã chứng minh trên bài thi → lộ trình có cổng kiểm chứng để đưa vào xưởng**. Mỗi mục của mẫu S1 đều phục vụ mạch đó.

### Tầm nhìn trong một câu

> Xây một lõi tối ưu sơ đồ cắt mà doanh nghiệp may Việt Nam làm chủ, bắt đầu từ bài toán xếp tối đa bộ rập của cuộc thi, rồi mở rộng từng bước sang chiều dài sơ đồ, kế hoạch cắt cho cả đơn hàng và báo cáo vải thừa, mỗi bước đều đo được bằng số.

### Tên đề tài (A2), gợi ý

- Tiếng Việt: *Lõi tối ưu sơ đồ cắt dẫn dắt bởi AI cho ngành may: kết hợp xếp khối lặp ăn khớp và tìm kiếm toàn cục để xếp* *tối đa bộ rập đa giác xoay tự do với ràng buộc khe dao*
- Tiếng Anh: *An AI-Guided Hybrid Optimization Core for Garment Marker Making: Interlocking Tiling and Global Search for Maximizing Complete Pattern Sets under* *Cutting-Gap Constraints*

Tên vừa đáp đúng đề thi (bắt buộc theo mẫu), vừa nói ra hướng dài hạn.

### Viết gì ở từng mục

| Mục | Phải có | Phần tầm nhìn, viết sao cho không viễn vông |
| --- | --- | --- |
| B1 Tổng quan | Nesting 2D: NFP, Bottom-Left Fill, metaheuristic, tối thiểu hóa chồng lấn (sparrow 2025), xếp khối lặp tuần hoàn, học máy dẫn dắt tìm kiếm. Phần mềm thương mại: Lectra, Gerber AccuMark, Optitex | Nêu vấn đề còn tồn tại ở góc doanh nghiệp: phần mềm đóng, phí theo máy, khó thêm ràng buộc riêng, khó nối kết quả vào ERP. Câu nào về doanh nghiệp Việt Nam phải có nguồn |
| B2 Ý tưởng, cấp thiết, tính mới | Vải chiếm 50–70% giá thành; WA của đề chính là vải thừa; mỗi bộ thêm là một sản phẩm không tốn thêm vải | Không dùng chữ tổ hợp. Nêu **3 đóng góp đội tự làm, mỗi cái có số đo**: (1) Hybrid Portfolio: xếp khối lặp ăn khớp lập sàn an toàn, rồi tìm kiếm toàn cục leo n+1; (2) mô hình AI nhẹ (dưới 2,1 ms trên CPU) dự đoán n\* và chia ngân sách thời gian, có ablation: +4 bộ và nhanh hơn 29,36 s/bài so với khi tắt AI; (3) checker chính xác cùng 5 tầng cận trên hình học chặt, cho biết lời giải còn cách tối ưu bao xa. Ghi rõ sparrow (MIT) là thành phần đã có; tính mới nằm ở phần đội tự làm. Lợi ích cho ngành: tiền vải và chất thải rắn |
| B3 Kết quả sơ khởi | Đã có số liệu. Trên 1.000 file, hướng ban đầu (Two-Phase Global Sparrow) đạt 17.818 bộ, 77,14% vải, 1.000/1.000 hợp lệ, 0 quá giờ. Trên Sample-30 (30 bài phân tầng, 105 s/bài), AI-Guided Hybrid Portfolio đạt 546 bộ so với 530, ít hơn 5,20 m² vải thừa, thời gian trung bình 72,0 s so với 103,7 s, 30/30 hợp lệ. 5/5 file khớp Web Checker của BTC. Kèm một hình sơ đồ | Ghi thật giới hạn: AI-Guided mới đo trên 30 bài, chưa chạy đủ 1.000; còn 2/30 bài thua hướng ban đầu; ở ngân sách 28 s AI làm kết quả kém hơn nên chỉ bật ở 105 s. Thành thật là bằng chứng mạnh nhất rằng đội đo thật |
| B4 Tài liệu | sparrow, jagua-rs (MIT), bài báo nesting, dataset BTC | Thêm nguồn về chi phí vải và PPJ nếu trích |
| B5.1 Mục tiêu | Mục tiêu cuộc thi đo được: 0 file 0 điểm, ≤ 110 s, n gần cận. Nêu rõ cách dùng thời gian: dùng ngân sách 2 phút để thử thêm n+1, và dừng sớm khi n đã chạm cận trên, vì khi WA bằng nhau thì đội chạy nhanh hơn thắng. AI điều phối giúp cả hai: thêm bộ và giảm thời gian trung bình khoảng 30% | Mục tiêu ứng dụng đo được trong pilot: hiệu suất sơ đồ so với sơ đồ xưởng đã dùng, thời gian lập sơ đồ |
| B5.2 Nội dung | Nội dung 1: lõi Hybrid Portfolio + checker. Nội dung 2: mô hình AI điều phối và benchmark so với các hướng khác (BLF+NFP, sparrow một pha và hai pha, xếp khối lặp), có ablation. Nội dung 3: ứng dụng vận hành | Nội dung 4: lộ trình sau cuộc thi (hình dưới), mỗi giai đoạn có đầu vào, KPI, cổng dừng. AI có trách nhiệm: người làm sơ đồ luôn duyệt trước khi cắt |
| B6 Sản phẩm | 1 lõi (thư viện, CLI, API JSON), 1 checker, 1 ứng dụng web lập, xem, duyệt sơ đồ có báo cáo vải thừa, 1 báo cáo benchmark | B6 là sản phẩm đội cam kết làm, không chỉ thứ đã có. Đăng ký cả ứng dụng thì việc làm app ở chung kết là “kế thừa và phát triển thêm” đúng luật. Code viết trong 24 giờ vẫn được chấm đủ; chỉ code viết trước (lõi) là không được điểm sáng tạo, kỹ thuật. Nên hỏi BTC xác nhận ở buổi 22/12 |

### Cách viết B5.2 theo dạng nghiên cứu

B5.2 hỏi **công việc nghiên cứu của đề tài**: làm những phần việc nào, làm bằng cách nào, dữ liệu lấy ở đâu, đo bằng gì, và vì sao chọn cách đó. Nội dung 4 (lộ trình, kèm hình) cũng viết đủ ba ý: mục tiêu, cách đo ở mỗi giai đoạn, và vì sao chia giai đoạn có cổng.

Mỗi nội dung viết theo đúng ba ý của mẫu. Ví dụ một nội dung:

**Nội dung 2: Đánh giá bộ giải trên bộ dữ liệu rập quần**

- **Mục tiêu nội dung:** đo bộ giải đạt bao nhiêu phần trăm cận trên số bộ, với 0 file bị 0 điểm và dưới 2 phút mỗi file. Phục vụ mục tiêu chung là n lớn nhất, WA nhỏ nhất.
- **Phương pháp:**
  - Dữ liệu và chọn mẫu: 1000 file của BTC. Bộ Sample-30 gồm 30 bài chọn phân tầng theo số loại mảnh (6–16) và số mảnh (8–40) để thử nhanh. Thêm dữ liệu tự tạo có hình tròn, vì tập huấn luyện không có. Mô hình AI huấn luyện trên 970 bài còn lại, tách hẳn khỏi Sample-30 để không rò rỉ dữ liệu.
  - Thu thập số liệu: mỗi file chạy với nhiều seed, ghi n, WA, thời gian và kết quả checker; chạy phân tán trên 5 máy.
  - Chỉ số: tổng WA, n so với cận trên, số file 0 điểm, thời gian trung vị và lớn nhất.
  - Lý giải lựa chọn: vì sao chọn Hybrid Portfolio (trên cùng 30 bài ở 28 s: BLF+NFP 235 bộ, sparrow 514, xếp khối lặp 545; ở 105 s bản có AI dẫn đầu); vì sao cần checker riêng (một lỗi khe là bộ test bị tính WA tối đa); vì sao so với cận trên thay vì chỉ so với chính mình.

Các nội dung khác viết cùng khuôn: Nội dung 1 xây lõi, checker và chiến lược thời gian 2 phút; Nội dung 3 ứng dụng trực quan hóa; Nội dung 4 lộ trình.

### Chi tiết cho thấy đội hiểu xưởng cắt

Những câu này ngắn nhưng là thứ đại diện doanh nghiệp sẽ để ý. Nên kiểm chứng với thầy hoặc người trong ngành trước khi viết.

- **Canh sợi:** đề cho xoay tự do, nhưng trên vải thật mảnh thường chỉ được xoay 0° hoặc 180° theo canh sợi, đôi khi nghiêng vài độ. Lõi đã hỗ trợ tập góc rời rạc, nên đổi sang luật thật là thay tham số, không phải viết lại.
- **Denim:** khác màu giữa các cuộn, co rút sau wash, khổ vải thực khác khổ danh nghĩa. Đây là ràng buộc cho giai đoạn tích hợp, chỉ nêu, không hứa giải ngay.
- **Định mức lúc báo giá:** ước tính nhanh mét vải mỗi sản phẩm khi nhận yêu cầu báo giá là một ứng dụng nhỏ, giá trị rõ, và dùng thẳng thế mạnh “tìm n trong 2 phút” của bài thi.

### Nên và không nên viết

| Không nên | Nên |
| --- | --- |
| “Giải pháp AI đầu tiên tại Việt Nam” | “Kết hợp lõi nesting hiện đại với checker và chiến lược thời gian riêng, đã thử trên N file rập quần thật” |
| “Thay thế Lectra, Gerber” | “Lõi doanh nghiệp tự sở hữu, chạy cạnh hệ thống hiện có, gọi được từ ERP” |
| “Tiết kiệm hàng tỷ đồng mỗi năm” | Công thức tiết kiệm + một ví dụ ghi rõ giả định |
| “Camera AI phát hiện lỗi vải” như một phần sản phẩm | Một dòng ở hướng mở rộng dài hạn, gắn với thế mạnh AIoT của lab |
| Chữ “AI” ở mọi câu | AI chỉ ở chỗ có ablation chứng minh nó giúp; phần còn lại gọi đúng tên là tối ưu |
| “Mong nhà tài trợ đầu tư” | Bước pilot cụ thể: cần gì từ xưởng, mất bao lâu, đo gì |

### Lộ trình có cổng kiểm chứng (đưa vào B5.2, Nội dung 4)

*Diagram: Mỗi giai đoạn chỉ mở khi giai đoạn trước qua cổng đo bằng số (lộ trình đề xuất · 4 giai đoạn, 4 cổng)*

Pilot chạy bóng là bước nhỏ nhất PPJ có thể nói “có”: chỉ cần dữ liệu cũ, không đụng sản xuất, và có điểm dừng rõ. Thời lượng là đề xuất của đội, chưa bàn với PPJ.

## Việc cần làm trước khi nộp 19/12

- [ ] Chốt bảng số liệu B3 từ lượt benchmark mới nhất (đã có 1.000 file cho hướng ban đầu và Sample-30 cho AI-Guided; nếu kịp, chạy AI-Guided đủ 1.000 file)
- [ ] Hỏi thầy hoặc người quen trong ngành may để kiểm chứng ba chi tiết xưởng cắt (canh sợi, denim, định mức báo giá)
- [ ] Chọn tên đề tài và câu tầm nhìn, đặt chúng ở đầu B2
- [ ] Viết công thức giá trị kèm một ví dụ ghi rõ là giả định
- [ ] Đưa lộ trình 4 giai đoạn vào B5.2 (Nội dung 4), mỗi giai đoạn một KPI và một cổng dừng
- [ ] Rà cả bài theo bảng “Nên và không nên viết”

## Nguồn

- [PPJ International: trang chủ](https://ppj-international.com/) và [tầm nhìn, sứ mệnh](https://ppj-international.com/vision-mission.html)
- [WFX: case study PPJ](https://www.worldfashionexchange.com/customers/ppj.html)
- [VTI triển khai MMS-X tại PPJ (2023)](https://vti.com.vn/vti-deploys-device-and-maintenance-management-system-mms-x-at-ppj-group-textile-factory-chain/)
- [Bộ Công Thương: kinh nghiệm sản xuất sạch của PPJ Group (07/2025)](https://moit.gov.vn/phat-trien-ben-vung/hien-thuc-hoa-muc-tieu-san-xuat-sach-toan-dien-kinh-nghiem-tu-ppj-group.html)
- [Apparel Resources: fabric utilization and cut order planning](https://apparelresources.com/business-news/manufacturing/fabric-utilization-i-cut-order-planning/)
- Thể lệ và Đề thi IT Hackathon 2026 (Điều 8, 14, 15, 17, 21, 22); báo cáo `gap_vs_upper_bound.md` của đội
