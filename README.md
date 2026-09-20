# EduRoom

> Hệ thống điều phối phòng học và quản lý lịch dạy thông minh dành cho trường học.

EduRoom là nền tảng quản lý phòng học và lịch đăng ký dạy học được xây dựng trên nền tảng Django, tối ưu cho quy trình vận hành thực tế tại các trường THPT tại Việt Nam: **lịch học từ Thứ Hai đến Thứ Bảy, 2 buổi Sáng/Chiều, 10 tiết/ngày, quản lý thiết bị, trạng thái bảo trì, phát hiện xung đột lịch đặt phòng, hủy phòng lưu vết, xuất báo cáo Excel/PDF và ghi nhật ký kiểm toán (Audit Logs)**.

---

## 🌟 Tính năng chính (Features)

- **Xác thực & Phân quyền (Authentication & Role-Based Access)**:
  - Phân quyền 3 vai trò: Giáo viên bộ môn (`teacher`), Ban Giáo vụ (`academic_office`), và Quản trị viên (`admin`).
  - Tự động điều hướng giao diện phù hợp với vai trò người dùng sau khi đăng nhập.
- **Quản lý danh mục phòng học (Room Management)**:
  - Danh mục chi tiết: Tên phòng, dãy nhà, tầng lầu, sức chứa, danh mục trang thiết bị, tình trạng phòng (`available`, `maintenance`, `disabled`).
  - Hỗ trợ bật/tắt chế độ bảo trì tức thời, ngăn chặn việc đăng ký vào các phòng đang bảo trì.
- **Ma trận đăng ký phòng (Room Booking)**:
  - Xem trực quan ma trận phòng học theo ngày, buổi sáng/chiều và các tiết học.
  - Lọc nhanh theo dãy nhà, tầng lầu, thiết bị và tiết còn trống.
- **Trợ lý đặt phòng nhanh (Quick Booking Assistant)**:
  - Tự động gợi ý danh sách phòng trống tối ưu dựa trên sĩ số học sinh, danh sách tiết dạy và yêu cầu trang thiết bị.
- **Phát hiện & Ngăn chặn xung đột lịch (Booking Conflict Detection)**:
  - Tự động kiểm tra và khóa trùng lịch ở cấp ứng dụng và ràng buộc chỉ mục cơ sở dữ liệu (`UniqueConstraint`).
  - Xử lý xung đột giữa các trạng thái `confirmed`, `pending`, `reserved`.
  - Gợi ý phòng học thay thế có sức chứa tương đương khi xảy ra xung đột.
- **Hủy lịch thông minh (Soft Cancellation)**:
  - Hủy phòng cập nhật trạng thái `cancelled`, giải phóng vị trí tiết học để người khác có thể đăng ký lại mà không làm mất lịch sử phục vụ kiểm toán, báo cáo và thống kê.
- **Thời khóa biểu tuần (Weekly Calendar)**:
  - Xem lịch tổng quan cả tuần theo từng phòng học hoặc từng giáo viên.
  - Tự động tính số tuần học kỳ dựa trên cấu hình ngày bắt đầu học kỳ (`SEMESTER_START_DATE`).
- **Trung tâm thông báo (Notification Center)**:
  - Gửi thông báo trong hệ thống cho các sự kiện: đăng ký thành công, duyệt lịch, hủy lịch, bảo trì phòng đột xuất.
- **Xuất báo cáo (Excel & PDF Reports)**:
  - **Xuất file Excel (`.xlsx`)**: Thống kê lịch dạy trong tuần với định dạng bảng biểu chuyên nghiệp (`openpyxl`).
  - **Xuất file PDF (`.pdf`)**: Tạo trực tiếp tài liệu PDF chuẩn bằng `ReportLab` có hỗ trợ font tiếng Việt Unicode và khối chữ ký ban giám hiệu/giáo vụ.
  - **Bản in HTML**: Giao diện tối ưu sẵn chế độ in (`window.print()`).
- **Nhật ký kiểm toán (Audit Logs)**:
  - Ghi nhận đầy đủ hành động, người thực hiện, thời gian và địa chỉ IP cho mọi thay đổi quan trọng trong hệ thống.

---

## 🛠 Công nghệ sử dụng (Tech Stack)

- **Backend**: Python 3.10+, Django 6.x (hỗ trợ Django 4.2+ LTS & 5.x/6.x)
- **Database**: SQLite (phát triển) / PostgreSQL, MySQL (triển khai production)
- **Static Assets Serving**: WhiteNoise
- **Xuất tài liệu**: OpenPyXL (Excel), ReportLab (PDF)
- **Frontend**: HTML5, Vanilla CSS, Tailwind CSS (CDN), Alpine.js, Google Fonts (Inter)

---

## 🚀 Hướng dẫn cài đặt (Installation)

### 1. Sao chép kho mã nguồn
```bash
git clone https://github.com/your-username/EduRoom.git
cd EduRoom
```

### 2. Tạo môi trường ảo & Kích hoạt
- **Trên Windows (PowerShell)**:
  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```
- **Trên macOS / Linux**:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### 3. Cài đặt các gói phụ thuộc
```bash
pip install -r requirements.txt
```

### 4. Thiết lập biến môi trường
Tạo file `.env` từ mẫu `.env.example`:
```bash
# Trên Windows PowerShell
Copy-Item .env.example .env

# Trên macOS/Linux
cp .env.example .env
```
Chỉnh sửa `.env` theo nhu cầu (xem bảng bên dưới).

### 5. Khởi tạo Cơ sở dữ liệu
```bash
python manage.py migrate
```

### 6. Nạp dữ liệu mẫu thử nghiệm (Tùy chọn)
EduRoom đi kèm tập dữ liệu trường THPT mẫu sẵn sàng để kiểm thử:
```bash
python manage.py seed_data
```
> **Tài khoản mẫu được tạo**:
> - Quản trị viên: `admin` / `admin123`
> - Ban giáo vụ: `giaovu` / `giaovu123`
> - Giáo viên mẫu: `nguyenvanhoang`, `lethitrang`, `tranthimai` / `gv123456`

### 7. Khởi chạy máy chủ phát triển
```bash
python manage.py runserver
```
Truy cập hệ thống tại: [http://127.0.0.1:8000](http://127.0.0.1:8000).

---

## ⚙️ Biến môi trường (Environment Variables)

Các biến môi trường được hỗ trợ và có thể khai báo trong `.env` hoặc trên dịch vụ hosting (Render, Railway, Heroku, VPS):

| Biến môi trường | Bắt buộc (Prod) | Mặc định (Dev) | Ý nghĩa |
| :--- | :---: | :--- | :--- |
| `DJANGO_SECRET_KEY` | Có | Chuỗi bảo mật mặc định dev | Khóa bảo mật của ứng dụng Django |
| `DJANGO_DEBUG` | Không | `True` | Bật/tắt chế độ debug (`True`/`False`) |
| `DJANGO_ALLOWED_HOSTS` | Có (khi Prod) | `localhost,127.0.0.1,[::1]` | Danh sách host cho phép, phân tách bằng dấu phẩy |
| `CSRF_TRUSTED_ORIGINS` | Tùy domain | Tự động hỗ trợ các domain dev/test | Danh sách URL tin cậy gửi CSRF (dùng khi chạy HTTPS) |
| `SEMESTER_START_DATE` | Không | `2025-09-08` | Ngày bắt đầu học kỳ (định dạng `YYYY-MM-DD`) để tính số tuần |
| `PERIODS_PER_DAY` | Không | `10` | Tổng số tiết học tối đa trong 1 ngày |
| `PERIODS_PER_SESSION` | Không | `5` | Số tiết học trong một buổi (Sáng: 1-5, Chiều: 6-10) |
| `SEED_ADMIN_PASSWORD` | Không | `admin123` | Mật khẩu mẫu cho tài khoản admin khi chạy `seed_data` |
| `SEED_GIAOVU_PASSWORD` | Không | `giaovu123` | Mật khẩu mẫu cho giáo vụ khi chạy `seed_data` |
| `SEED_TEACHER_PASSWORD`| Không | `gv123456` | Mật khẩu mẫu cho giáo viên khi chạy `seed_data` |

> [!WARNING]
> Không lưu trữ file `.env` chứa mật khẩu thực tế hoặc `DJANGO_SECRET_KEY` thực tế lên kho chứa GitHub công khai.

---

## 👥 Vai trò & Quy trình hoạt động (User Roles & Workflows)

### 1. Giáo viên (`teacher`)
1. Đăng nhập hệ thống bằng tài khoản giáo viên.
2. Kiểm tra phòng trống tại trang **Tổng quan** hoặc trang **Lịch phòng học**.
3. Chọn ngày, buổi học (Sáng/Chiều), chọn phòng và tích chọn các tiết học cần đăng ký.
4. Nhập tên môn, lớp dạy, sĩ số học sinh và ghi chú thiết bị rồi nhấn **Xác nhận đặt phòng**.
5. Quản lý lịch dạy của bản thân tại mục **Lịch của tôi** (lọc theo Sắp tới, Hôm nay, Tuần này, Đã qua) và thực hiện **Hủy lịch** khi cần thay đổi.

### 2. Ban Giáo vụ (`academic_office`) & Quản trị viên (`admin`)
1. Truy cập **Bảng điều khiển quản trị (Admin Dashboard)**: Theo dõi tỷ lệ lấp đầy phòng học theo thời gian thực, danh sách phòng có tần suất sử dụng cao nhất.
2. Xem và điều chỉnh trạng thái phê duyệt các yêu cầu đăng ký phòng.
3. Quản lý danh mục phòng học tại **Danh mục phòng**: Thêm phòng mới, chuyển trạng thái bảo trì/ngưng sử dụng.
4. **Xuất báo cáo tuần**:
   - Nhấn **Xuất Excel** để tải bảng tính `.xlsx`.
   - Nhấn **Xuất PDF** để xuất tài liệu PDF chính thức với font Unicode và tiêu đề, bảng ký duyệt.
   - Nhấn **Bản in HTML** để mở chế độ in nhanh trên trình duyệt.
5. Kiểm tra toàn bộ lịch sử hoạt động thông qua trang **Nhật ký kiểm toán (Audit Logs)**.

---

## 🧪 Kiểm thử tự động (Testing)

Chạy bộ kiểm thử tự động của hệ thống:
```bash
python manage.py test
```

Bộ test bao gồm các kịch bản:
- Xác thực & Phân quyền truy cập theo vai trò.
- Kiểm tra hợp lệ dữ liệu đăng ký phòng (tiết học từ 1-10, sĩ số dương, không vượt quá sức chứa, từ chối phòng bảo trì).
- Kiểm tra phát hiện xung đột lịch (bao gồm cả lịch đang chờ duyệt `pending`).
- Kiểm tra tính năng hủy phòng lưu vết (Soft cancel) và đăng ký lại vào slot vừa hủy mà không bị lỗi ràng buộc cơ sở dữ liệu.
- Kiểm tra xuất báo cáo Excel và PDF (ReportLab).
- Kiểm tra cấu hình học kỳ động.
