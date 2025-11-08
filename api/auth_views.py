# api/auth_views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.contrib.auth.hashers import make_password, check_password
from datetime import datetime, timedelta
from django.conf import settings
from .models import User
from .serializers import UserSerializer
from rest_framework_simplejwt.tokens import RefreshToken

class SignupAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data.get("email")
            if User.objects(email=email).first():
                return Response({"error": "Email already registered"}, status=status.HTTP_400_BAD_REQUEST)

            password = serializer.validated_data.pop("password")
            user = User(**serializer.validated_data)
            user.password_hash = make_password(password)
            user.save()

            # Issue SimpleJWT tokens and add custom claim
            refresh = RefreshToken.for_user(user)
            refresh["user_id"] = str(user.id)
            refresh["email"] = user.email
            access = refresh.access_token
            access["user_id"] = str(user.id)
            access["email"] = user.email

            return Response({
                "user": UserSerializer(user).data,
                "access": str(access),
                "refresh": str(refresh),
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response({"error": "Email and password required"}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects(email=email).first()
        if not user or not user.check_password(password):
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        # Issue SimpleJWT tokens and add custom claim
        refresh = RefreshToken.for_user(user)
        refresh["user_id"] = str(user.id)
        refresh["email"] = user.email
        access = refresh.access_token
        access["user_id"] = str(user.id)
        access["email"] = user.email

        return Response({
            "user": UserSerializer(user).data,
            "access": str(access),
            "refresh": str(refresh),
        }, status=status.HTTP_200_OK)


class RefreshAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token_str = request.data.get("refresh")
        if not token_str:
            return Response({"detail": "Refresh token required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            refresh = RefreshToken(token_str)
            access = refresh.access_token
        except Exception:
            return Response({"detail": "Refresh token invalid"}, status=status.HTTP_401_UNAUTHORIZED)
        return Response({"access": str(access)}, status=status.HTTP_200_OK)
