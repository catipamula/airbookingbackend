from rest_framework import permissions

class IsAdminUser(permissions.BasePermission):
    """Allow only admin/superuser access."""
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_staff


class IsApprovedUser(permissions.BasePermission):
    """Allow only approved users."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.approval_status == 'Approved'
