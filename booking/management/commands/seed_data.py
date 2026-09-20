import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from booking.models import Room, Booking, Notification, AuditLog, UserProfile
from datetime import date, timedelta

class Command(BaseCommand):
    help = 'Seed realistic Vietnamese high school sample data'

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding data...")
        self.stdout.write(self.style.WARNING(
            "[DEMO ONLY] Generating local development sample accounts. Do NOT run with demo credentials in production."
        ))

        # 1. Users (credentials can be customized via environment variables for testing)
        admin_password = os.environ.get('SEED_ADMIN_PASSWORD', 'admin123')
        giaovu_password = os.environ.get('SEED_GIAOVU_PASSWORD', 'giaovu123')
        teacher_password = os.environ.get('SEED_TEACHER_PASSWORD', 'gv123456')

        users_data = [
            ('admin', admin_password, 'Phạm', 'Minh', 'admin@thpt-tuyphong.edu.vn', 'Ban Giám Hiệu', 'admin', True),
            ('giaovu', giaovu_password, 'Đỗ Văn', 'Nam', 'giaovu@thpt-tuyphong.edu.vn', 'Ban Giáo Vụ', 'academic_office', False),
            ('nguyenvanhoang', teacher_password, 'Nguyễn Văn', 'Hoàng', 'hoang.nv@thpt-tuyphong.edu.vn', 'Tổ Toán - Tin', 'teacher', False),
            ('lethitrang', teacher_password, 'Lê Thị', 'Trang', 'trang.lt@thpt-tuyphong.edu.vn', 'Tổ Hóa - Sinh', 'teacher', False),
            ('tranthimai', teacher_password, 'Trần Thị', 'Mai', 'mai.tt@thpt-tuyphong.edu.vn', 'Tổ Ngữ Văn', 'teacher', False),
        ]

        users = {}
        for username, password, first_name, last_name, email, dept, role, is_super in users_data:
            user, created = User.objects.get_or_create(username=username)
            user.set_password(password)
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.is_superuser = is_super
            user.is_staff = is_super or (role == 'academic_office')
            user.save()

            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.department = dept
            profile.role = role
            profile.save()
            users[username] = user

        # 2. Rooms
        rooms_data = [
            ('A101', 40, 'Dãy A', 1, 'Máy chiếu, Bảng từ', 'available', 'Phòng học lý thuyết chuẩn'),
            ('A102', 45, 'Dãy A', 1, 'Máy chiếu, Điều hòa, Bảng từ', 'maintenance', 'Đang sửa chữa hệ thống điều hòa'),
            ('A203', 45, 'Dãy A', 2, 'Máy chiếu, Điều hòa, Bảng tương tác', 'available', 'Phòng học chất lượng cao'),
            ('B105', 35, 'Dãy B', 1, 'Tivi, Bảng từ', 'available', 'Phòng học tiêu chuẩn'),
            ('B201', 30, 'Dãy B', 2, '30 PC, Máy chiếu, Bàn thực hành', 'available', 'Phòng thực hành Tin học B2'),
            ('C305 (Hội trường)', 200, 'Dãy C', 3, 'Âm thanh, Ánh sáng, Máy chiếu lớn', 'available', 'Hội trường lớn tổ chức sinh hoạt chung'),
            ('Phòng Máy 1', 45, 'Dãy B', 2, '45 PC, Điều hòa, Máy chiếu', 'available', 'Phòng máy tính trung tâm'),
            ('Phòng TN Sinh', 40, 'Dãy B', 1, 'Kính hiển vi, Dụng cụ thực hành', 'available', 'Phòng thí nghiệm bộ môn Sinh học'),
            ('Phòng Hóa 2', 40, 'Dãy B', 2, 'Tủ hút khí độc, Dụng cụ hóa chất', 'available', 'Phòng thí nghiệm Hóa học chuyên sâu'),
            ('Phòng Ngoại ngữ', 35, 'Dãy A', 2, 'Tai nghe chuyên dụng, Tivi tương tác', 'available', 'Phòng lab học tiếng Anh'),
        ]

        rooms = {}
        for name, cap, bld, flr, eq, st, desc in rooms_data:
            room, created = Room.objects.get_or_create(name=name)
            room.capacity = cap
            room.building = bld
            room.floor = flr
            room.equipment = eq
            room.status = st
            room.description = desc
            room.save()
            rooms[name] = room

        # 3. Bookings
        today = date.today()
        # Clean previous sample bookings
        Booking.objects.all().delete()

        sample_bookings = [
            # Today
            (users['nguyenvanhoang'], rooms['Phòng Máy 1'], today, 3, 'Thực hành Tin học 11', '11A1', 42, 'Cần kết nối mạng Internet', 'confirmed'),
            (users['nguyenvanhoang'], rooms['Phòng Máy 1'], today, 4, 'Thực hành Tin học 11', '11A1', 42, 'Cần kết nối mạng Internet', 'confirmed'),
            (users['lethitrang'], rooms['Phòng TN Sinh'], today, 1, 'Thực hành Sinh học tế bào', '10A2', 38, '', 'confirmed'),
            (users['lethitrang'], rooms['Phòng TN Sinh'], today, 2, 'Thực hành Sinh học tế bào', '10A2', 38, '', 'confirmed'),
            (users['admin'], rooms['C305 (Hội trường)'], today, 7, 'Họp hội đồng sư phạm', 'Toàn trường', 120, 'Chuẩn bị micro và máy chiếu', 'confirmed'),
            (users['admin'], rooms['C305 (Hội trường)'], today, 8, 'Họp hội đồng sư phạm', 'Toàn trường', 120, 'Chuẩn bị micro và máy chiếu', 'confirmed'),
            
            # Tomorrow
            (users['lethitrang'], rooms['Phòng Hóa 2'], today + timedelta(days=1), 1, 'Thực hành chuẩn độ', '11B3', 39, '', 'pending'),
            (users['lethitrang'], rooms['Phòng Hóa 2'], today + timedelta(days=1), 2, 'Thực hành chuẩn độ', '11B3', 39, '', 'pending'),
            (users['nguyenvanhoang'], rooms['A203'], today + timedelta(days=1), 3, 'Hình học không gian', '12A4', 45, 'Cần máy chiếu chất lượng cao', 'confirmed'),
            (users['nguyenvanhoang'], rooms['A203'], today + timedelta(days=1), 4, 'Hình học không gian', '12A4', 45, 'Cần máy chiếu chất lượng cao', 'confirmed'),

            # Future
            (users['tranthimai'], rooms['B105'], today + timedelta(days=2), 1, 'Văn học hiện đại', '10A5', 35, '', 'confirmed'),
            (users['tranthimai'], rooms['B105'], today + timedelta(days=2), 2, 'Văn học hiện đại', '10A5', 35, '', 'confirmed'),
        ]

        for u, r, d, p, subj, cls, count, note, st in sample_bookings:
            Booking.objects.create(
                teacher=u,
                room=r,
                date=d,
                period=p,
                subject=subj,
                class_name=cls,
                student_count=count,
                note=note,
                status=st
            )

        # 4. Notifications
        Notification.objects.all().delete()
        sample_notifications = [
            (users['nguyenvanhoang'], 'Đăng ký phòng A203 thành công', 'Yêu cầu đăng ký phòng A203 cho Tiết 3-4 ngày mai đã được phê duyệt.', 'booking', False),
            (users['nguyenvanhoang'], 'Phòng A102 bảo trì đột xuất', 'Phòng A102 đang được kỹ thuật bảo trì điều hòa từ hôm nay.', 'maintenance', False),
            (users['nguyenvanhoang'], 'Nhắc nhở: Lịch dạy sắp tới', 'Bạn có lịch dạy Thực hành Tin học 11 tại Phòng Máy 1 hôm nay vào Tiết 3-4.', 'reminder', True),
            (users['lethitrang'], 'Yêu cầu đặt phòng đang chờ duyệt', 'Lịch đặt Phòng Hóa 2 ngày mai đang chờ giáo vụ phê duyệt.', 'booking', False),
        ]

        for u, title, msg, ntype, is_r in sample_notifications:
            Notification.objects.create(
                user=u,
                title=title,
                message=msg,
                type=ntype,
                is_read=is_r
            )

        # 5. Audit Log
        AuditLog.objects.all().delete()
        AuditLog.objects.create(
            user=users['nguyenvanhoang'],
            action="Đăng ký phòng",
            details="Đăng ký thành công phòng A203 (Tiết 3, 4) ngày " + (today + timedelta(days=1)).strftime('%d/%m/%Y'),
            ip_address="192.168.1.45"
        )
        AuditLog.objects.create(
            user=users['admin'],
            action="Chuyển trạng thái phòng",
            details="Chuyển phòng A102 sang trạng thái 'Đang bảo trì'",
            ip_address="192.168.1.10"
        )

        self.stdout.write(self.style.SUCCESS("Sample data seeded successfully!"))
