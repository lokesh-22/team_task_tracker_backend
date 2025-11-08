# api/urls.py
from django.urls import path
from .views import (
    UserListCreateAPIView, UserRetrieveUpdateDeleteAPIView,
    TeamListCreateAPIView, TeamRetrieveUpdateDeleteAPIView,
    TaskListCreateAPIView, TaskRetrieveUpdateDeleteAPIView,
    ActivityListCreateAPIView, TeamActivityTimelineAPIView,
    TaskCommentAPIView
)
from .auth_views import LoginAPIView, SignupAPIView, RefreshAPIView
from .views import InvitationListCreateAPIView, InvitationRespondAPIView

urlpatterns = [
    # Auth
    path("login/", LoginAPIView.as_view(), name="login"),
    path("signup/", SignupAPIView.as_view(), name="signup"),
    path("token/refresh/", RefreshAPIView.as_view(), name="token_refresh"),


    # User endpoints
    path("users/", UserListCreateAPIView.as_view(), name="user-list-create"),
    path("users/<str:pk>/", UserRetrieveUpdateDeleteAPIView.as_view(), name="user-detail"),

    # Team endpoints
    path("teams/", TeamListCreateAPIView.as_view(), name="team-list-create"),
    path("teams/<str:pk>/", TeamRetrieveUpdateDeleteAPIView.as_view(), name="team-detail"),

    # Task endpoints
    path("tasks/", TaskListCreateAPIView.as_view(), name="task-list-create"),
    path("tasks/<str:pk>/", TaskRetrieveUpdateDeleteAPIView.as_view(), name="task-detail"),

    # Task comments
    path("tasks/<str:task_id>/comments/", TaskCommentAPIView.as_view(), name="task-add-comment"),

    # Activity endpoints
    path("activities/", ActivityListCreateAPIView.as_view(), name="activity-list-create"),
    # Team activity timeline
    path("teams/<str:team_id>/timeline/", TeamActivityTimelineAPIView.as_view(), name="team-activity-timeline"),
    # Invitations
    path("invitations/", InvitationListCreateAPIView.as_view(), name="invitation-list-create"),
    path("invitations/<str:pk>/respond/", InvitationRespondAPIView.as_view(), name="invitation-respond"),
]
