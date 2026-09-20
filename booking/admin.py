from django.contrib import admin
from .models import Room, Booking, Notification, AuditLog, UserProfile

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'building', 'floor', 'capacity', 'status', 'equipment')
    list_filter = ('building', 'floor', 'status')
    search_fields = ('name', 'equipment', 'description')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'room', 'date', 'period', 'subject', 'class_name', 'status', 'created_at')
    list_filter = ('date', 'status', 'room__building')
    search_fields = ('teacher__username', 'teacher__first_name', 'teacher__last_name', 'room__name', 'subject')
    date_hierarchy = 'date'

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'type', 'is_read', 'created_at')
    list_filter = ('type', 'is_read')
    search_fields = ('user__username', 'title', 'message')

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'ip_address')
    list_filter = ('action',)
    search_fields = ('user__username', 'details')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'department', 'phone')
    list_filter = ('role', 'department')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'department')