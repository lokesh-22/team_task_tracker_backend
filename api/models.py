# api/models.py
import datetime
from mongoengine import (
    Document, EmbeddedDocument, StringField, EmailField,
    DateTimeField, ReferenceField, ListField, EmbeddedDocumentField
)

class User(Document):
    name = StringField(required=True)
    email = EmailField(required=True, unique=True)
    password_hash = StringField(required=True)
    role = StringField(choices=("Admin", "Member"), default="Member")
    created_at = DateTimeField(default=datetime.datetime.utcnow)
    def check_password(self, raw_password):
      from django.contrib.auth.hashers import check_password
      return check_password(raw_password, self.password_hash)
    @property
    def is_authenticated(self):
        """Compatibility property for Django/DRF permission checks."""
        return True

    @property
    def is_anonymous(self):
        return False

    def __str__(self):
        return self.email


class Team(Document):
    name = StringField(required=True)
    description = StringField()
    created_by = ReferenceField(User, required=True)
    members = ListField(ReferenceField(User))
    created_at = DateTimeField(default=datetime.datetime.utcnow)


class Comment(EmbeddedDocument):
    commenter = ReferenceField(User)
    comment = StringField()
    timestamp = DateTimeField(default=datetime.datetime.utcnow)

class Task(Document):
    title = StringField(required=True)
    description = StringField()
    assigned_to = ReferenceField(User, null=True)
    status = StringField(choices=("Pending", "In Progress", "Done"), default="Pending")
    team = ReferenceField(Team, required=True)
    created_at = DateTimeField(default=datetime.datetime.utcnow)
    updated_at = DateTimeField(default=datetime.datetime.utcnow)
    comments = ListField(EmbeddedDocumentField(Comment))
    

class Activity(Document):
    actor = ReferenceField(User)
    verb = StringField()
    object_type = StringField()
    object_id = StringField()
    message = StringField()
    team = ReferenceField(Team)
    timestamp = DateTimeField(default=datetime.datetime.utcnow)


class Invitation(Document):
    """Invitation for a user (by email) to join a Team.

    - inviter: User who created the invitation
    - invitee_email: target email
    - invitee: optional User reference if user exists
    - team: team invited to
    - status: Pending / Accepted / Rejected
    """
    inviter = ReferenceField(User, required=True)
    invitee_email = EmailField(required=True)
    invitee = ReferenceField(User)
    team = ReferenceField(Team, required=True)
    status = StringField(choices=("Pending", "Accepted", "Rejected"), default="Pending")
    created_at = DateTimeField(default=datetime.datetime.utcnow)
