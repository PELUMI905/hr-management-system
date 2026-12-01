from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Department, Employee, Attendance, LeaveRequest, Payroll
@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("HR role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("HR role", {"fields": ("role",)}),)
admin.site.register([Department, Employee, Attendance, LeaveRequest, Payroll])
