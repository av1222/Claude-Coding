from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Sheets sync can rewrite live inventory data — restrict it to the Owner
    role rather than any Accountant/Warehouse permission grant."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_superuser or user.groups.filter(name="Owner").exists()))
