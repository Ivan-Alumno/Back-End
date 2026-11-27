from rest_framework.permissions import BasePermission

from MascotasAPP.permissions import is_site_admin


def user_can_manage_api(user):
    return user.is_authenticated and (user.is_staff or is_site_admin(user))


class IsAPIAdmin(BasePermission):
    def has_permission(self, request, view):
        return user_can_manage_api(request.user)
