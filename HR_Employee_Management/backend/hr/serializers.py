from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from django.db.models import Q
from .models import User, Department, Employee, Attendance, LeaveRequest, Payroll

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]
    def create(self, validated_data):
        return User.objects.create_user(**validated_data, role="EMPLOYEE")

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "role"]
        read_only_fields = ["id", "role"]

class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.IntegerField(read_only=True)
    class Meta:
        model = Department
        fields = "__all__"

class EmployeeSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    class Meta:
        model = Employee
        fields = "__all__"
        read_only_fields = ["id", "date_created", "employment_status"]
    def validate_basic_salary(self, value):
        if value < 0: raise serializers.ValidationError("Salary cannot be negative.")
        return value

class AttendanceSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.first_name", read_only=True)
    class Meta:
        model = Attendance
        fields = "__all__"
        read_only_fields = ["employee", "clock_in", "clock_out", "date_created"]

class LeaveSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRequest
        fields = "__all__"
        read_only_fields = ["employee", "number_of_days", "status", "reviewed_by", "review_comment", "date_requested", "date_reviewed"]
    def validate(self, attrs):
        start, end = attrs.get("start_date"), attrs.get("end_date")
        if start and end and end < start:
            raise serializers.ValidationError({"end_date": "End date cannot be before start date."})
        attrs["number_of_days"] = (end - start).days + 1
        return attrs

class PayrollSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payroll
        fields = "__all__"
        read_only_fields = ["basic_salary", "gross_salary", "net_salary", "payment_status", "payment_date", "date_created"]
    def validate(self, attrs):
        if attrs.get("month", 1) not in range(1, 13):
            raise serializers.ValidationError({"month": "Month must be between 1 and 12."})
        if attrs.get("allowances", 0) < 0 or attrs.get("deductions", 0) < 0:
            raise serializers.ValidationError("Allowances and deductions cannot be negative.")
        return attrs
