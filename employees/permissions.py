from rest_framework.permissions import BasePermission
from django.contrib.auth.models import Group


class IsHROrManager(BasePermission):
    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        return (
            user.groups.filter(name="HR").exists()
            or user.groups.filter(name="MANAGER").exists()
        )