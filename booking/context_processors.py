from .models import Notification, UserProfile

def global_context(request):
    context = {
        'school_name': 'THPT Tuy Phong',
        'app_name': 'EduRoom',
        'unread_notifications_count': 0,
        'recent_notifications': [],
        'user_role': 'teacher',
        'user_department': 'Tổ bộ môn',
    }
    if request.user.is_authenticated:
        context['unread_notifications_count'] = Notification.objects.filter(
            user=request.user, is_read=False
        ).count()
        context['recent_notifications'] = Notification.objects.filter(
            user=request.user
        ).order_by('-created_at')[:5]
        
        # Profile
        try:
            profile = request.user.profile
            context['user_role'] = profile.role
            context['user_department'] = profile.department
        except Exception:
            pass
            
        if request.user.is_superuser:
            context['user_role'] = 'admin'
            
    return context
