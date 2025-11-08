from rest_framework.permissions import BasePermission
from .models import Team

class IsAdminUser(BasePermission):
    def has_permission(self, request, view):
        return getattr(request.user, "role", None) == "Admin"

class IsTeamMember(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if isinstance(obj, Team):
            return any(str(m.id) == str(user.id) for m in obj.members) or str(obj.created_by.id) == str(user.id)
        # for Task -> check obj.team
        try:
            team = obj.team
            return any(str(m.id) == str(user.id) for m in team.members) or str(team.created_by.id) == str(user.id)
        except Exception:
            return False
