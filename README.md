<p align="center">
  <img src="docs/eduroom.svg" width="100%" alt="EduRoom — Quản lý phòng học cho trường THPT" />
</p>

<p align="center">
  <img src="docs/badges/next.svg" alt="Next.js 16" />
  <img src="docs/badges/react.svg" alt="React 19" />
  <img src="docs/badges/coreui.svg" alt="CoreUI 5" />
  <img src="docs/badges/fastapi.svg" alt="FastAPI" />
  <img src="docs/badges/postgres.svg" alt="PostgreSQL 17" />
  <img src="docs/badges/docker.svg" alt="Docker Compose" />
</p>

**EduRoom là dự án mã nguồn mở dành cho các trường THPT tự triển khai và sử dụng trong mạng nội bộ.** Giáo viên xem phòng trống và đăng ký theo tiết. Ban giáo vụ duyệt lịch, quản lý phòng bộ môn và xuất báo cáo. Nhà trường quản lý tài khoản, cơ sở dữ liệu và bản sao lưu trên máy chủ của mình.

<p align="center">
  <a href="#cai-dat" style="display:inline-block" aria-label="Cài đặt"><img src="docs/nav/cai-dat.svg" alt="Cài đặt" style="pointer-events:none" /></a>
  <a href="#mang-truong" style="display:inline-block" aria-label="Kết nối mạng trường"><img src="docs/nav/mang-truong.svg" alt="Kết nối mạng trường" style="pointer-events:none" /></a>
  <a href="docs/van-hanh.md" style="display:inline-block" aria-label="Vận hành và sao lưu"><img src="docs/nav/van-hanh.svg" alt="Vận hành và sao lưu" style="pointer-events:none" /></a>
  <a href="docs/van-hanh.md#su-co" style="display:inline-block" aria-label="Xử lý sự cố"><img src="docs/nav/su-co.svg" alt="Xử lý sự cố" style="pointer-events:none" /></a>
</p>

## Giao diện EduRoom

Trang **Tổng quan** hiển thị số tiết đã đăng ký, số tiết chờ duyệt và tình trạng phòng. Chọn **Theo ngày** hoặc **Theo tuần** để so sánh với tuần trước. Ngay bên dưới, giáo viên có thể chuyển giữa buổi sáng và buổi chiều để tìm tiết trống.

[![Trang Tổng quan với biểu đồ đăng ký, tình trạng phòng và lịch buổi sáng](docs/overview-macos-04fd2634.svg)](docs/overview-04fd2634.png)

### Đăng nhập và sử dụng trên điện thoại

Giáo viên mở địa chỉ nội bộ của trường trong trình duyệt và đăng nhập bằng tài khoản được cấp. Trên điện thoại, nhấn **Đặt phòng** để đăng ký hoặc vuốt ngang bảng lịch để xem các tiết tiếp theo.

![Trang đăng nhập hai cột trên máy tính và trang Tổng quan trên điện thoại](docs/login-mobile.svg)

<p align="center">
  <em>Ảnh minh họa sử dụng dữ liệu mẫu.</em>
</p>

<p align="center">
  <a href="docs/login.png" style="display:inline-block" aria-label="Trang đăng nhập"><img src="docs/nav/view-login.svg" alt="Trang đăng nhập" style="pointer-events:none" /></a>
  <a href="docs/overview-04fd2634.png" style="display:inline-block" aria-label="Tổng quan trên máy tính"><img src="docs/nav/view-desktop.svg" alt="Tổng quan trên máy tính" style="pointer-events:none" /></a>
  <a href="docs/mobile.png" style="display:inline-block" aria-label="Toàn bộ màn hình điện thoại"><img src="docs/nav/view-mobile.svg" alt="Toàn bộ màn hình điện thoại" style="pointer-events:none" /></a>
</p>

## Đặt phòng theo thời khóa biểu

Ví dụ, giáo viên Tin học cần phòng máy cho lớp 10A1 vào tiết 2 và 3. Thầy cô chọn ngày, bấm dấu **+** ở một ô trống, chọn cả hai tiết rồi nhập lớp, sĩ số và môn học. Nếu một tiết vừa được người khác đặt, hệ thống từ chối cả lượt để tránh tình trạng lớp chỉ có phòng trong một tiết.

| Vai trò | Công việc |
| --- | --- |
| Giáo viên | Tra cứu phòng theo thiết bị, đăng ký nhiều tiết, theo dõi thông báo và hủy lịch cá nhân. |
| Ban giáo vụ | Thêm phòng, cập nhật bảo trì, duyệt hoặc giữ chỗ, xem nhật ký và xuất Excel theo tuần. |
| Quản trị viên | Thực hiện các tác vụ của giáo vụ và cấp tài khoản cho từng người dùng. |

Lịch áp dụng từ thứ Hai đến thứ Bảy theo giờ Việt Nam. Buổi sáng gồm tiết 1–5, buổi chiều gồm tiết 6–10. Lịch chờ duyệt, giữ chỗ và đã duyệt đều chiếm phòng. Có thể in lịch đang lọc hoặc lưu PDF từ trình duyệt.

<a id="cai-dat"></a>
## Cài đặt trên máy chủ của trường

Các lệnh dưới đây dùng Bash trên Linux. Chỉ máy chủ cần cài Git, Docker Engine và Docker Compose v2. Máy giáo viên và điện thoại chỉ cần trình duyệt. Lần dựng đầu cần Internet để tải mã nguồn, image và thư viện. Sau đó EduRoom có thể chạy trong mạng LAN khi mất Internet.

### 1. Lấy mã nguồn

Chọn máy chủ có địa chỉ IP nội bộ ổn định và luôn bật trong giờ học. Nếu đã có mã nguồn, mở Terminal ở thư mục chứa `compose.yaml` và chuyển sang bước 2.

```bash
git clone https://github.com/februus268/EduRoom.git
cd EduRoom
docker version
docker compose version
```

### 2. Cấu hình trường và mật khẩu

Chỉ tạo `.env` trong lần cài đầu. Lệnh dưới đây giữ nguyên tệp nếu đã có.

```bash
test -f .env || cp .env.example .env
chmod 600 .env
nano .env
```

Điền các giá trị trong **`.env`**. Có thể chạy `openssl rand -hex 24` hai lần để tạo hai mật khẩu khác nhau. Lưu chúng trong trình quản lý mật khẩu của trường. Không đưa `.env` vào Git hoặc gửi kèm báo lỗi.

| Biến | Cách đặt |
| --- | --- |
| `SCHOOL_NAME` | Tên trường hiển thị trên giao diện, ví dụ `"Trường THPT Nguyễn Du"`. |
| `POSTGRES_PASSWORD` | Mật khẩu riêng của PostgreSQL. Bắt buộc điền trước khi chạy. |
| `ADMIN_PASSWORD` | Mật khẩu ban đầu của tài khoản `admin`, **12–128 ký tự**. Mật khẩu quá ngắn khiến ứng dụng không khởi động được. |
| `REQUIRE_APPROVAL` | `true` để giáo vụ duyệt từng tiết giáo viên đặt. `false` để duyệt ngay. |
| `DEMO` | Dùng `false` cho trường. Chỉ bật `true` trên cơ sở dữ liệu trống dành riêng cho việc dùng thử. |
| `COOKIE_SECURE` | Giữ `false` khi kiểm tra qua HTTP trên máy chủ. Đặt `true` sau khi cấu hình HTTPS. |

> Dữ liệu mẫu chỉ được tạo khi khởi tạo. Chuyển `DEMO` về `false` không xóa lịch mẫu. Nên dùng một bản cài riêng để tập huấn.

### 3. Khởi động và kiểm tra

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose logs --tail 30 app
```

Chờ đến khi `db` ở trạng thái `healthy`, `app` chạy ổn định và log có dòng `Application startup complete`. Mở [http://localhost:8000](http://localhost:8000) trên chính máy chủ. Đăng nhập bằng `admin` và mật khẩu đã đặt ở bước 2.

Nếu trình duyệt báo `ERR_CONNECTION_REFUSED`, xem [bảng xử lý sự cố](docs/van-hanh.md#su-co) trước khi thay đổi cơ sở dữ liệu.

<a id="mang-truong"></a>
### 4. Kết nối máy giáo viên

1. Xác định IP LAN của máy chủ, ví dụ `192.168.1.20`. Trên Linux dùng `ip -br addr` và chọn địa chỉ của card mạng nối với mạng trường.
2. Compose mặc định mở cổng TCP 8000 trên mọi giao diện. Giới hạn truy cập ở mạng nội bộ được phép và kiểm tra từ một mạng ngoài phạm vi đó. Không chuyển tiếp cổng này ra Internet. PostgreSQL chỉ dùng mạng riêng của Docker.
3. Từ máy giáo viên cùng mạng, kiểm tra trang đăng nhập tại `http://192.168.1.20:8000`, thay IP bằng địa chỉ thật. Trên máy giáo viên, `localhost` trỏ về chính máy giáo viên.
4. Trước khi cấp tài khoản thật, cấu hình [HTTPS qua máy chủ proxy](docs/van-hanh.md#https) và gửi địa chỉ HTTPS nội bộ cho giáo viên. HTTP truyền thông tin đăng nhập dưới dạng không mã hóa.

### 5. Bàn giao cho ban giáo vụ

- [ ] Vào **Phòng học → Thêm phòng** để khai báo dãy nhà, tầng, sức chứa và thiết bị.
- [ ] Vào **Tạo tài khoản** để cấp tài khoản riêng cho giáo vụ và giáo viên.
- [ ] Dùng tài khoản giáo viên đặt thử hai tiết. Kiểm tra duyệt lịch nếu đã bật, thử đặt trùng rồi hủy lịch thử.
- [ ] Kiểm tra lịch tuần và xuất Excel bằng tài khoản giáo vụ.
- [ ] Phân công người [sao lưu và thử phục hồi](docs/van-hanh.md#sao-luu) trước khi sử dụng chính thức.

## Dành cho người phát triển

EduRoom là ứng dụng monolith. [Dockerfile](Dockerfile) dựng giao diện Next.js và CoreUI thành tệp tĩnh. FastAPI phục vụ giao diện và API trên cùng cổng 8000. [Docker Compose](compose.yaml) chạy hai dịch vụ, gồm ứng dụng `app` và PostgreSQL 17 `db`. Dữ liệu được lưu trong volume `pgdata`.

- [Giao diện](frontend/app/) gồm lịch, biểu mẫu và kiểu hiển thị. Giờ bắt đầu từng tiết nằm trong `times` ở [page.jsx](frontend/app/page.jsx).
- [API và phân quyền](backend/main.py) sử dụng [lược đồ PostgreSQL](backend/schema.sql) để ngăn đặt trùng phòng trong cùng ngày và tiết.
- [Hướng dẫn chạy và kiểm thử ngoài Docker](docs/van-hanh.md#kiem-thu) dành cho người phát triển.

Để báo lỗi, mô tả vai trò người dùng, các bước tái hiện, kết quả mong đợi và phiên bản Docker. Hãy ẩn mật khẩu, cookie, tên giáo viên và dữ liệu lớp học trong ảnh hoặc log đính kèm.

**Giấy phép** — Kho mã hiện chưa có tệp `LICENSE`. Tác giả cần công bố giấy phép để các trường có thể xác định quyền sử dụng, sửa đổi và phân phối lại mã nguồn.
