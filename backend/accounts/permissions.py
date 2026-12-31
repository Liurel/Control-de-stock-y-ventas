from rest_framework.permissions import IsAuthenticated

from accounts.models import User


class IsOwner(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == User.Role.OWNER
