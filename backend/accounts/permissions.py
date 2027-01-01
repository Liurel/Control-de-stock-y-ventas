from rest_framework.permissions import SAFE_METHODS, IsAuthenticated

from accounts.models import User


def is_owner(request):
    return request.user.role == User.Role.OWNER


class IsOwner(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and is_owner(request)


class IsOwnerOrReadOnly(IsAuthenticated):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return super().has_permission(request, view)
        return IsOwner().has_permission(request, view)
