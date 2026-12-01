from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from hr.views import RegisterView, LogoutView, ProfileView, ChangePasswordView, DashboardView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/register/", RegisterView.as_view()),
    path("api/auth/login/", TokenObtainPairView.as_view()),
    path("api/auth/refresh/", TokenRefreshView.as_view()),
    path("api/auth/logout/", LogoutView.as_view()),
    path("api/auth/profile/", ProfileView.as_view()),
    path("api/auth/change-password/", ChangePasswordView.as_view()),
    path("api/dashboard/", DashboardView.as_view()),
    path("api/", include("hr.urls")),
]
