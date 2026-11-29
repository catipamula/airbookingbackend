from rest_framework import permissions


class IsAdminUser(permissions.BasePermission):
    """Allow only admin/staff access."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class IsApprovedUser(permissions.BasePermission):
    """Allow approved users and staff/admins."""
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.approval_status == 'Approved' or request.user.is_staff)
        )


class IsAdminOrReadOnly(permissions.BasePermission):
    """Allow read-only access to anyone, write access only to admins."""
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
