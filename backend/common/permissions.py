"""Helpers for RBAC permission checks.

The actual matrix lives in the database (Role <-> Permission). These helpers
are the single place where the application asks "is this user allowed?".
"""
from rest_framework.permissions import BasePermission


def user_has_perm(user, codename: str) -> bool:
    if not user or not user.is_authenticated or not user.is_active:
        return False
    # Modeldagi yagona mantiq (superuser, JIT, rol) - bitta manba
    if hasattr(user, "has_perm_code"):
        return user.has_perm_code(codename)
    if user.is_superuser:
        return True
    role = getattr(user, "role", None)
    if role is None:
        return False
    return role.permissions.filter(codename=codename).exists()


def user_has_any_perm(user, codenames) -> bool:
    return any(user_has_perm(user, c) for c in codenames)


class HasPerm(BasePermission):
    """Permission class that reads ``required_perm`` (or ``required_perm_map``)."""

    def has_permission(self, request, view):
        perm_map = getattr(view, "required_perm_map", {})
        method = request.method.upper()
        codename = perm_map.get(method) or getattr(view, "required_perm", None)
        if not codename:
            return False  # deny by default
        return user_has_perm(request.user, codename)


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superuser or getattr(request.user, "base_role", None) == "admin")
        )
