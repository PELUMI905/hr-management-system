from rest_framework.permissions import BasePermission, SAFE_METHODS

def is_hr(user):
    return user.is_authenticated and (user.is_superuser or user.role in ["ADMIN", "HR"])

class IsHR(BasePermission):
    def has_permission(self, request, view):
        return is_hr(request.user)

class IsHROrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.method in SAFE_METHODS or is_hr(request.user)))

class IsManagerOrHR(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (is_hr(request.user) or request.user.role == "MANAGER"))
