# 📖 HƯỚNG DẪN HỆ THỐNG AUTO TRANSLATE NOVEL & DATA STREAM

Hệ thống bao gồm bộ giải pháp cào dữ liệu văn bản thô từ các trang web (giả lập vân tay bảo mật Chrome bypass HTTP 403), tự động phân tách khối dữ liệu dưới 1200 ký tự chống nghẽn và dịch thuật song ngữ thông minh sang 
	**Tiếng Việt (VI)** 
	**Tiếng Anh (EN)**. 

Hệ thống được thiết kế theo mô hình kiến trúc module hóa: Toàn bộ xử lý Logic Core được tập trung tại một nơi, các giao diện điều khiển (Terminal, Local GUI, Company GUI) tái sử dụng mã nguồn giúp hệ thống hoạt động ổn định, dễ dàng nâng cấp và bảo trì.

---

## 🛠️ 1. Cấu Hình Môi Trường (`requirements.txt`)

Tệp quản lý toàn bộ các thư viện Python cần thiết, bóc tách các phiên bản tối ưu nhằm tránh xung đột TLS/SSL đối với mạng nội bộ doanh nghiệp cũng như hệ thống tường lửa (Firewall) của Google.

* **`curl_cffi`**: Thư viện cốt lõi dùng để bọc mã hóa gói tin JA3/TLS, giả lập chính xác hành vi của trình duyệt Google Chrome thật nhằm vượt qua cơ chế phòng chống bot, DDoS và lỗi HTTP 403 Forbidden.
* **`beautifulsoup4`**: Trình phân tích cú pháp HTML mạnh mẽ, hỗ trợ bóc tách biểu thức DOM tĩnh, trích xuất chuẩn xác tiêu đề h1 và các khối văn bản nằm trong thẻ `<p>`.
* **`urllib3`**: Hỗ trợ xử lý kết nối HTTP nâng cao, cấu hình tắt cảnh báo bảo mật (`InsecureRequestWarning`) khi chạy trong mạng doanh nghiệp có SSL Inspection.

### Lệnh cài đặt nhanh:
```bash
pip install -r requirements.txt

---

## ⚙️ 2. Nhân Xử Lý Trung Tâm (core.py)
Đóng vai trò là Back-end Core Engine của toàn bộ hệ thống. Chứa các hàm xử lý dữ liệu thô, gọi API biên dịch và quản lý việc lưu trữ tệp tin độc lập thông qua giao diện dòng lệnh (Terminal).

Các hàm chức năng chính:
get_content_p(url): Thực hiện gửi Request giả lập Chrome, tải mã nguồn HTML của trang truyện, tự động bóc tách tiêu đề chương (<h1>) và quét sâu tìm nội dung văn bản truyện nằm trong các thẻ cấu trúc (.content p, #content p, div[class*="content"] p).

google_translate_free(text, to_lang): Đóng gói tham số truyền dữ liệu đến Endpoint của Google Translate, thiết lập Headers định danh Chrome.

auto_increment_url(url) / auto_decrement_url(url): Sử dụng Regular Expression (re) để tìm, phân tích cú pháp và tự động tăng/giảm chỉ số số chương ở cuối đường dẫn URL nhằm chuyển chương mượt mà.

split_and_translate(text_list, target_lang, sleep_time, progress_callback): Chia nhỏ mảng văn bản thô thành các đoạn chuỗi có độ dài < 1200 ký tự (tránh lỗi tràn dòng hoặc từ chối dịch từ API), thiết lập thời gian trễ ngẫu nhiên (time.sleep) để chống quét bot.

translate_and_save(...): Hàm độc lập dành riêng cho chế độ Terminal, thực hiện dịch tuần tự văn bản và xuất bản dịch trực tiếp ra file theo mẫu log phân đoạn (█, 🔗, ⏱, ─). Hàm tự động nhận diện ngôn ngữ đích để ghi file riêng biệt (sys_session_report_VI.txt hoặc sys_session_report_EN.txt).

---

## 🏠 3. Giao Diện Cá Nhân Offline (local.py)
Ứng dụng giao diện đồ họa (GUI) phát triển trên nền tảng thư viện tkinter, được tối ưu hóa cho trải nghiệm đọc truyện và dịch thuật cá nhân tại nhà một cách trực quan.

Cơ chế hoạt động & Điểm tối ưu:
Tái sử dụng Lõi (Core Reusability): Nhúng trực tiếp module core (import core). Toàn bộ tiến trình cào dữ liệu, chia khối văn bản và dịch thuật đều gọi từ core.py, giúp loại bỏ hoàn toàn mã nguồn trùng lặp.

Xử lý đa luồng (threading): Tiến trình tải dữ liệu từ URL và tiến trình dịch được đóng gói chạy ngầm (daemon=True), giúp giao diện GUI luôn mượt mà, không bị treo đơ (Not Responding) trong lúc chờ phản hồi mạng.

Khắc phục lỗi tạo file khi đổi ngôn ngữ: Tên file lưu trữ được tính toán động dựa trên tiêu đề truyện thực tế kết hợp mã ngôn ngữ ({Tên_Truện} - BanDich VI.txt hoặc {Tên_Truện} - BanDich EN.txt). Khi người dùng đổi lựa chọn Radio Button từ Việt sang Anh (hoặc ngược lại) giữa các chương, hệ thống tự động kiểm tra, khởi tạo file mới tương ứng, không bao giờ ghi đè lẫn lộn ngôn ngữ.

Thanh tiến trình trực quan: Hiển thị chính xác tiến độ dịch theo tỷ lệ Khối hiện tại / Tổng số khối văn bản thông qua ttk.Progressbar.

---

## 🏢 4. Giao Diện Tự Động Doanh Nghiệp (company.py)
Phiên bản GUI cao cấp được thiết kế riêng cho môi trường làm việc doanh nghiệp, tập trung vào việc tự động hóa xử lý luồng dữ liệu (Data Stream) quy mô lớn và lưu trữ log hệ thống bảo mật.

Cơ chế hoạt động & Điểm tối ưu:
Chế độ tự động hóa nâng cao (Auto-export mode): Tích hợp một Checkbox cho phép ẩn toàn bộ Khu vực hiển thị nội dung (Preview Panel). Khi kích hoạt, quy trình hoạt động sẽ là: Fetch Source ➔ Tự động dịch ngầm ➔ Tự động ghi Log ➔ Tự động chuyển chương tiếp theo mà không cần con người can thiệp click chuột.

Khắc phục lỗi tạo file khi đổi Mode: File lưu trữ log kết quả được phân tách nghiêm ngặt dựa theo mã ngôn ngữ đích (data_prod_VI.log || data_prod_EN.log). Logic tạo file được đặt ngay trong luồng thực thi dịch (_process_thread), đảm bảo khi người dùng thay đổi tham số cấu hình ngôn ngữ (Standard Mode (VI) / Extended Mode (EN)), dữ liệu dịch của chương kế tiếp sẽ lập tức chuyển hướng sang tệp log mới một cách chính xác.

Hệ thống phân quyền điều khiển: Tự động vô hiệu hóa (Disable) hoặc kích hoạt (Enable) các nút điều hướng (Previous Record, Next Record, Process & Analyze) theo trạng thái thực tế của kết nối mạng và tính hợp lệ của cấu trúc URL nguồn.

---

## 📊 5. KẾT LUẬN LUỒNG DỮ LIỆU ĐỒNG BỘ
Cả 3 môi trường thực thi (Terminal của core.py, GUI của local, GUI của company) đều đồng bộ việc ghi dữ liệu đầu ra vào tệp tin văn bản theo khuôn mẫu cấu trúc Block chuyên nghiệp, giúp người dùng dễ dàng quản lý nội dung:

Plaintext
██████████████████████████████████████████████████████████████████████
📑 CHƯƠNG 01: TIÊU ĐỀ CHƯƠNG TRUYỆN ĐÃ ĐƯỢC CHUYỂN IN HOA
██████████████████████████████████████████████████████████████████████
🔗 Đường dẫn gốc: [https://example.com/truyen/chuong-10.html]
⏱ Thời gian xử lý: YYYY-MM-DD HH:MM:SS
──────────────────────────────────────────────────────────────────────

[Nội dung văn bản đoạn 1 đã được dịch thuật dựa theo ngôn ngữ lựa chọn...]

[Nội dung văn bản đoạn 2 đã được dịch thuật dựa theo ngôn ngữ lựa chọn...]

──────────────────────────────────────────────────────────────────────
✅ Kết thúc chương 01