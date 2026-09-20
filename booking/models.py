from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from datetime import date

PERIODS_PER_DAY = getattr(settings, 'PERIODS_PER_DAY', 10)
PERIODS_PER_SESSION = getattr(settings, 'PERIODS_PER_SESSION', 5)

# Định nghĩa model cho Phòng học
class Room(models.Model):
    STATUS_CHOICES = [
        ('available', 'Sẵn sàng'),
        ('maintenance', 'Đang bảo trì'),
        ('disabled', 'Ngưng sử dụng'),
    ]

    name = models.CharField(max_length=100, unique=True, verbose_name="Tên phòng")
    capacity = models.PositiveIntegerField(verbose_name="Sức chứa", default=40, blank=True, null=True)
    building = models.CharField(max_length=50, default='Dãy A', verbose_name="Dãy nhà")
    floor = models.PositiveIntegerField(default=1, verbose_name="Tầng")
    equipment = models.CharField(
        max_length=255, 
        default='Máy chiếu, Điều hòa, Bảng từ', 
        verbose_name="Trang thiết bị"
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='available', 
        verbose_name="Trạng thái"
    )
    description = models.TextField(blank=True, default='', verbose_name="Mô tả / Ghi chú phòng")

    def __str__(self):
        return f"{self.name} ({self.building} - Tầng {self.floor})"

    @property
    def equipment_list(self):
        if not self.equipment:
            return []
        return [item.strip() for item in self.equipment.split(',') if item.strip()]

    def today_utilization_rate(self, target_date=None):
        if target_date is None:
            target_date = date.today()
        if self.status != 'available':
            return 0
        booked_count = Booking.objects.filter(
            room=self, 
            date=target_date, 
            status__in=Booking.ACTIVE_STATUSES
        ).count()
        return min(100, int((booked_count / PERIODS_PER_DAY) * 100))

    class Meta:
        verbose_name = "Phòng học"
        verbose_name_plural = "Danh sách phòng học"
        ordering = ['name']


# Định nghĩa model cho Lịch đăng ký
class Booking(models.Model):
    STATUS_CONFIRMED = 'confirmed'
    STATUS_PENDING = 'pending'
    STATUS_RESERVED = 'reserved'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_CONFIRMED, 'Đã duyệt'),
        (STATUS_PENDING, 'Chờ duyệt'),
        (STATUS_RESERVED, 'Đã giữ chỗ'),
        (STATUS_CANCELLED, 'Đã hủy'),
    ]

    ACTIVE_STATUSES = [STATUS_CONFIRMED, STATUS_PENDING, STATUS_RESERVED]

    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', verbose_name="Giáo viên")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings', verbose_name="Phòng học")
    date = models.DateField(verbose_name="Ngày dạy")
    period = models.PositiveIntegerField(
        verbose_name="Tiết học",
        validators=[MinValueValidator(1), MaxValueValidator(PERIODS_PER_DAY)]
    )
    subject = models.CharField(max_length=100, blank=True, default='', verbose_name="Môn học / Mục đích")
    class_name = models.CharField(max_length=50, blank=True, default='', verbose_name="Lớp học")
    student_count = models.PositiveIntegerField(
        default=40, 
        verbose_name="Số học sinh",
        validators=[MinValueValidator(1)]
    )
    note = models.TextField(blank=True, default='', verbose_name="Ghi chú")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_CONFIRMED, verbose_name="Trạng thái")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Thời gian tạo")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Cập nhật lần cuối")

    def __str__(self):
        teacher_name = self.teacher.get_full_name() or self.teacher.username
        return f"{teacher_name} - {self.room.name} - Tiết {self.period} - Ngày {self.date.strftime('%d/%m/%Y')}"

    @property
    def session_display(self):
        return "Sáng" if self.period <= PERIODS_PER_SESSION else "Chiều"

    @property
    def session_period_display(self):
        return self.period if self.period <= PERIODS_PER_SESSION else self.period - PERIODS_PER_SESSION

    def clean(self):
        super().clean()
        if self.period is not None:
            if self.period < 1 or self.period > PERIODS_PER_DAY:
                raise ValidationError({'period': f"Tiết học phải nằm trong khoảng từ 1 đến {PERIODS_PER_DAY}."})
        if self.student_count is not None and self.student_count < 1:
            raise ValidationError({'student_count': "Số học sinh phải lớn hơn 0."})
        if self.room_id:
            if self.room.status != 'available':
                raise ValidationError({'room': f"Phòng {self.room.name} hiện đang ở trạng thái '{self.room.get_status_display()}' và không thể đăng ký."})
            if self.room.capacity and self.student_count and self.student_count > self.room.capacity:
                raise ValidationError({'student_count': f"Số học sinh ({self.student_count}) vượt quá sức chứa tối đa của phòng {self.room.name} ({self.room.capacity} chỗ)."})

    class Meta:
        verbose_name = "Lịch đăng ký"
        verbose_name_plural = "Các lịch đăng ký"
        constraints = [
            models.UniqueConstraint(
                fields=['room', 'date', 'period'],
                condition=~models.Q(status='cancelled'),
                name='unique_active_booking_slot'
            )
        ]
        ordering = ['date', 'period', 'room']


# Model Thông báo
class Notification(models.Model):
    TYPE_CHOICES = [
        ('booking', 'Đặt phòng'),
        ('maintenance', 'Bảo trì'),
        ('reminder', 'Nhắc nhở'),
        ('system', 'Hệ thống'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name="Người nhận")
    title = models.CharField(max_length=200, verbose_name="Tiêu đề")
    message = models.TextField(verbose_name="Nội dung")
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='booking', verbose_name="Loại thông báo")
    is_read = models.BooleanField(default=False, verbose_name="Đã đọc")
    link = models.CharField(max_length=255, blank=True, default='', verbose_name="Liên kết")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Thời gian tạo")

    def __str__(self):
        return f"[{self.get_type_display()}] {self.title} - {self.user.username}"

    class Meta:
        verbose_name = "Thông báo"
        verbose_name_plural = "Trung tâm thông báo"
        ordering = ['-created_at']


# Model Nhật ký kiểm toán
class AuditLog(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, verbose_name="Người thực hiện")
    action = models.CharField(max_length=100, verbose_name="Hành động")
    details = models.TextField(verbose_name="Chi tiết")
    ip_address = models.CharField(max_length=50, blank=True, default='', verbose_name="Địa chỉ IP")
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Thời điểm")

    def __str__(self):
        user_str = self.user.username if self.user else "Hệ thống"
        return f"{self.timestamp.strftime('%d/%m/%Y %H:%M')} | {user_str} | {self.action}"

    class Meta:
        verbose_name = "Nhật ký kiểm toán"
        verbose_name_plural = "Nhật ký kiểm toán"
        ordering = ['-timestamp']


# Model Hồ sơ người dùng / Phân quyền
class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('teacher', 'Giáo viên'),
        ('academic_office', 'Ban giáo vụ'),
        ('admin', 'Quản trị viên'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name="Tài khoản")
    department = models.CharField(max_length=100, default='Tổ Toán - Tin', verbose_name="Tổ bộ môn")
    phone = models.CharField(max_length=20, blank=True, default='', verbose_name="Số điện thoại")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='teacher', verbose_name="Vai trò")
    avatar_url = models.CharField(max_length=255, blank=True, default='', verbose_name="Avatar URL")

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()} - {self.department})"

    @property
    def initials(self):
        full_name = (self.user.get_full_name() or self.user.username).strip()
        if full_name:
            parts = full_name.split()
            if len(parts) >= 2:
                return f"{parts[0][0]}{parts[-1][0]}".upper()
            return full_name[:2].upper()
        return "GV"

    class Meta:
        verbose_name = "Hồ sơ người dùng"
        verbose_name_plural = "Hồ sơ người dùng"


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()
        else:
            UserProfile.objects.create(user=instance)
