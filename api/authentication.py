"""Custom authentication backend that integrates MongoEngine User with SimpleJWT.

Defined in a separate module to avoid importing heavy SimpleJWT/serializer code at
settings import time.
"""
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed


class CustomJWTAuthentication(JWTAuthentication):
    """Validate SimpleJWT tokens and resolve `request.user` from MongoEngine by user_id claim."""

    def get_user(self, validated_token):
        # Extract our custom claim set during login/signup
        user_id = validated_token.get("user_id")
        if not user_id:
            raise AuthenticationFailed("Token missing user_id", code="token_no_user_id")

        try:
            from .models import User as MEUser

            user = MEUser.objects.get(id=str(user_id))
        except Exception:
            raise AuthenticationFailed("User not found", code="user_not_found")
        return user
