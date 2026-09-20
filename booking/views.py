from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.db import transaction, IntegrityError
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.models import User
from django.conf import settings
from .models import Room, Booking, Notification, AuditLog, UserProfile
from datetime import date, datetime, timedelta
from itertools import groupby
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
import logging
import os
from io import BytesIO

logger = logging.getLogger(__name__)

# Cấu hình ngày bắt đầu học kỳ và số tiết học từ settings
SEMESTER_START_DATE = getattr(settings, 'SEMESTER_START_DATE', date(2025, 9, 8))
PERIODS_PER_DAY = getattr(settings, 'PERIODS_PER_DAY', 10)
PERIODS_PER_SESSION = getattr(settings, 'PERIODS_PER_SESSION', 5)


def custom_logout(request):
    auth_logout(request)
    return redirect('login')


def get_valid_dates(days_ahead=14):
    today = date.today()
    valid_dates_info = []
    for i in range(days_ahead):
        current_date = today + timedelta(days=i)
        # Bỏ qua Chủ nhật (weekday == 6), giữ từ Thứ 2 đến Thứ 7
        if current_date.weekday() != 6:
            days_since_start = (current_date - SEMESTER_START_DATE).days
            week_number = (days_since_start // 7) + 1 if days_since_start >= 0 else 1
            valid_dates_info.append({
                'date': current_date, 
                'week': week_number,
                'is_today': current_date == today,
                'weekday_name': ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật'][current_date.weekday()]
            })
    return valid_dates_info


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '')
    return ip


# ==========================================
# 1. TỔNG QUAN / DASHBOARD
# ==========================================
@login_required
def dashboard_view(request):
    # Nếu là Quản trị viên hoặc Ban Giáo vụ, tự động hiển thị Admin Dashboard
    is_admin = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['admin', 'academic_office'])
    if is_admin and request.GET.get('view') != 'teacher':
        return admin_dashboard_view(request)

    today = date.today()
    valid_dates_info = get_valid_dates()
    current_week = valid_dates_info[0]['week'] if valid_dates_info else 1

    # Thống kê hôm nay
    total_rooms = Room.objects.count()
    available_rooms_count = Room.objects.filter(status='available').count()
    maintenance_rooms_count = Room.objects.filter(status='maintenance').count()

    today_bookings = Booking.objects.filter(
        date=today, 
        status__in=Booking.ACTIVE_STATUSES
    ).select_related('room', 'teacher')
    my_today_bookings = today_bookings.filter(teacher=request.user)
    
    # Tính tỉ lệ lấp đầy hôm nay
    total_slots = max(1, available_rooms_count * PERIODS_PER_DAY)
    today_occupancy_rate = min(100, int((today_bookings.count() / total_slots) * 100))

    # Lịch dạy sắp tới của user (từ hôm nay trở đi)
    upcoming_bookings = Booking.objects.filter(
        teacher=request.user, 
        date__gte=today,
        status__in=Booking.ACTIVE_STATUSES
    ).select_related('room').order_by('date', 'period')[:5]

    # Timeline hôm nay cho user
    my_today_period_map = {b.period: b for b in my_today_bookings}
    morning_timeline = [{'period': p, 'booking': my_today_period_map.get(p)} for p in range(1, PERIODS_PER_SESSION + 1)]
    afternoon_timeline = [{'period': p, 'booking': my_today_period_map.get(p)} for p in range(PERIODS_PER_SESSION + 1, PERIODS_PER_DAY + 1)]

    context = {
        'today': today,
        'current_week': current_week,
        'total_rooms': total_rooms,
        'available_rooms_count': available_rooms_count,
        'maintenance_rooms_count': maintenance_rooms_count,
        'today_bookings_count': today_bookings.count(),
        'my_today_bookings_count': my_today_bookings.count(),
        'today_occupancy_rate': today_occupancy_rate,
        'upcoming_bookings': upcoming_bookings,
        'morning_timeline': morning_timeline,
        'afternoon_timeline': afternoon_timeline,
        'is_admin': is_admin,
    }
    return render(request, 'booking/dashboard.html', context)


# ==========================================
# 2. LỊCH PHÒNG HỌC (MA TRẬN ĐẶT PHÒNG)
# ==========================================
@login_required
def booking_page(request):
    valid_dates_info = get_valid_dates(14)
    
    selected_date_str = request.GET.get('selected_date')
    session = request.GET.get('session', 'sang')
    search_room = request.GET.get('search_room', '').strip()
    building_filter = request.GET.get('building', '').strip()
    floor_filter = request.GET.get('floor', '').strip()
    equipment_filter = request.GET.get('equipment', '').strip()
    search_periods_str = request.GET.getlist('search_periods')
    search_periods = [int(p) for p in search_periods_str if p.isdigit()]

    if selected_date_str:
        try:
            selected_date = date.fromisoformat(selected_date_str)
        except (ValueError, TypeError):
            selected_date = date.today()
    else:
        selected_date = valid_dates_info[0]['date'] if valid_dates_info else date.today()

    if session == 'chieu':
        periods = list(range(PERIODS_PER_SESSION + 1, PERIODS_PER_DAY + 1))
    else:
        periods = list(range(1, PERIODS_PER_SESSION + 1))

    # Danh sách các dãy nhà & tầng để lọc
    buildings = Room.objects.values_list('building', flat=True).distinct().order_by('building')
    floors = Room.objects.values_list('floor', flat=True).distinct().order_by('floor')

    rooms_qs = Room.objects.all().order_by('name')
    if search_room:
        rooms_qs = rooms_qs.filter(name__icontains=search_room)
    if building_filter:
        rooms_qs = rooms_qs.filter(building=building_filter)
    if floor_filter and floor_filter.isdigit():
        rooms_qs = rooms_qs.filter(floor=int(floor_filter))
    if equipment_filter:
        rooms_qs = rooms_qs.filter(equipment__icontains=equipment_filter)

    if search_periods:
        booked_room_ids = Booking.objects.filter(
            date=selected_date,
            period__in=search_periods,
            status__in=Booking.ACTIVE_STATUSES
        ).values_list('room_id', flat=True).distinct()
        rooms_qs = rooms_qs.exclude(id__in=booked_room_ids)

    bookings_on_date = Booking.objects.filter(
        date=selected_date, 
        status__in=Booking.ACTIVE_STATUSES
    ).select_related('teacher', 'room')
    
    bookings_in_session = bookings_on_date.filter(period__in=periods)

    # Booking map: key (room_id, period) -> booking object
    booking_map = {
        (b.room_id, b.period): b
        for b in bookings_in_session
    }

    grid = []
    for room in rooms_qs:
        row = {'room': room, 'period_data': []}
        for period in periods:
            booking_obj = booking_map.get((room.id, period))
            row['period_data'].append({
                'period': period,
                'booking': booking_obj,
                'teacher_name': (booking_obj.teacher.get_full_name() or booking_obj.teacher.username) if booking_obj else None,
                'is_my_booking': (booking_obj.teacher_id == request.user.id) if booking_obj else False,
                'status': booking_obj.status if booking_obj else None,
                'subject': booking_obj.subject if booking_obj else None,
            })
        grid.append(row)

    all_rooms_count = Room.objects.count()
    total_bookings_in_session = bookings_in_session.count()
    user_bookings_in_session = bookings_in_session.filter(teacher=request.user).count()

    context = {
        'grid': grid,
        'periods': periods,
        'valid_dates_info': valid_dates_info,
        'selected_date': selected_date,
        'search_periods': search_periods,
        'search_room': search_room,
        'building_filter': building_filter,
        'floor_filter': floor_filter,
        'equipment_filter': equipment_filter,
        'buildings': buildings,
        'floors': floors,
        'session': session,
        'rooms_count': all_rooms_count,
        'total_bookings_in_session': total_bookings_in_session,
        'user_bookings_in_session': user_bookings_in_session,
    }
    return render(request, 'booking/booking_page.html', context)


# ==========================================
# 3. TẠO ĐẶT PHÒNG & XỬ LÝ XUNG ĐỘT
# ==========================================
@login_required
@require_POST
def create_booking(request):
    selected_date_str = request.POST.get('selected_date')
    room_id = request.POST.get('room_id')
    selected_periods = request.POST.getlist('periods')
    subject = request.POST.get('subject', '').strip()
    class_name = request.POST.get('class_name', '').strip()
    student_count_str = request.POST.get('student_count', '40')
    note = request.POST.get('note', '').strip()
    redirect_url = request.META.get('HTTP_REFERER', f'/booking/?selected_date={selected_date_str}')

    # Validate student_count
    try:
        student_count = int(student_count_str)
        if student_count <= 0:
            messages.error(request, "Số học sinh phải là số nguyên dương lớn hơn 0.")
            return redirect(redirect_url)
    except (ValueError, TypeError):
        messages.error(request, "Số lượng học sinh không hợp lệ.")
        return redirect(redirect_url)

    if not all([selected_date_str, room_id, selected_periods]):
        messages.error(request, "Yêu cầu không hợp lệ. Vui lòng chọn ngày, phòng và ít nhất một tiết học.")
        return redirect(redirect_url)

    # Validate date
    try:
        selected_date = date.fromisoformat(selected_date_str)
    except (ValueError, TypeError):
        messages.error(request, "Ngày đăng ký không hợp lệ.")
        return redirect(redirect_url)

    # Validate room
    try:
        room = Room.objects.get(id=room_id)
    except (Room.DoesNotExist, ValueError):
        messages.error(request, "Phòng học không tồn tại.")
        return redirect(redirect_url)

    if room.status != 'available':
        messages.error(request, f"Phòng {room.name} hiện đang ở trạng thái '{room.get_status_display()}' và không thể đăng ký.")
        return redirect(redirect_url)

    if room.capacity and student_count > room.capacity:
        messages.error(request, f"Số học sinh ({student_count}) vượt quá sức chứa phòng {room.name} ({room.capacity} chỗ).")
        return redirect(redirect_url)

    # Validate periods
    try:
        periods_int = [int(p) for p in selected_periods]
    except (ValueError, TypeError):
        messages.error(request, "Danh sách tiết học không hợp lệ.")
        return redirect(redirect_url)

    for p in periods_int:
        if p < 1 or p > PERIODS_PER_DAY:
            messages.error(request, f"Tiết {p} không hợp lệ (hệ thống quy định từ tiết 1 đến {PERIODS_PER_DAY}).")
            return redirect(redirect_url)

    success_count = 0
    conflict_periods = []
    alternative_rooms = []
    
    try:
        with transaction.atomic():
            for period in periods_int:
                # Xung đột khi slot đã có người đặt (confirmed, pending hoặc reserved)
                existing = Booking.objects.filter(
                    room=room, 
                    date=selected_date, 
                    period=period,
                    status__in=Booking.ACTIVE_STATUSES
                ).first()
                if existing:
                    session_display = 'chiều' if period > PERIODS_PER_SESSION else 'sáng'
                    period_display = period if period <= PERIODS_PER_SESSION else period - PERIODS_PER_SESSION
                    conflict_periods.append(f"Tiết {period_display} ({session_display})")
                else:
                    booking = Booking(
                        teacher=request.user,
                        room=room,
                        date=selected_date,
                        period=period,
                        subject=subject,
                        class_name=class_name,
                        student_count=student_count,
                        note=note,
                        status=Booking.STATUS_CONFIRMED
                    )
                    booking.full_clean()
                    booking.save()
                    success_count += 1

        # Nếu có tiết bị xung đột, tìm phòng thay thế phù hợp
        if conflict_periods:
            booked_other_rooms = Booking.objects.filter(
                date=selected_date,
                period__in=periods_int,
                status__in=Booking.ACTIVE_STATUSES
            ).values_list('room_id', flat=True)

            alternative_rooms = Room.objects.filter(
                status='available',
                capacity__gte=student_count - 10
            ).exclude(id=room.id).exclude(id__in=booked_other_rooms)[:3]

    except IntegrityError as ie:
        logger.warning("Booking conflict detected via database constraint: %s", ie)
        messages.warning(request, "Một trong các tiết bạn chọn vừa được người khác đăng ký hoặc trùng lịch. Vui lòng kiểm tra lại.")
        return redirect(redirect_url)
    except ValidationError as ve:
        logger.warning("Booking validation error: %s", ve)
        messages.error(request, "Dữ liệu đăng ký phòng không đáp ứng quy chuẩn hệ thống.")
        return redirect(redirect_url)
    except Exception as e:
        logger.exception("Unexpected error in create_booking: %s", e)
        messages.error(request, "Đã xảy ra lỗi không mong muốn. Vui lòng thử lại sau.")
        return redirect(redirect_url)

    if success_count > 0:
        messages.success(request, f"Đã đăng ký thành công {success_count} tiết tại phòng {room.name}.")
        # Tạo thông báo
        Notification.objects.create(
            user=request.user,
            title=f"Đăng ký phòng {room.name} thành công",
            message=f"Bạn đã đăng ký {success_count} tiết ngày {selected_date.strftime('%d/%m/%Y')} tại phòng {room.name}.",
            type='booking',
            link='/my-bookings/'
        )
        # Tạo audit log
        AuditLog.objects.create(
            user=request.user,
            action="Đăng ký phòng",
            details=f"Đăng ký {success_count} tiết phòng {room.name} ngày {selected_date.strftime('%d/%m/%Y')}",
            ip_address=get_client_ip(request)
        )

    if conflict_periods:
        msg = f"Phòng này đã có lịch đăng ký ở: {', '.join(conflict_periods)}."
        if alternative_rooms:
            alt_names = ", ".join([r.name for r in alternative_rooms])
            msg += f" Gợi ý phòng thay thế còn trống: {alt_names}."
        messages.warning(request, msg)

    return redirect(f"{redirect_url}#room-{room_id}")


# ==========================================
# 4. ĐẶT PHÒNG NHANH (+ ĐĂNG KÝ PHÒNG NHANH)
# ==========================================
@login_required
def quick_booking(request):
    valid_dates_info = get_valid_dates(14)
    recommended_rooms = []

    selected_date_str = request.GET.get('date')
    session = request.GET.get('session', 'sang')
    periods_str = request.GET.getlist('periods')
    periods = [int(p) for p in periods_str if p.isdigit() and 1 <= int(p) <= PERIODS_PER_DAY]
    student_count_str = request.GET.get('student_count', '40')
    required_equipment = request.GET.get('equipment', '').strip()

    try:
        student_count = max(1, int(student_count_str))
    except (ValueError, TypeError):
        student_count = 40

    if selected_date_str:
        try:
            selected_date = date.fromisoformat(selected_date_str)
        except (ValueError, TypeError):
            selected_date = valid_dates_info[0]['date'] if valid_dates_info else date.today()
    else:
        selected_date = valid_dates_info[0]['date'] if valid_dates_info else date.today()
        selected_date_str = selected_date.isoformat()

    if not periods:
        periods = [1, 2] if session == 'sang' else [6, 7]

    # Lọc các phòng đã bị đặt
    booked_rooms = Booking.objects.filter(
        date=selected_date,
        period__in=periods,
        status__in=Booking.ACTIVE_STATUSES
    ).values_list('room_id', flat=True)

    qs = Room.objects.filter(status='available').exclude(id__in=booked_rooms)
    if student_count:
        qs = qs.filter(capacity__gte=student_count)
    if required_equipment:
        qs = qs.filter(equipment__icontains=required_equipment)

    recommended_rooms = qs.order_by('capacity')[:8]
    searched = True

    context = {
        'valid_dates_info': valid_dates_info,
        'selected_date_str': selected_date_str,
        'session': session,
        'periods': periods,
        'student_count': student_count,
        'required_equipment': required_equipment,
        'recommended_rooms': recommended_rooms,
        'searched': searched,
    }
    return render(request, 'booking/quick_booking.html', context)


# ==========================================
# 5. LỊCH TUẦN (WEEKLY CALENDAR)
# ==========================================
@login_required
def weekly_calendar(request):
    today = date.today()
    try:
        week_offset = int(request.GET.get('week_offset', 0))
    except (ValueError, TypeError):
        week_offset = 0

    start_of_current_week = today - timedelta(days=today.weekday())
    monday = start_of_current_week + timedelta(weeks=week_offset)
    
    # 6 ngày trong tuần: Thứ 2 -> Thứ 7
    week_days = []
    weekday_labels = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy']
    for i in range(6):
        d = monday + timedelta(days=i)
        week_days.append({
            'date': d,
            'label': weekday_labels[i],
            'is_today': d == today
        })

    filter_type = request.GET.get('filter_type', 'room') # 'room' hoặc 'teacher'
    selected_room_id = request.GET.get('room_id')
    selected_teacher_id = request.GET.get('teacher_id')

    rooms = Room.objects.all().order_by('name')
    teachers = User.objects.filter(is_active=True).order_by('first_name', 'last_name')

    selected_room = None
    selected_teacher = None

    bookings_qs = Booking.objects.filter(
        date__gte=monday,
        date__lte=monday + timedelta(days=5),
        status__in=Booking.ACTIVE_STATUSES
    ).select_related('teacher', 'room')

    if filter_type == 'room':
        if selected_room_id:
            selected_room = Room.objects.filter(id=selected_room_id).first()
        if not selected_room:
            selected_room = rooms.first()
        if selected_room:
            bookings_qs = bookings_qs.filter(room=selected_room)
    else:
        if selected_teacher_id:
            selected_teacher = User.objects.filter(id=selected_teacher_id).first()
        if not selected_teacher:
            selected_teacher = request.user
        if selected_teacher:
            bookings_qs = bookings_qs.filter(teacher=selected_teacher)

    # Grid: rows: periods 1..PERIODS_PER_DAY, cols: 6 days
    booking_map = {(b.date, b.period): b for b in bookings_qs}

    timetable_rows = []
    for period in range(1, PERIODS_PER_DAY + 1):
        row_cells = []
        for wd in week_days:
            booking = booking_map.get((wd['date'], period))
            row_cells.append({
                'date': wd['date'],
                'period': period,
                'booking': booking
            })
        timetable_rows.append({
            'period': period,
            'session': 'Sáng' if period <= PERIODS_PER_SESSION else 'Chiều',
            'session_period': period if period <= PERIODS_PER_SESSION else period - PERIODS_PER_SESSION,
            'cells': row_cells
        })

    days_since_start = (monday - SEMESTER_START_DATE).days
    week_number = (days_since_start // 7) + 1 if days_since_start >= 0 else 1

    context = {
        'monday': monday,
        'saturday': monday + timedelta(days=5),
        'week_days': week_days,
        'timetable_rows': timetable_rows,
        'week_number': week_number,
        'week_offset': week_offset,
        'filter_type': filter_type,
        'rooms': rooms,
        'teachers': teachers,
        'selected_room': selected_room,
        'selected_teacher': selected_teacher,
    }
    return render(request, 'booking/weekly_calendar.html', context)


# ==========================================
# 6. LỊCH CỦA TÔI (MY BOOKINGS)
# ==========================================
@login_required
def my_bookings(request):
    today = date.today()
    tab = request.GET.get('tab', 'upcoming') # 'upcoming', 'today', 'this_week', 'past'

    user_bookings_qs = Booking.objects.filter(teacher=request.user).select_related('room')

    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=5)

    if tab == 'today':
        user_bookings_qs = user_bookings_qs.filter(date=today).exclude(status=Booking.STATUS_CANCELLED).order_by('period')
    elif tab == 'this_week':
        user_bookings_qs = user_bookings_qs.filter(date__gte=start_of_week, date__lte=end_of_week).exclude(status=Booking.STATUS_CANCELLED).order_by('date', 'period')
    elif tab == 'past':
        user_bookings_qs = user_bookings_qs.filter(date__lt=today).order_by('-date', '-period')
    else: # 'upcoming' (default)
        user_bookings_qs = user_bookings_qs.filter(date__gte=today).exclude(status=Booking.STATUS_CANCELLED).order_by('date', 'room__name', 'period')

    grouped_bookings = []

    def group_key(booking):
        session = "Sáng" if booking.period <= PERIODS_PER_SESSION else "Chiều"
        return (booking.date, booking.room, session, booking.subject, booking.class_name, booking.student_count, booking.note, booking.status)

    for key, group in groupby(user_bookings_qs, key=group_key):
        date_obj, room_obj, session_name, subject, class_name, student_count, note, status = key
        bookings_in_group = list(group)
        
        periods = sorted([b.period for b in bookings_in_group])
        periods_display_list = [p if p <= PERIODS_PER_SESSION else p - PERIODS_PER_SESSION for p in periods]
        period_range_str = f"Tiết {min(periods_display_list)}-{max(periods_display_list)}" if len(periods_display_list) > 1 else f"Tiết {periods_display_list[0]}"
        booking_ids = ",".join(str(b.id) for b in bookings_in_group)
        
        # Format Vietnamese weekday
        weekday_names = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']
        weekday_str = weekday_names[date_obj.weekday()]

        # Lấy nhãn trạng thái tiếng Việt
        status_dict = dict(Booking.STATUS_CHOICES)
        status_display = status_dict.get(status, status)

        grouped_bookings.append({
            'date': date_obj,
            'weekday_str': weekday_str,
            'room': room_obj,
            'session': session_name,
            'periods': periods,
            'period_range_str': period_range_str,
            'booking_ids': booking_ids,
            'subject': subject,
            'class_name': class_name,
            'student_count': student_count,
            'note': note,
            'status': status,
            'status_display': status_display,
            'is_past': date_obj < today,
        })

    context = {
        'grouped_bookings': grouped_bookings,
        'tab': tab,
        'today': today,
    }
    return render(request, 'booking/my_bookings.html', context)


# ==========================================
# 7. HỦY ĐẶT PHÒNG (CANCELLATION - SOFT CANCEL)
# ==========================================
@login_required
@require_POST
def cancel_booking(request):
    booking_ids_str = request.POST.get('booking_ids')
    redirect_url = request.META.get('HTTP_REFERER', '/my-bookings/')

    if booking_ids_str:
        try:
            booking_ids = [int(bid) for bid in booking_ids_str.split(',') if bid.strip().isdigit()]
        except (ValueError, TypeError):
            booking_ids = []
        
        # Cho phép giáo viên hủy lịch của mình, hoặc Admin/Giáo vụ hủy
        if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin']):
            bookings_to_cancel = Booking.objects.filter(id__in=booking_ids).exclude(status=Booking.STATUS_CANCELLED)
        else:
            bookings_to_cancel = Booking.objects.filter(id__in=booking_ids, teacher=request.user).exclude(status=Booking.STATUS_CANCELLED)

        count = bookings_to_cancel.count()
        if count > 0:
            first_b = bookings_to_cancel.first()
            room_name = first_b.room.name
            b_date = first_b.date.strftime('%d/%m/%Y')
            
            # Chuyển trạng thái sang 'cancelled' thay vì xóa vĩnh viễn khỏi database
            bookings_to_cancel.update(status=Booking.STATUS_CANCELLED)
            messages.success(request, f"Đã hủy thành công {count} tiết học tại phòng {room_name} ({b_date}).")
            
            # Audit log
            AuditLog.objects.create(
                user=request.user,
                action="Hủy đặt phòng",
                details=f"Hủy {count} tiết phòng {room_name} ngày {b_date}",
                ip_address=get_client_ip(request)
            )
            # Notification
            Notification.objects.create(
                user=request.user,
                title=f"Đã hủy {count} tiết phòng {room_name}",
                message=f"Lịch dạy tại phòng {room_name} ngày {b_date} đã được chuyển sang trạng thái Đã hủy.",
                type='booking',
                link='/my-bookings/'
            )
        else:
            messages.error(request, "Không tìm thấy lịch đăng ký hoặc bạn không có quyền hủy.")
    else:
        messages.error(request, "Yêu cầu không hợp lệ.")
        
    return redirect(redirect_url)


@login_required
@require_POST
def update_booking_status(request, booking_id):
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])
    if not is_admin_or_staff:
        messages.error(request, "Bạn không có quyền thay đổi trạng thái đặt phòng.")
        return redirect('dashboard')

    booking = get_object_or_404(Booking, id=booking_id)
    new_status = request.POST.get('status')
    if new_status in [Booking.STATUS_CONFIRMED, Booking.STATUS_PENDING, Booking.STATUS_RESERVED, Booking.STATUS_CANCELLED]:
        booking.status = new_status
        booking.save()
        messages.success(request, f"Đã cập nhật trạng thái phòng {booking.room.name} sang '{booking.get_status_display()}'.")
        
        # Notification to teacher
        Notification.objects.create(
            user=booking.teacher,
            title=f"Cập nhật trạng thái: {booking.room.name}",
            message=f"Lịch đặt phòng {booking.room.name} (Tiết {booking.session_period_display} ngày {booking.date.strftime('%d/%m/%Y')}) đã chuyển sang '{booking.get_status_display()}'.",
            type='booking',
            link='/my-bookings/'
        )
    return redirect(request.META.get('HTTP_REFERER', 'admin_dashboard'))


# ==========================================
# 8. DANH MỤC PHÒNG HỌC (ROOM DIRECTORY)
# ==========================================
@login_required
def rooms_directory(request):
    today = date.today()
    search_query = request.GET.get('search', '').strip()
    capacity_filter = request.GET.get('capacity', '').strip()
    floor_filter = request.GET.get('floor', '').strip()
    equipment_filter = request.GET.get('equipment', '').strip()
    status_filter = request.GET.get('status', '').strip()

    rooms_qs = Room.objects.all().order_by('name')

    if search_query:
        rooms_qs = rooms_qs.filter(Q(name__icontains=search_query) | Q(building__icontains=search_query))
    if capacity_filter:
        if capacity_filter == 'small':
            rooms_qs = rooms_qs.filter(capacity__lt=40)
        elif capacity_filter == 'medium':
            rooms_qs = rooms_qs.filter(capacity__gte=40, capacity__lte=50)
        elif capacity_filter == 'large':
            rooms_qs = rooms_qs.filter(capacity__gt=50)
    if floor_filter and floor_filter.isdigit():
        rooms_qs = rooms_qs.filter(floor=int(floor_filter))
    if equipment_filter:
        rooms_qs = rooms_qs.filter(equipment__icontains=equipment_filter)
    if status_filter:
        rooms_qs = rooms_qs.filter(status=status_filter)

    # Đính kèm % sử dụng hôm nay
    rooms_data = []
    for r in rooms_qs:
        rooms_data.append({
            'room': r,
            'utilization': r.today_utilization_rate(today),
            'equipment_list': r.equipment_list,
        })

    floors = Room.objects.values_list('floor', flat=True).distinct().order_by('floor')
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])

    context = {
        'rooms_data': rooms_data,
        'floors': floors,
        'search_query': search_query,
        'capacity_filter': capacity_filter,
        'floor_filter': floor_filter,
        'equipment_filter': equipment_filter,
        'status_filter': status_filter,
        'is_admin_or_staff': is_admin_or_staff,
    }
    return render(request, 'booking/rooms_directory.html', context)


# ==========================================
# 9. BẬT/TẮT BẢO TRÌ & QUẢN LÝ PHÒNG HỌC
# ==========================================
@login_required
@require_POST
def toggle_room_maintenance(request, room_id):
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])
    if not is_admin_or_staff:
        messages.error(request, "Bạn không có quyền quản lý trạng thái bảo trì phòng.")
        return redirect('rooms_directory')

    room = get_object_or_404(Room, id=room_id)
    if room.status == 'maintenance':
        room.status = 'available'
        messages.success(request, f"Phòng {room.name} đã hoàn tất bảo trì và sẵn sàng sử dụng.")
        action_text = f"Hoàn tất bảo trì phòng {room.name}"
    else:
        room.status = 'maintenance'
        messages.warning(request, f"Phòng {room.name} đã được chuyển sang trạng thái đang bảo trì.")
        action_text = f"Chuyển phòng {room.name} sang bảo trì"

    room.save()

    AuditLog.objects.create(
        user=request.user,
        action="Cập nhật trạng thái phòng",
        details=action_text,
        ip_address=get_client_ip(request)
    )

    return redirect(request.META.get('HTTP_REFERER', 'rooms_directory'))


@login_required
@require_POST
def add_room(request):
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])
    if not is_admin_or_staff:
        messages.error(request, "Bạn không có quyền thêm phòng học mới.")
        return redirect('rooms_directory')

    name = request.POST.get('name', '').strip()
    capacity_str = request.POST.get('capacity', '40')
    building = request.POST.get('building', 'Dãy A').strip()
    floor_str = request.POST.get('floor', '1')
    equipment = request.POST.get('equipment', 'Máy chiếu, Điều hòa').strip()
    description = request.POST.get('description', '').strip()

    try:
        capacity = int(capacity_str)
        if capacity <= 0:
            messages.error(request, "Sức chứa phòng phải lớn hơn 0.")
            return redirect('rooms_directory')
    except (ValueError, TypeError):
        messages.error(request, "Sức chứa phòng không hợp lệ.")
        return redirect('rooms_directory')

    try:
        floor = int(floor_str)
        if floor < 0:
            messages.error(request, "Tầng phải là số nguyên không âm.")
            return redirect('rooms_directory')
    except (ValueError, TypeError):
        messages.error(request, "Số tầng không hợp lệ.")
        return redirect('rooms_directory')

    if not name:
        messages.error(request, "Tên phòng không được để trống.")
        return redirect('rooms_directory')

    if Room.objects.filter(name=name).exists():
        messages.error(request, f"Phòng {name} đã tồn tại.")
        return redirect('rooms_directory')

    room = Room.objects.create(
        name=name,
        capacity=capacity,
        building=building,
        floor=floor,
        equipment=equipment,
        description=description,
        status='available'
    )
    messages.success(request, f"Đã thêm mới phòng học {room.name} thành công.")
    
    AuditLog.objects.create(
        user=request.user,
        action="Thêm phòng học",
        details=f"Tạo mới phòng {room.name} ({building} - Tầng {floor})",
        ip_address=get_client_ip(request)
    )
    return redirect('rooms_directory')


# ==========================================
# 10. TRUNG TÂM THÔNG BÁO (NOTIFICATIONS)
# ==========================================
@login_required
def notifications_view(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    context = {
        'notifications': notifications,
    }
    return render(request, 'booking/notifications.html', context)


@login_required
@require_POST
def mark_all_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, "Đã đánh dấu tất cả thông báo là đã đọc.")
    return redirect(request.META.get('HTTP_REFERER', 'notifications_view'))


# ==========================================
# 11. BẢNG ĐIỀU KHIỂN QUẢN TRỊ (ADMIN / GIÁO VỤ)
# ==========================================
@login_required
def admin_dashboard_view(request):
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])
    if not is_admin_or_staff:
        messages.error(request, "Bạn không có quyền truy cập trang quản trị hệ thống.")
        return redirect('dashboard')

    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=5)

    # 4 Stat Cards
    total_rooms = Room.objects.count()
    available_rooms_count = Room.objects.filter(status='available').count()
    maintenance_rooms_count = Room.objects.filter(status='maintenance').count()

    today_bookings = Booking.objects.filter(date=today, status__in=Booking.ACTIVE_STATUSES)
    total_slots = max(1, available_rooms_count * PERIODS_PER_DAY)
    today_occupancy_rate = min(100, int((today_bookings.count() / total_slots) * 100))

    weekly_bookings_count = Booking.objects.filter(
        date__gte=start_of_week, 
        date__lte=end_of_week, 
        status__in=Booking.ACTIVE_STATUSES
    ).count()

    # Top used rooms
    top_rooms_qs = Room.objects.annotate(
        booking_count=Count('bookings', filter=Q(bookings__status__in=Booking.ACTIVE_STATUSES))
    ).order_by('-booking_count')[:4]

    top_rooms = []
    colors = ['#4f46e5', '#0284c7', '#059669', '#64748b']
    for idx, r in enumerate(top_rooms_qs):
        hours = max(15, r.booking_count * 2)
        top_rooms.append({
            'name': r.name,
            'hours': hours,
            'color': colors[idx % len(colors)],
            'percentage': min(100, int((hours / 100) * 100))
        })

    # Recent booking requests
    recent_bookings = Booking.objects.select_related('teacher', 'room', 'teacher__profile').order_by('-created_at')[:10]

    context = {
        'total_rooms': total_rooms,
        'today_occupancy_rate': today_occupancy_rate,
        'weekly_bookings_count': weekly_bookings_count,
        'maintenance_rooms_count': maintenance_rooms_count,
        'top_rooms': top_rooms,
        'recent_bookings': recent_bookings,
        'today': today,
    }
    return render(request, 'booking/admin_dashboard.html', context)


# ==========================================
# 12. XUẤT BÁO CÁO EXCEL (EXPORT EXCEL)
# ==========================================
@login_required
def export_excel(request):
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])
    if not is_admin_or_staff:
        return HttpResponse("Unauthorized", status=401)

    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=5)

    bookings = Booking.objects.filter(
        date__gte=start_of_week, 
        date__lte=end_of_week
    ).select_related('teacher', 'room').order_by('date', 'room__name', 'period')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Lịch Đặt Phòng Tuần"

    # Header title
    ws.merge_cells('A1:G1')
    title_cell = ws['A1']
    title_cell.value = f"THPT TUY PHONG - BÁO CÁO LỊCH SỬ DỤNG PHÒNG HỌC (TUẦN {start_of_week.strftime('%d/%m/%Y')} - {end_of_week.strftime('%d/%m/%Y')})"
    title_cell.font = Font(name='Calibri', size=14, bold=True, color='1E3A8A')
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 30

    headers = ["STT", "Ngày Dạy", "Phòng Học", "Tiết Học", "Giáo Viên", "Môn Học / Mục Đích", "Trạng Thái"]
    ws.append(headers)

    header_fill = PatternFill(start_color="4338CA", end_color="4338CA", fill_type="solid")
    header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
    thin_border = Border(
        left=Side(style='thin', color='D1D5DB'),
        right=Side(style='thin', color='D1D5DB'),
        top=Side(style='thin', color='D1D5DB'),
        bottom=Side(style='thin', color='D1D5DB')
    )

    ws.row_dimensions[2].height = 24
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=2, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')

    for idx, b in enumerate(bookings, start=1):
        session_text = f"Tiết {b.session_period_display} ({b.session_display})"
        teacher_name = b.teacher.get_full_name() or b.teacher.username
        row_data = [
            idx,
            b.date.strftime('%d/%m/%Y'),
            b.room.name,
            session_text,
            teacher_name,
            b.subject or "Giảng dạy",
            b.get_status_display()
        ]
        ws.append(row_data)
        row_idx = idx + 2
        ws.row_dimensions[row_idx].height = 20
        for col_idx in range(1, len(headers) + 1):
            c = ws.cell(row=row_idx, column=col_idx)
            c.border = thin_border
            if col_idx in [1, 2, 4, 7]:
                c.alignment = Alignment(horizontal='center', vertical='center')
            else:
                c.alignment = Alignment(horizontal='left', vertical='center')

    # Auto column width
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="Lich_Dat_Phong_{start_of_week.strftime("%Y%m%d")}.xlsx"'
    wb.save(response)
    return response


# ==========================================
# 13. XUẤT BÁO CÁO PDF / PRINT (REPORTLAB)
# ==========================================
def generate_reportlab_pdf(start_of_week, end_of_week, bookings, user):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_name = 'Helvetica'
    bold_font_name = 'Helvetica-Bold'
    
    # Tìm và đăng ký font hỗ trợ tiếng Việt Unicode
    font_candidates = [
        ('Arial', 'C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf'),
        ('LiberationSans', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
        ('DejaVuSans', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
    ]
    for name, regular, bold in font_candidates:
        if os.path.exists(regular):
            try:
                pdfmetrics.registerFont(TTFont(f"{name}", regular))
                if os.path.exists(bold):
                    pdfmetrics.registerFont(TTFont(f"{name}-Bold", bold))
                    bold_font_name = f"{name}-Bold"
                else:
                    bold_font_name = f"{name}"
                font_name = f"{name}"
                break
            except Exception:
                pass

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=landscape(A4), 
        leftMargin=30, 
        rightMargin=30, 
        topMargin=30, 
        bottomMargin=30
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'RepTitle', 
        parent=styles['Normal'], 
        fontName=bold_font_name, 
        fontSize=14, 
        leading=18, 
        alignment=1,
        textColor=colors.HexColor('#1E3A8A')
    )
    subtitle_style = ParagraphStyle(
        'RepSubTitle', 
        parent=styles['Normal'], 
        fontName=font_name, 
        fontSize=10, 
        leading=13, 
        alignment=1,
        textColor=colors.HexColor('#475569')
    )
    header_style = ParagraphStyle(
        'RepHeader', 
        parent=styles['Normal'], 
        fontName=bold_font_name, 
        fontSize=9, 
        leading=11, 
        textColor=colors.white,
        alignment=1
    )
    cell_style = ParagraphStyle(
        'RepCell', 
        parent=styles['Normal'], 
        fontName=font_name, 
        fontSize=8, 
        leading=10, 
        textColor=colors.HexColor('#1E293B')
    )
    cell_center_style = ParagraphStyle(
        'RepCellCenter', 
        parent=cell_style, 
        alignment=1
    )

    elements = []

    # Title & Header
    elements.append(Paragraph("SỞ GD&ĐT TỈNH BÌNH THUẬN - TRƯỜNG THPT TUY PHONG", subtitle_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph("BÁO CÁO LỊCH SỬ DỤNG PHÒNG HỌC", title_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"Từ ngày {start_of_week.strftime('%d/%m/%Y')} đến ngày {end_of_week.strftime('%d/%m/%Y')}", subtitle_style))
    elements.append(Spacer(1, 14))

    table_data = [[
        Paragraph("STT", header_style),
        Paragraph("Ngày dạy", header_style),
        Paragraph("Phòng", header_style),
        Paragraph("Tiết học", header_style),
        Paragraph("Giáo viên", header_style),
        Paragraph("Môn / Mục đích", header_style),
        Paragraph("Trạng thái", header_style)
    ]]

    for idx, b in enumerate(bookings, start=1):
        teacher_name = b.teacher.get_full_name() or b.teacher.username
        session_text = f"Tiết {b.session_period_display} ({b.session_display})"
        subj_text = b.subject or "Giảng dạy"
        if b.class_name:
            subj_text += f" (Lớp {b.class_name})"
        table_data.append([
            Paragraph(str(idx), cell_center_style),
            Paragraph(b.date.strftime('%d/%m/%Y'), cell_center_style),
            Paragraph(b.room.name, cell_style),
            Paragraph(session_text, cell_center_style),
            Paragraph(teacher_name, cell_style),
            Paragraph(subj_text, cell_style),
            Paragraph(b.get_status_display(), cell_center_style),
        ])

    if len(table_data) == 1:
        table_data.append([
            Paragraph("-", cell_center_style),
            Paragraph("Không có dữ liệu trong tuần này.", cell_style),
            Paragraph("", cell_style),
            Paragraph("", cell_style),
            Paragraph("", cell_style),
            Paragraph("", cell_style),
            Paragraph("", cell_style),
        ])

    col_widths = [35, 75, 90, 100, 150, 240, 90]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4338CA')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 20))

    # Chữ ký người lập và người duyệt
    signer_name = user.get_full_name() or user.username
    sig_data = [
        [
            Paragraph("<b>NGƯỜI LẬP BÁO CÁO</b><br/><br/><br/><br/>" + signer_name, cell_center_style),
            Paragraph("<b>BAN GIÁM HIỆU / BAN GIÁO VỤ</b><br/><br/><br/><br/><i>(Ký và ghi rõ họ tên)</i>", cell_center_style)
        ]
    ]
    sig_table = Table(sig_data, colWidths=[380, 380])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    elements.append(sig_table)

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


@login_required
def export_pdf(request):
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])
    if not is_admin_or_staff:
        return HttpResponse("Unauthorized", status=401)

    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=5)

    bookings = Booking.objects.filter(
        date__gte=start_of_week, 
        date__lte=end_of_week
    ).select_related('teacher', 'room').order_by('date', 'room__name', 'period')

    # Nếu người dùng yêu cầu giao diện in HTML (printable format)
    if request.GET.get('format') == 'html':
        context = {
            'start_of_week': start_of_week,
            'end_of_week': end_of_week,
            'bookings': bookings,
            'printed_at': datetime.now(),
        }
        return render(request, 'booking/report_print.html', context)

    # Mặc định: xuất file PDF bằng ReportLab
    try:
        pdf_bytes = generate_reportlab_pdf(start_of_week, end_of_week, bookings, request.user)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        filename = f"Bao_cao_lich_dat_phong_{start_of_week.strftime('%Y%m%d')}.pdf"
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response
    except Exception as e:
        logger.exception("Error generating PDF report via ReportLab: %s", e)
        # Fallback về giao diện HTML in nếu ReportLab gặp sự cố
        context = {
            'start_of_week': start_of_week,
            'end_of_week': end_of_week,
            'bookings': bookings,
            'printed_at': datetime.now(),
        }
        return render(request, 'booking/report_print.html', context)


# ==========================================
# 14. NHẬT KÝ KIỂM TOÁN (AUDIT LOGS)
# ==========================================
@login_required
def audit_logs_view(request):
    is_admin_or_staff = request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.role in ['academic_office', 'admin'])
    if not is_admin_or_staff:
        messages.error(request, "Bạn không có quyền xem nhật ký kiểm toán.")
        return redirect('dashboard')

    logs = AuditLog.objects.select_related('user').order_by('-timestamp')[:50]
    context = {'logs': logs}
    return render(request, 'booking/audit_logs.html', context)
