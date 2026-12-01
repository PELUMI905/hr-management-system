from datetime import date
from decimal import Decimal
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import generics, viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import User, Department, Employee, Attendance, LeaveRequest, Payroll
from .serializers import (RegisterSerializer, UserSerializer, DepartmentSerializer,
                          EmployeeSerializer, AttendanceSerializer, LeaveSerializer, PayrollSerializer)
from .permissions import IsHR, IsHROrReadOnly, IsManagerOrHR, is_hr

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

class LogoutView(APIView):
    def post(self, request):
        # JWT access tokens are stateless; client should discard access/refresh tokens.
        return Response({"message": "Logged out. Discard the stored JWT tokens."})

class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    def get_object(self): return self.request.user

class ChangePasswordView(APIView):
    def post(self, request):
        old = request.data.get("old_password")
        new = request.data.get("new_password")
        if not request.user.check_password(old or ""):
            return Response({"old_password": "Incorrect password."}, status=400)
        if not new: return Response({"new_password": "This field is required."}, status=400)
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError
        try: validate_password(new, request.user)
        except ValidationError as e: return Response({"new_password": list(e.messages)}, status=400)
        request.user.set_password(new); request.user.save()
        return Response({"message": "Password changed successfully."})

class DepartmentViewSet(viewsets.ModelViewSet):
    serializer_class = DepartmentSerializer
    permission_classes = [IsHROrReadOnly]
    queryset = Department.objects.annotate(employee_count=Count("employees"))
    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.employees.exists():
            return Response({"detail": "Cannot delete a department with assigned employees."}, status=400)
        return super().destroy(request, *args, **kwargs)
    @action(detail=True, methods=["get"])
    def employees(self, request, pk=None):
        dept = self.get_object()
        qs = Employee.objects.filter(department=dept, employment_status="ACTIVE")
        return Response(EmployeeSerializer(qs, many=True).data)

class EmployeeViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeSerializer
    permission_classes = [IsHR]
    queryset = Employee.objects.select_related("user", "department").all()
    search_fields = ["first_name", "last_name", "employee_number", "email"]
    filterset_fields = {"department": ["exact"], "employment_status": ["exact"], "employment_type": ["exact"], "user__role": ["exact"]}
    def perform_create(self, serializer):
        data = self.request.data
        username = data.get("username") or data.get("email")
        password = data.get("password")
        if not username or not password:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"username": "Provide username and password to create the employee login.", "password": "Required."})
        if User.objects.filter(username=username).exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError({"username": "This username already exists."})
        user = User.objects.create_user(username=username, email=data.get("email", ""), password=password, role="EMPLOYEE")
        serializer.save(user=user)
    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.employment_status = "INACTIVE"
        obj.save(update_fields=["employment_status"])
        obj.user.is_active = False
        obj.user.save(update_fields=["is_active"])
        return Response(status=204)

class AttendanceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AttendanceSerializer
    queryset = Attendance.objects.select_related("employee", "employee__user").all()
    filterset_fields = ["date", "status", "employee"]
    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_hr(user): return qs
        if user.role == "MANAGER":
            return qs.filter(employee__department__manager__user=user)
        return qs.filter(employee__user=user)
    @action(detail=False, methods=["post"])
    def clock_in(self, request):
        employee = getattr(request.user, "employee", None)
        if not employee or employee.employment_status != "ACTIVE":
            return Response({"detail": "Active employee profile required."}, status=403)
        today = timezone.localdate()
        obj, created = Attendance.objects.get_or_create(employee=employee, date=today, defaults={"clock_in": timezone.now()})
        if not created:
            return Response({"detail": "You have already clocked in today."}, status=400)
        return Response({"message": "Clock-in successful", "status": obj.status, "clock_in": obj.clock_in}, status=201)
    @action(detail=False, methods=["post"])
    def clock_out(self, request):
        employee = getattr(request.user, "employee", None)
        if not employee or employee.employment_status != "ACTIVE":
            return Response({"detail": "Active employee profile required."}, status=403)
        try: obj = Attendance.objects.get(employee=employee, date=timezone.localdate())
        except Attendance.DoesNotExist: return Response({"detail": "Clock in first."}, status=400)
        if obj.clock_out: return Response({"detail": "Already clocked out."}, status=400)
        obj.clock_out = timezone.now()
        if obj.clock_in and obj.clock_out <= obj.clock_in:
            return Response({"detail": "Clock-out must be later than clock-in."}, status=400)
        obj.save(update_fields=["clock_out"])
        return Response({"message": "Clock-out successful", "clock_out": obj.clock_out})
    @action(detail=False, methods=["get"])
    def my_history(self, request):
        employee = getattr(request.user, "employee", None)
        if not employee: return Response({"detail": "Employee profile required."}, status=403)
        qs = self.get_queryset().filter(employee=employee)
        return Response(self.get_serializer(qs, many=True).data)
    @action(detail=False, methods=["get"])
    def summary(self, request):
        qs = self.get_queryset()
        return Response({"total_records": qs.count(), "present": qs.filter(status="PRESENT").count(),
                         "late": qs.filter(status="LATE").count(), "absent": qs.filter(status="ABSENT").count()})

class LeaveViewSet(viewsets.ModelViewSet):
    serializer_class = LeaveSerializer
    queryset = LeaveRequest.objects.select_related("employee", "employee__department").all()
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["status", "leave_type", "employee", "employee__department"]
    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if is_hr(user): return qs
        if user.role == "MANAGER": return qs.filter(employee__department__manager__user=user)
        return qs.filter(employee__user=user)
    def create(self, request, *args, **kwargs):
        employee = getattr(request.user, "employee", None)
        if not employee or employee.employment_status != "ACTIVE":
            return Response({"detail": "Active employee profile required."}, status=403)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(employee=employee)
        return Response(serializer.data, status=201)
    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._review(request, "APPROVED")
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._review(request, "REJECTED")
    def _review(self, request, decision):
        obj = self.get_object()
        if not (is_hr(request.user) or (request.user.role == "MANAGER" and obj.employee.department.manager and obj.employee.department.manager.user_id == request.user.id)):
            return Response({"detail": "You cannot review this request."}, status=403)
        if obj.employee.user_id == request.user.id:
            return Response({"detail": "You cannot approve or reject your own request."}, status=403)
        if obj.status != "PENDING":
            return Response({"detail": "Only pending requests can be reviewed."}, status=400)
        if decision == "APPROVED":
            overlap = LeaveRequest.objects.filter(employee=obj.employee, status="APPROVED", start_date__lte=obj.end_date, end_date__gte=obj.start_date).exclude(pk=obj.pk).exists()
            if overlap: return Response({"detail": "This leave overlaps an already approved leave."}, status=400)
        obj.status = decision
        obj.reviewed_by = request.user
        obj.review_comment = request.data.get("review_comment", "")
        obj.date_reviewed = timezone.now()
        with transaction.atomic(): obj.save()
        return Response({"status": obj.status, "review_comment": obj.review_comment})
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        obj = self.get_object()
        if obj.employee.user_id != request.user.id or obj.status != "PENDING":
            return Response({"detail": "Only your pending requests can be cancelled."}, status=403)
        obj.status = "CANCELLED"; obj.save(update_fields=["status"])
        return Response({"status": obj.status})

class PayrollViewSet(viewsets.ModelViewSet):
    serializer_class = PayrollSerializer
    queryset = Payroll.objects.select_related("employee", "employee__user").all()
    http_method_names = ["get", "post", "patch", "head", "options"]
    filterset_fields = ["month", "year", "employee", "payment_status"]
    def get_queryset(self):
        qs = super().get_queryset()
        if is_hr(self.request.user): return qs
        employee = getattr(self.request.user, "employee", None)
        return qs.filter(employee=employee) if employee else qs.none()
    def get_permissions(self):
        if self.action in ["create", "partial_update", "mark_paid"]: return [IsHR()]
        return [IsAuthenticated()]
    def perform_create(self, serializer):
        employee = serializer.validated_data["employee"]
        serializer.save(basic_salary=employee.basic_salary)
    def partial_update(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.payment_status == "PAID":
            return Response({"detail": "Paid payroll cannot be changed."}, status=400)
        allowed = {"allowances", "deductions"}
        if set(request.data.keys()) - allowed:
            return Response({"detail": "Only allowances and deductions can be edited."}, status=400)
        return super().partial_update(request, *args, **kwargs)
    @action(detail=True, methods=["post"])
    def mark_paid(self, request, pk=None):
        obj = self.get_object()
        if obj.payment_status == "PAID": return Response({"detail": "Already paid."}, status=400)
        obj.payment_status = "PAID"; obj.payment_date = timezone.now()
        obj.save(update_fields=["payment_status", "payment_date"])
        return Response({"payment_status": obj.payment_status, "payment_date": obj.payment_date})
    @action(detail=False, methods=["get"])
    def my_history(self, request):
        employee = getattr(request.user, "employee", None)
        if not employee: return Response({"detail": "Employee profile required."}, status=403)
        return Response(self.get_serializer(self.get_queryset().filter(employee=employee), many=True).data)

class DashboardView(APIView):
    permission_classes = [IsHR]
    def get(self, request):
        today = timezone.localdate()
        month = int(request.query_params.get("month", today.month))
        year = int(request.query_params.get("year", today.year))
        departments = Department.objects.annotate(employee_count=Count("employees"))
        return Response({
            "total_employees": Employee.objects.count(),
            "active_employees": Employee.objects.filter(employment_status="ACTIVE").count(),
            "inactive_employees": Employee.objects.filter(employment_status="INACTIVE").count(),
            "total_departments": Department.objects.count(),
            "employees_per_department": [{"department": d.name, "count": d.employee_count} for d in departments],
            "pending_leave_requests": LeaveRequest.objects.filter(status="PENDING").count(),
            "approved_leave_requests": LeaveRequest.objects.filter(status="APPROVED").count(),
            "employees_present_today": Attendance.objects.filter(date=today, status__in=["PRESENT", "LATE"]).values("employee").distinct().count(),
            "employees_absent_today": Attendance.objects.filter(date=today, status="ABSENT").values("employee").distinct().count(),
            "payroll_total_for_month": str(Payroll.objects.filter(month=month, year=year).aggregate(total=Sum("net_salary"))["total"] or Decimal("0.00")),
            "month": month, "year": year,
        })
