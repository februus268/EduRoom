from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from booking.views import custom_logout

urlpatterns = [
    path('admin/', admin.site.urls),
    # URL cho trang đăng nhập/đăng xuất
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', custom_logout, name='logout'),
    # Trang chủ và các chức năng booking sẽ nằm ở root URL
    path('', include('booking.urls')),
]


