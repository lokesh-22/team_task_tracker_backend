
from rest_framework import serializers
from django.contrib.auth.hashers import make_password
from .models import User, Team, Task, Activity, Invitation
import datetime

# ----------------- Comment Serializer -----------------
class CommentSerializer(serializers.Serializer):
    commenter = serializers.CharField(read_only=True)
    comment = serializers.CharField(required=True)
    timestamp = serializers.DateTimeField(read_only=True)

    def to_representation(self, instance):
        return {
            "commenter": str(instance.commenter.id) if instance.commenter else None,
            "commenter_name": instance.commenter.name if instance.commenter else None,
            "comment": instance.comment,
            "timestamp": instance.timestamp.isoformat() if instance.timestamp else None,
        }

# ----------------- User Serializer -----------------
class UserSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    role = serializers.CharField(default="Member")

    def create(self, validated_data):
        pwd = validated_data.pop("password")
        validated_data["password_hash"] = make_password(pwd)
        user = User(**validated_data)
        user.save()
        return user

    def to_representation(self, instance):
        return {
            "id": str(instance.id),
            "name": instance.name,
            "email": instance.email,
            "role": instance.role,
            "created_at": instance.created_at.isoformat() if instance.created_at else None,
        }

# ----------------- Team Serializer -----------------
class TeamSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    name = serializers.CharField(required=True)
    description = serializers.CharField(required=False, allow_blank=True)
    created_by = serializers.CharField(read_only=True)
    members = serializers.ListField(child=serializers.CharField(), required=False)
    created_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        # Build Team document from validated_data. Use request.user as created_by when available.
        members_data = validated_data.pop("members", [])
        # Try to get request user from context (set by the view)
        request = self.context.get("request") if hasattr(self, "context") else None
        created_by = getattr(request, "user", None) if request is not None else None

        # Create team
        team = Team(**validated_data)
        if created_by is not None:
            team.created_by = created_by
            # add creator to members
            try:
                team.members.append(created_by)
            except Exception:
                pass

        # add other members by id (if provided)
        for m in members_data:
            try:
                member = User.objects.get(id=m)
                if member not in team.members:
                    team.members.append(member)
            except Exception:
                # ignore invalid member ids
                continue

        team.save()
        return team

    def to_representation(self, instance):
        # Return JSON-friendly representation with id strings for references
        return {
            "id": str(instance.id),
            "name": instance.name,
            "description": instance.description,
            "created_by": str(instance.created_by.id) if getattr(instance, "created_by", None) else None,
            "members": [str(m.id) for m in instance.members] if getattr(instance, "members", None) else [],
            "created_at": instance.created_at.isoformat() if instance.created_at else None,
        }

# ----------------- Task Serializer -----------------
class TaskSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    title = serializers.CharField(required=True)
    description = serializers.CharField(required=False, allow_blank=True)
    assigned_to = serializers.CharField(required=False, allow_null=True)
    status = serializers.CharField(required=True)
    team = serializers.CharField(required=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        # Get team and assigned_to references
        team_id = validated_data.pop("team")
        assigned_to_id = validated_data.pop("assigned_to", None)
        
        try:
            team = Team.objects.get(id=team_id)
        except Team.DoesNotExist:
            raise serializers.ValidationError({"team": "Invalid team ID"})
        
        assigned_to_user = None
        if assigned_to_id:
            try:
                assigned_to_user = User.objects.get(id=assigned_to_id)
            except User.DoesNotExist:
                raise serializers.ValidationError({"assigned_to": "Invalid user ID"})
        
        task = Task(**validated_data)
        task.team = team
        task.assigned_to = assigned_to_user
        task.save()
        return task

    def update(self, instance, validated_data):
        # Update fields
        instance.title = validated_data.get("title", instance.title)
        instance.description = validated_data.get("description", instance.description)
        instance.status = validated_data.get("status", instance.status)
        
        # Update team if provided
        if "team" in validated_data:
            team_id = validated_data["team"]
            try:
                instance.team = Team.objects.get(id=team_id)
            except Team.DoesNotExist:
                raise serializers.ValidationError({"team": "Invalid team ID"})
        
        # Update assigned_to if provided
        if "assigned_to" in validated_data:
            assigned_to_id = validated_data["assigned_to"]
            if assigned_to_id:
                try:
                    instance.assigned_to = User.objects.get(id=assigned_to_id)
                except User.DoesNotExist:
                    raise serializers.ValidationError({"assigned_to": "Invalid user ID"})
            else:
                instance.assigned_to = None
        
        instance.updated_at = datetime.datetime.utcnow()
        instance.save()
        return instance

    def to_representation(self, instance):
        comments = getattr(instance, "comments", [])
        return {
            "id": str(instance.id),
            "title": instance.title,
            "description": instance.description,
            "assigned_to": str(instance.assigned_to.id) if instance.assigned_to else None,
            "status": instance.status,
            "team": str(instance.team.id) if instance.team else None,
            "created_at": instance.created_at.isoformat() if instance.created_at else None,
            "updated_at": instance.updated_at.isoformat() if instance.updated_at else None,
            "comments": [CommentSerializer().to_representation(c) for c in comments],
        }

# ----------------- Activity Serializer -----------------
class ActivitySerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    actor = serializers.CharField(required=True)
    verb = serializers.CharField(required=True)
    message = serializers.CharField(required=True)
    team = serializers.CharField(required=True)
    timestamp = serializers.DateTimeField(read_only=True)

    def to_representation(self, instance):
        actor = getattr(instance, "actor", None)
        team = getattr(instance, "team", None)
        return {
            "id": str(getattr(instance, "id", "")),
            "actor_id": str(actor.id) if actor else None,
            "actor_name": getattr(actor, "name", None) if actor else None,
            "actor_email": getattr(actor, "email", None) if actor else None,
            "verb": getattr(instance, "verb", None),
            "object_type": getattr(instance, "object_type", None),
            "object_id": getattr(instance, "object_id", None),
            "message": getattr(instance, "message", None),
            "team": str(team.id) if team else None,
            "timestamp": instance.timestamp.isoformat() if getattr(instance, "timestamp", None) else None,
        }


class InvitationSerializer(serializers.Serializer):
    id = serializers.CharField(read_only=True)
    inviter = serializers.CharField(read_only=True)
    invitee_email = serializers.EmailField(required=True)
    invitee = serializers.CharField(read_only=True)
    team = serializers.CharField(required=True)
    status = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)

    def create(self, validated_data):
        inviter = self.context.get("request").user
        team_id = validated_data.get("team")
        try:
            team = Team.objects.get(id=team_id)
        except Exception:
            raise serializers.ValidationError({"team": "Invalid team id"})
        invitee_email = validated_data.get("invitee_email")
        invitee = User.objects(email=invitee_email).first()
        inv = Invitation(inviter=inviter, invitee_email=invitee_email, invitee=invitee, team=team)
        inv.save()
        return inv

    def to_representation(self, instance):
        return {
            "id": str(instance.id),
            "inviter": str(instance.inviter.id) if instance.inviter else None,
            "invitee_email": instance.invitee_email,
            "invitee": str(instance.invitee.id) if instance.invitee else None,
            "team": str(instance.team.id) if instance.team else None,
            "status": instance.status,
            "created_at": instance.created_at.isoformat() if instance.created_at else None,
        }
