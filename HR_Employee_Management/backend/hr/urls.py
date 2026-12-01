from rest_framework.routers import DefaultRouter
from .views import DepartmentViewSet, EmployeeViewSet, AttendanceViewSet, LeaveViewSet, PayrollViewSet
router = DefaultRouter()
router.register("departments", DepartmentViewSet)
router.register("employees", EmployeeViewSet)
router.register("attendance", AttendanceViewSet)
router.register("leaves", LeaveViewSet)
router.register("payroll", PayrollViewSet)
urlpatterns = router.urls
