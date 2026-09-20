from django.urls import path
from . import views

urlpatterns = [
    # Dashboard tổng quan
    path('', views.dashboard_view, name='dashboard'),
    
    # Lịch phòng học (ma trận đặt phòng)
    path('booking/', views.booking_page, name='booking_page'),
    path('booking/create/', views.create_booking, name='create_booking'),
    path('booking/quick/', views.quick_booking, name='quick_booking'),
    
    # Lịch tuần
    path('calendar/', views.weekly_calendar, name='weekly_calendar'),
    
    # Lịch của tôi & Hủy lịch
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('cancel/', views.cancel_booking, name='cancel_booking'),
    
    # Danh mục phòng học & Bảo trì
    path('rooms/', views.rooms_directory, name='rooms_directory'),
    path('rooms/add/', views.add_room, name='add_room'),
    path('rooms/<int:room_id>/maintenance/', views.toggle_room_maintenance, name='toggle_room_maintenance'),
    
    # Trung tâm thông báo
    path('notifications/', views.notifications_view, name='notifications_view'),
    path('notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    
    # Quản trị hệ thống & Báo cáo
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-dashboard/export/excel/', views.export_excel, name='export_excel'),
    path('admin-dashboard/export/pdf/', views.export_pdf, name='export_pdf'),
    path('admin-dashboard/audit-logs/', views.audit_logs_view, name='audit_logs'),
    path('admin-dashboard/bookings/<int:booking_id>/status/', views.update_booking_status, name='update_booking_status'),
]



