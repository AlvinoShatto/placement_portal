from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_admin_user(user):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return getattr(getattr(user, "profile", None), "role", None) == "admin"


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return is_admin_user(request.user)


class IsAdminOrStudentReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return is_admin_user(request.user)


class IsAdminOrReadOwnApplications(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return is_admin_user(request.user)

    def has_object_permission(self, request, view, obj):
        if is_admin_user(request.user):
            return True
        if request.method in SAFE_METHODS:
            return obj.student and obj.student.user_id == request.user.id
        return False


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return is_admin_user(request.user)
