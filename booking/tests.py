from django.test import TestCase, Client, override_settings
from django.contrib.auth.models import User
from django.urls import reverse
from datetime import date, timedelta
from .models import Room, Booking, Notification, AuditLog, UserProfile


class EduRoomTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create users
        self.teacher = User.objects.create_user(
            username='teacher1',
            password='password123',
            first_name='Nguyễn',
            last_name='An'
        )
        self.teacher_profile = self.teacher.profile
        self.teacher_profile.department = 'Tổ Toán - Tin'
        self.teacher_profile.role = 'teacher'
        self.teacher_profile.save()

        self.academic_user = User.objects.create_user(
            username='academic1',
            password='password123',
            first_name='Trần',
            last_name='Văn'
        )
        self.academic_profile = self.academic_user.profile
        self.academic_profile.role = 'academic_office'
        self.academic_profile.save()

        self.admin_user = User.objects.create_superuser(
            username='admin_test',
            password='password123',
            first_name='Trần',
            last_name='Bình'
        )

        # Create rooms
        self.room_a = Room.objects.create(
            name='A101',
            capacity=45,
            building='Dãy A',
            floor=1,
            equipment='Máy chiếu, Điều hòa',
            status='available'
        )
        self.room_b = Room.objects.create(
            name='B201',
            capacity=35,
            building='Dãy B',
            floor=2,
            equipment='30 PC, Máy chiếu',
            status='available'
        )
        self.room_maint = Room.objects.create(
            name='A102',
            capacity=40,
            building='Dãy A',
            floor=1,
            status='maintenance'
        )

    def test_login_and_dashboard(self):
        # Unauthenticated redirect
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 302)

        # Authenticate
        logged_in = self.client.login(username='teacher1', password='password123')
        self.assertTrue(logged_in)

        # Dashboard access
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nguyễn An")

    def test_booking_page_and_creation(self):
        self.client.login(username='teacher1', password='password123')
        
        # Access booking matrix
        response = self.client.get(reverse('booking_page'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A101')

        # Create booking for period 1 and 2
        tomorrow = date.today() + timedelta(days=1)
        post_data = {
            'room_id': self.room_a.id,
            'selected_date': tomorrow.isoformat(),
            'periods': [1, 2],
            'subject': 'Toán Giải Tích',
            'class_name': '12A1',
            'student_count': 42,
            'note': 'Cần kiểm tra máy chiếu'
        }
        res = self.client.post(reverse('create_booking'), post_data)
        self.assertEqual(res.status_code, 302)

        # Verify in DB
        bookings = Booking.objects.filter(teacher=self.teacher, room=self.room_a, date=tomorrow)
        self.assertEqual(bookings.count(), 2)

        # Verify duplicate booking prevention (conflict handling)
        res_dup = self.client.post(reverse('create_booking'), post_data)
        self.assertEqual(res_dup.status_code, 302)
        # Should still be 2
        self.assertEqual(Booking.objects.filter(room=self.room_a, date=tomorrow).count(), 2)

    def test_booking_validation_rules(self):
        self.client.login(username='teacher1', password='password123')
        tomorrow = date.today() + timedelta(days=1)

        # 1. Invalid period (0 or > 10)
        res = self.client.post(reverse('create_booking'), {
            'room_id': self.room_a.id,
            'selected_date': tomorrow.isoformat(),
            'periods': [0],
            'student_count': 30,
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(Booking.objects.filter(room=self.room_a, date=tomorrow, period=0).count(), 0)

        res_over = self.client.post(reverse('create_booking'), {
            'room_id': self.room_a.id,
            'selected_date': tomorrow.isoformat(),
            'periods': [15],
            'student_count': 30,
        })
        self.assertEqual(res_over.status_code, 302)
        self.assertEqual(Booking.objects.filter(room=self.room_a, date=tomorrow, period=15).count(), 0)

        # 2. Non-positive student count
        res_neg = self.client.post(reverse('create_booking'), {
            'room_id': self.room_a.id,
            'selected_date': tomorrow.isoformat(),
            'periods': [3],
            'student_count': 0,
        })
        self.assertEqual(res_neg.status_code, 302)
        self.assertEqual(Booking.objects.filter(room=self.room_a, date=tomorrow, period=3).count(), 0)

        # 3. Student count exceeding room capacity
        res_cap = self.client.post(reverse('create_booking'), {
            'room_id': self.room_b.id, # capacity 35
            'selected_date': tomorrow.isoformat(),
            'periods': [3],
            'student_count': 50, # exceeds 35
        })
        self.assertEqual(res_cap.status_code, 302)
        self.assertEqual(Booking.objects.filter(room=self.room_b, date=tomorrow, period=3).count(), 0)

        # 4. Attempt to book a room under maintenance
        res_maint = self.client.post(reverse('create_booking'), {
            'room_id': self.room_maint.id,
            'selected_date': tomorrow.isoformat(),
            'periods': [1],
            'student_count': 30,
        })
        self.assertEqual(res_maint.status_code, 302)
        self.assertEqual(Booking.objects.filter(room=self.room_maint, date=tomorrow).count(), 0)

    def test_pending_booking_conflict(self):
        self.client.login(username='teacher1', password='password123')
        target_date = date.today() + timedelta(days=2)

        # Create a pending booking
        Booking.objects.create(
            teacher=self.admin_user,
            room=self.room_a,
            date=target_date,
            period=4,
            status=Booking.STATUS_PENDING
        )

        # Attempt to book the same room/date/period
        res = self.client.post(reverse('create_booking'), {
            'room_id': self.room_a.id,
            'selected_date': target_date.isoformat(),
            'periods': [4],
            'student_count': 30,
        })
        self.assertEqual(res.status_code, 302)

        # The pending booking should not be overwritten, teacher1 should not have a booking
        teacher_bookings = Booking.objects.filter(teacher=self.teacher, room=self.room_a, date=target_date, period=4)
        self.assertEqual(teacher_bookings.count(), 0)

    def test_soft_cancel_and_rebooking(self):
        self.client.login(username='teacher1', password='password123')
        target_date = date.today() + timedelta(days=3)

        b = Booking.objects.create(
            teacher=self.teacher,
            room=self.room_a,
            date=target_date,
            period=5,
            subject='Vật Lý',
            status=Booking.STATUS_CONFIRMED
        )

        # Cancel the booking
        res_cancel = self.client.post(reverse('cancel_booking'), {'booking_ids': str(b.id)})
        self.assertEqual(res_cancel.status_code, 302)

        # Check that the record is soft-cancelled (status = 'cancelled'), NOT permanently deleted
        b.refresh_from_db()
        self.assertEqual(b.status, Booking.STATUS_CANCELLED)

        # Check that the slot is now freed up and can be re-booked without IntegrityError
        res_rebook = self.client.post(reverse('create_booking'), {
            'room_id': self.room_a.id,
            'selected_date': target_date.isoformat(),
            'periods': [5],
            'student_count': 35,
            'subject': 'Toán học mới',
        })
        self.assertEqual(res_rebook.status_code, 302)

        # A new confirmed booking should now exist
        active_bookings = Booking.objects.filter(
            room=self.room_a,
            date=target_date,
            period=5,
            status=Booking.STATUS_CONFIRMED
        )
        self.assertEqual(active_bookings.count(), 1)
        self.assertEqual(active_bookings.first().subject, 'Toán học mới')

        # Total bookings in DB for this slot should be 2 (1 cancelled, 1 confirmed)
        self.assertEqual(Booking.objects.filter(room=self.room_a, date=target_date, period=5).count(), 2)

    def test_quick_booking(self):
        self.client.login(username='teacher1', password='password123')
        tomorrow = date.today() + timedelta(days=1)
        
        response = self.client.get(reverse('quick_booking'), {
            'date': tomorrow.isoformat(),
            'session': 'sang',
            'periods': [1, 2],
            'student_count': 40,
            'equipment': 'Máy chiếu'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A101')

    def test_weekly_calendar(self):
        self.client.login(username='teacher1', password='password123')
        
        # Valid calendar load
        response = self.client.get(reverse('weekly_calendar'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Thứ Hai')

        # Safe handling of invalid week_offset
        res_invalid = self.client.get(reverse('weekly_calendar'), {'week_offset': 'invalid_string'})
        self.assertEqual(res_invalid.status_code, 200)

    def test_room_directory_and_maintenance(self):
        self.client.login(username='admin_test', password='password123')
        
        response = self.client.get(reverse('rooms_directory'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A101')
        self.assertContains(response, 'A102')

        # Toggle maintenance on A101
        res_maint = self.client.post(reverse('toggle_room_maintenance', args=[self.room_a.id]))
        self.assertEqual(res_maint.status_code, 302)
        self.room_a.refresh_from_db()
        self.assertEqual(self.room_a.status, 'maintenance')

    def test_role_permissions(self):
        # Regular teacher cannot toggle maintenance or add room
        self.client.login(username='teacher1', password='password123')
        res_toggle = self.client.post(reverse('toggle_room_maintenance', args=[self.room_a.id]))
        self.assertEqual(res_toggle.status_code, 302)
        self.room_a.refresh_from_db()
        self.assertEqual(self.room_a.status, 'available') # unchanged

        # Academic office CAN toggle maintenance
        self.client.login(username='academic1', password='password123')
        res_acad = self.client.post(reverse('toggle_room_maintenance', args=[self.room_a.id]))
        self.assertEqual(res_acad.status_code, 302)
        self.room_a.refresh_from_db()
        self.assertEqual(self.room_a.status, 'maintenance')

    def test_admin_dashboard_and_export(self):
        self.client.login(username='admin_test', password='password123')
        
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Quản trị hệ thống')

        # Excel export
        res_excel = self.client.get(reverse('export_excel'))
        self.assertEqual(res_excel.status_code, 200)
        self.assertEqual(res_excel['Content-Type'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

        # PDF export (ReportLab)
        res_pdf = self.client.get(reverse('export_pdf'))
        self.assertEqual(res_pdf.status_code, 200)
        self.assertEqual(res_pdf['Content-Type'], 'application/pdf')
        self.assertTrue(res_pdf.content.startswith(b'%PDF-'))

        # HTML printable report fallback
        res_html = self.client.get(reverse('export_pdf'), {'format': 'html'})
        self.assertEqual(res_html.status_code, 200)
        self.assertContains(res_html, 'BÁO CÁO LỊCH SỬ DỤNG PHÒNG HỌC')

    @override_settings(SEMESTER_START_DATE=date(2026, 1, 5))
    def test_semester_configuration(self):
        from booking.views import get_valid_dates
        dates = get_valid_dates(7)
        self.assertTrue(len(dates) > 0)
        self.assertTrue('week' in dates[0])
