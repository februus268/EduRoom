# Vận hành EduRoom trong mạng trường

[← Hướng dẫn cài đặt](../README.md#cai-dat) · [HTTPS](#https) · [Sao lưu](#sao-luu) · [Sự cố](#su-co) · [Kiểm thử](#kiem-thu)

Chạy các lệnh trong thư mục chứa `compose.yaml` trên máy chủ. Các ví dụ dùng Bash trên Linux.

<a id="https"></a>
## Bật HTTPS nội bộ

Ví dụ này dành cho trường đã có Nginx trên cùng máy chủ với Docker, DNS nội bộ và chứng chỉ được máy giáo viên tin cậy. Thay `phonghoc.truong.example` bằng tên miền nội bộ của trường, trỏ tên này về IP máy chủ và dùng chứng chỉ khớp với tên miền.

1. Trong [compose.yaml](../compose.yaml), thay dòng `- "8000:8000"` bằng `- "127.0.0.1:8000:8000"` để chỉ máy chủ có thể kết nối trực tiếp đến ứng dụng.
2. Thêm khối sau vào cấu hình Nginx đang được nạp. Thay tên miền và đường dẫn chứng chỉ bằng giá trị thật.

```nginx
server {
    listen 443 ssl;
    server_name phonghoc.truong.example;

    ssl_certificate     /etc/nginx/tls/phonghoc.crt;
    ssl_certificate_key /etc/nginx/tls/phonghoc.key;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

3. Đặt `COOKIE_SECURE=true` trong `.env`. Trên Linux dùng systemd, chạy các lệnh dưới đây.

```bash
sudo nginx -t && sudo systemctl reload nginx
docker compose up -d app
docker compose ps
```

4. Giới hạn cổng 443 cho các mạng được phép. Từ máy giáo viên, kiểm tra đăng nhập HTTPS, tải lại lịch và đăng xuất. Xác nhận trình duyệt tin cậy chứng chỉ và không truy cập được trực tiếp cổng 8000 của máy chủ.

## Quản trị thường ngày

| Việc cần làm | Lệnh |
| --- | --- |
| Xem trạng thái | `docker compose ps -a` |
| Xem log ứng dụng | `docker compose logs --tail 80 app` |
| Áp dụng thay đổi tên trường hoặc quy trình duyệt trong `.env` | `docker compose up -d app` |
| Dừng tạm thời | `docker compose stop` |
| Chạy lại | `docker compose start` |
| Đặt lại mật khẩu quản trị | `docker compose exec app python -m backend.password admin` |

Thay `admin` ở lệnh cuối bằng tên đăng nhập cần hỗ trợ. Lệnh yêu cầu nhập mật khẩu hai lần và thu hồi phiên đăng nhập của tài khoản đó. Sau lần khởi tạo, sửa riêng `ADMIN_PASSWORD` trong `.env` không đổi mật khẩu tài khoản. Tương tự, thay `POSTGRES_PASSWORD` trong `.env` không tự cập nhật mật khẩu trong volume đã tạo.

Khi phòng được đánh dấu bảo trì, EduRoom chặn đăng ký mới. Giáo vụ cần rà soát các tiết đã đặt, thông báo cho giáo viên và sắp xếp phòng khác.

<a id="sao-luu"></a>
## Sao lưu và phục hồi

**Tránh dùng `docker compose down -v` trên máy chủ trường.** Tùy chọn `-v` xóa volume chứa cơ sở dữ liệu. Lệnh `docker compose down` thông thường giữ volume.

### Tạo bản sao

Sao lưu hằng ngày và trước mỗi lần cập nhật. Đoạn lệnh dưới đây chỉ đổi tên tệp tạm khi xuất thành công và đọc được danh mục bản sao.

```bash
umask 077
mkdir -p "$HOME/eduroom-backups"
backup="$HOME/eduroom-backups/eduroom-$(date +%F-%H%M%S).dump"
docker compose exec -T db pg_dump -U eduroom -d eduroom -Fc > "$backup.tmp" &&
  docker compose exec -T db pg_restore --list < "$backup.tmp" > /dev/null &&
  mv "$backup.tmp" "$backup" &&
  echo "Đã lưu $backup"
```

Sao chép bản sao sang nơi lưu trữ khác có giới hạn truy cập. Lưu cấu hình `.env` và chứng chỉ riêng bằng công cụ bảo mật của trường. Ghi lại phiên bản mã nguồn tương ứng. Bản sao PostgreSQL chứa thông tin tài khoản và phiên đăng nhập.

### Thử phục hồi trên máy riêng

Dùng máy thử cách ly, mã nguồn cùng phiên bản và `.env` riêng. Bắt đầu với volume mới, chưa khởi động `app`. Thay đường dẫn bên dưới bằng tệp đã sao lưu.

```bash
backup="$HOME/eduroom-backups/ten-ban-sao.dump"
docker compose up -d --wait db
docker compose exec -T db pg_restore -U eduroom -d eduroom --no-owner \
  --single-transaction --exit-on-error < "$backup"
```

Chỉ tiếp tục khi phục hồi thành công. Thu hồi các phiên đã sao chép trong **cơ sở dữ liệu thử** trước khi mở ứng dụng.

```bash
docker compose exec -T db psql -U eduroom -d eduroom -c 'DELETE FROM sessions'
docker compose up -d --build app
```

Đăng nhập bằng tài khoản trong bản sao. Đối chiếu số phòng, lịch tuần và một số tài khoản với dữ liệu gốc. Ghi lại ngày kiểm tra và người thực hiện.

### Cập nhật phiên bản

Chọn thời điểm ít người dùng, sao lưu và đọc hướng dẫn chuyển đổi dữ liệu của phiên bản mới. Giữ nguyên thư mục triển khai và tên dự án Compose để dùng đúng volume. Sau khi cập nhật mã nguồn, chạy `docker compose up -d --build`, kiểm tra log và thử đăng nhập. Bản FastAPI hiện không tự nhập dữ liệu Django/SQLite.

<a id="su-co"></a>
## Xử lý sự cố

```bash
docker compose config --quiet
docker compose ps -a
docker compose logs --tail 60 app db
```

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| `ERR_CONNECTION_REFUSED` trên máy chủ | Kiểm tra `app` có đang `Restarting` hay không. Đọc dòng lỗi cuối trong log. Nếu báo mật khẩu ngắn khi khởi tạo, đặt `ADMIN_PASSWORD` dài 12–128 ký tự trong `.env`, rồi chạy `docker compose up -d app`. |
| Máy chủ vào được, máy giáo viên không vào được | Dùng tên miền hoặc IP của máy chủ thay cho `localhost`. Kiểm tra DNS, mạng Wi-Fi, phân vùng mạng và quy tắc truy cập cổng 443 hoặc 8000 theo cấu hình. |
| `port is already allocated` | Kiểm tra tiến trình đang dùng cổng 8000. Nếu đổi cổng máy chủ thành 8080, sửa ánh xạ thành `8080:8000` và cập nhật URL hoặc proxy tương ứng. |
| Đăng nhập xong lại về màn hình đăng nhập | Kiểm tra đang dùng HTTPS khi bật `COOKIE_SECURE=true`. |
| PostgreSQL báo sai mật khẩu | Đối chiếu `POSTGRES_PASSWORD` với mật khẩu đã dùng khi tạo volume. Khôi phục cấu hình đúng rồi chạy `docker compose up -d`. Giữ nguyên volume. |
| Đăng nhập được nhưng lịch trống | Kiểm tra ngày đang xem và danh sách phòng. Khi `DEMO=false`, quản trị viên cần tạo phòng và tài khoản đầu tiên. |

<a id="kiem-thu"></a>
## Chạy và kiểm thử ngoài Docker

Dùng Node.js 22, Python 3.14 và PostgreSQL. Tạo database thử nghiệm riêng. Đặt `PGHOST`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` và `ADMIN_PASSWORD` trong môi trường shell. Tài khoản PostgreSQL cần quyền tạo schema. Chạy từ thư mục gốc của dự án.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt pytest httpx
(cd frontend && npm ci && npm run build)
python -m pytest -q backend
python -m uvicorn backend.main:app --port 8000
```

Kiểm thử sử dụng schema tạm. FastAPI phục vụ nội dung tĩnh trong `frontend/out` sau khi Next.js dựng xong. Nếu Docker đang dùng cổng 8000, chọn cổng thử nghiệm khác.
