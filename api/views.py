from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import User, Team, Task, Activity
from .serializers import (
    UserSerializer, TeamSerializer, TaskSerializer, ActivitySerializer,
    InvitationSerializer, CommentSerializer,
)
from .models import Invitation
from rest_framework.permissions import IsAuthenticated
from .permissions import IsAdminUser
from mongoengine.queryset.visitor import Q
import datetime

class TaskCommentAPIView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, task_id):
        # Only team members can comment
        try:
            task = Task.objects.get(id=task_id)
        except Task.DoesNotExist:
            return Response({"error": "Task not found"}, status=status.HTTP_404_NOT_FOUND)
        team = task.team
        user_id = str(request.user.id)
        is_member = str(team.created_by.id) == user_id or any(str(m.id) == user_id for m in team.members)
        if not is_member:
            return Response({"detail": "You must be a team member to comment"}, status=status.HTTP_403_FORBIDDEN)
        comment_text = request.data.get("comment")
        if not comment_text:
            return Response({"error": "Comment text required"}, status=status.HTTP_400_BAD_REQUEST)
        from .models import Comment
        new_comment = Comment(
            commenter=request.user,
            comment=comment_text,
            timestamp=datetime.datetime.utcnow()
        )
        task.comments.append(new_comment)
        task.save()
        return Response(CommentSerializer().to_representation(new_comment), status=status.HTTP_201_CREATED)
    

# ----------------- User APIs -----------------
class UserListCreateAPIView(APIView):
    def get(self, request):
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserRetrieveUpdateDeleteAPIView(APIView):
    def get_object(self, pk):
        try:
            return User.objects.get(id=pk)
        except User.DoesNotExist:
            return None

    def get(self, request, pk):
        user = self.get_object(pk)
        if not user:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = UserSerializer(user)
        return Response(serializer.data)

    def put(self, request, pk):
        user = self.get_object(pk)
        if not user:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = UserSerializer(user, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(UserSerializer(user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        user = self.get_object(pk)
        if not user:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ----------------- Team APIs -----------------
class TeamListCreateAPIView(APIView):
    # GET: any authenticated user can list teams
    # POST: only Admin users can create teams
    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated as _IsAuthenticated
        if getattr(self, 'request', None) and self.request.method == 'POST':
            return [_IsAuthenticated(), IsAdminUser()]
        return [_IsAuthenticated()]

    def get(self, request):
        # query params supported:
        # - created_by=<user_id>
        # - member=<user_id>
        # - mine=1 -> teams where request.user is creator or member
        created_by = request.query_params.get("created_by")
        member = request.query_params.get("member")
        mine = request.query_params.get("mine")

        qs = Team.objects
        if created_by:
            qs = qs.filter(created_by=created_by)
        elif member:
            qs = qs.filter(members=member)
        elif mine and getattr(request, "user", None):
            user_id = getattr(request.user, "id", None)
            from mongoengine.queryset.visitor import Q

            if user_id is not None:
                qs = qs.filter(Q(created_by=user_id) | Q(members=user_id))
            else:
                qs = qs.none()
        else:
            qs = qs.all()

        serializer = TeamSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = TeamSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            team = serializer.save()
            return Response(TeamSerializer(team).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TeamRetrieveUpdateDeleteAPIView(APIView):
    def get_object(self, pk):
        try:
            return Team.objects.get(id=pk)
        except Team.DoesNotExist:
            return None

    def get(self, request, pk):
        team = self.get_object(pk)
        if not team:
            return Response({"error": "Team not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = TeamSerializer(team)
        return Response(serializer.data)

    def put(self, request, pk):
        team = self.get_object(pk)
        if not team:
            return Response({"error": "Team not found"}, status=status.HTTP_404_NOT_FOUND)
        serializer = TeamSerializer(team, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(TeamSerializer(team).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        team = self.get_object(pk)
        if not team:
            return Response({"error": "Team not found"}, status=status.HTTP_404_NOT_FOUND)
        team.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ----------------- Task APIs -----------------
class TaskListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Only return tasks from teams where the user is a member
        user_id = str(request.user.id)
        team_id = request.query_params.get("team")
        status_filter = request.query_params.get("status")
        
        # Find all teams where user is a member or creator
        user_teams = Team.objects.filter(
            Q(created_by=request.user) | Q(members=request.user)
        )
        
        # If team_id is provided, filter to that team only if user is a member
        if team_id:
            user_teams = user_teams.filter(id=team_id)
        
        # Get all tasks belonging to those teams
        tasks = Task.objects.filter(team__in=user_teams)
        
        # Filter by status if provided
        if status_filter:
            tasks = tasks.filter(status=status_filter)
        
        serializer = TaskSerializer(tasks, many=True)
        return Response(serializer.data)

    def post(self, request):
        # Only admins can create tasks
        if getattr(request.user, "role", None) != "Admin":
            return Response({"detail": "Only admins can create tasks"}, status=status.HTTP_403_FORBIDDEN)
        serializer = TaskSerializer(data=request.data)
        if serializer.is_valid():
            team_id = request.data.get("team")
            try:
                team = Team.objects.get(id=team_id)
                user_id = str(request.user.id)
                # Check if user is team member or creator
                is_member = str(team.created_by.id) == user_id or any(
                    str(m.id) == user_id for m in team.members
                )
                if not is_member:
                    return Response(
                        {"detail": "You must be a team member to create tasks"},
                        status=status.HTTP_403_FORBIDDEN
                    )
            except Team.DoesNotExist:
                return Response(
                    {"team": "Invalid team ID"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            task = serializer.save()
            # Log activity: admin created the task
            from .models import Activity
            Activity(
                actor=request.user,
                verb="created",
                object_type="Task",
                object_id=str(task.id),
                message=f"Admin {request.user.name} created task '{task.title}'",
                team=team
            ).save()
            return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TaskRetrieveUpdateDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk):
        try:
            return Task.objects.get(id=pk)
        except Task.DoesNotExist:
            return None

    def get(self, request, pk):
        task = self.get_object(pk)
        if not task:
            return Response({"error": "Task not found"}, status=status.HTTP_404_NOT_FOUND)
        # Check if user is a member of the task's team
        from .permissions import IsTeamMember
        permission = IsTeamMember()
        if not permission.has_object_permission(request, self, task):
            return Response(
                {"detail": "You must be a team member to view this task"},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = TaskSerializer(task)
        return Response(serializer.data)

    def put(self, request, pk):
        task = self.get_object(pk)
        if not task:
            return Response({"error": "Task not found"}, status=status.HTTP_404_NOT_FOUND)
        # Allow any team member to update any task
        from .permissions import IsTeamMember
        permission = IsTeamMember()
        if not permission.has_object_permission(request, self, task):
            return Response(
                {"detail": "You must be a team member to modify this task"},
                status=status.HTTP_403_FORBIDDEN
            )
        old_status = task.status
        serializer = TaskSerializer(task, data=request.data)
        if serializer.is_valid():
            serializer.save()
            # Log activity if status changed
            new_status = serializer.validated_data.get("status", old_status)
            if new_status != old_status:
                from .models import Activity
                Activity(
                    actor=request.user,
                    verb="updated",
                    object_type="Task",
                    object_id=str(task.id),
                    message=f"{request.user.name} changed status of '{task.title}' to {new_status}",
                    team=task.team
                ).save()
            return Response(TaskSerializer(task).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    def delete(self, request, pk):
        task = self.get_object(pk)
        if not task:
            return Response({"error": "Task not found"}, status=status.HTTP_404_NOT_FOUND)
        
        # Check if user is a member of the task's team
        from .permissions import IsTeamMember
        permission = IsTeamMember()
        if not permission.has_object_permission(request, self, task):
            return Response(
                {"detail": "You must be a team member to delete this task"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        task.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

# ----------------- Team Activity Timeline API -----------------
class TeamActivityTimelineAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, team_id):
        # Only team members can view timeline
        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist:
            return Response({"error": "Team not found"}, status=status.HTTP_404_NOT_FOUND)
        user_id = str(request.user.id)
        is_member = str(team.created_by.id) == user_id or any(str(m.id) == user_id for m in team.members)
        if not is_member:
            return Response({"detail": "You must be a team member to view the timeline"}, status=status.HTTP_403_FORBIDDEN)
        activities = Activity.objects.filter(team=team).order_by("-timestamp")
        serializer = ActivitySerializer(activities, many=True)
        return Response(serializer.data)


# ----------------- Activity APIs -----------------
class ActivityListCreateAPIView(APIView):
    def get(self, request):
        activities = Activity.objects.all()
        serializer = ActivitySerializer(activities, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ActivitySerializer(data=request.data)
        if serializer.is_valid():
            activity = serializer.save()
            return Response(ActivitySerializer(activity).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class InvitationListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # return invitations for current user (by email) or created by user
        email = request.user.email
        user_id = getattr(request.user, "id", None)
        # build a safe query: match invitee_email OR inviter by id
        from mongoengine.queryset.visitor import Q

        if user_id is not None:
            invs = Invitation.objects.filter(Q(invitee_email=email) | Q(inviter=user_id))
        else:
            invs = Invitation.objects.filter(invitee_email=email)
        serializer = InvitationSerializer(invs, many=True)
        return Response(serializer.data)

    def post(self, request):
        # Only admins may send invites
        if getattr(request.user, "role", None) != "Admin":
            return Response({"detail": "Only admins may invite"}, status=status.HTTP_403_FORBIDDEN)
        serializer = InvitationSerializer(data=request.data, context={"request": request})
        if serializer.is_valid():
            inv = serializer.save()
            return Response(InvitationSerializer(inv).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class InvitationRespondAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        action = request.data.get("action")
        if action not in ("accept", "reject"):
            return Response({"detail": "action must be 'accept' or 'reject'"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            inv = Invitation.objects.get(id=pk)
        except Exception:
            return Response({"detail": "Invitation not found"}, status=status.HTTP_404_NOT_FOUND)
        # only the invitee (by email) may respond
        if request.user.email != inv.invitee_email:
            return Response({"detail": "Only invitee may respond"}, status=status.HTTP_403_FORBIDDEN)
        if action == "accept":
            inv.status = "Accepted"
            # attach user to team members
            try:
                team = inv.team
                if request.user not in team.members:
                    team.members.append(request.user)
                    team.save()
            except Exception:
                pass
        else:
            inv.status = "Rejected"
        inv.invitee = request.user
        inv.save()
        return Response(InvitationSerializer(inv).data)
