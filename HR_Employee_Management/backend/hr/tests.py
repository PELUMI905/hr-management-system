from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from .models import Department, Employee, Payroll, LeaveRequest

User = get_user_model()

class HRAPITests(TestCase):
    def setUp(self):
        self.hr = User.objects.create_user(username="hr", password="StrongPass123!", role="HR")
        self.employee_user = User.objects.create_user(username="worker", password="StrongPass123!", role="EMPLOYEE")
        self.department = Department.objects.create(name="Engineering")
        self.employee = Employee.objects.create(user=self.employee_user, employee_number="EMP001",
            first_name="Jane", last_name="Doe", email="jane@example.com", department=self.department,
            job_title="Developer", employment_date=date(2026, 1, 1), employment_type="FULL_TIME",
            basic_salary=Decimal("250000.00"))
    def test_employee_cannot_access_hr_dashboard(self):
        c = APIClient(); c.force_authenticate(self.employee_user)
        self.assertEqual(c.get("/api/dashboard/").status_code, 403)
    def test_employee_can_only_view_own_payroll(self):
        other_user = User.objects.create_user(username="other", password="StrongPass123!")
        other = Employee.objects.create(user=other_user, employee_number="EMP002", first_name="Other",
            last_name="Person", email="other@example.com", department=self.department, job_title="QA",
            employment_date=date(2026,1,1), employment_type="FULL_TIME", basic_salary=1000)
        Payroll.objects.create(employee=self.employee, month=11, year=2026, basic_salary=250000)
        Payroll.objects.create(employee=other, month=11, year=2026, basic_salary=1000)
        c=APIClient(); c.force_authenticate(self.employee_user)
        response=c.get("/api/payroll/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
    def test_leave_days_are_inclusive(self):
        from .serializers import LeaveSerializer
        s=LeaveSerializer(data={"leave_type":"ANNUAL","start_date":"2026-12-01","end_date":"2026-12-05","reason":"Holiday"})
        self.assertTrue(s.is_valid(), s.errors)
        self.assertEqual(s.validated_data["number_of_days"], 5)
    def test_payroll_calculation(self):
        p=Payroll.objects.create(employee=self.employee, month=11, year=2026, basic_salary=Decimal("250000"),
                                 allowances=Decimal("50000"), deductions=Decimal("20000"))
        self.assertEqual(p.gross_salary, Decimal("300000"))
        self.assertEqual(p.net_salary, Decimal("280000"))
