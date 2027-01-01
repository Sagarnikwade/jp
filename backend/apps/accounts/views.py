
from django.contrib.auth import login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import LoginSerializer, UserProfileSerializer


# ==========================================
# LOGIN API
# ==========================================

@method_decorator(ensure_csrf_cookie, name="dispatch")
class LoginView(APIView):

    permission_classes = [permissions.AllowAny]

    def post(self, request):

        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        login(request, user)

        return Response(
            {
                "message": "Login successful.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                },
            },
            status=status.HTTP_200_OK,
        )


# ==========================================
# LOGOUT API
# ==========================================

class LogoutView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):

        logout(request)

        return Response(
            {
                "message": "Logout successful.",
            },
            status=status.HTTP_200_OK,
        )


# ==========================================
# CURRENT USER API
# ==========================================

class CurrentUserView(APIView):

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):

        profile = getattr(request.user, "profile", None)

        user_data = {
            "id": request.user.id,
            "username": request.user.username,
            "email": request.user.email,
            "profile": None,
        }

        if profile is not None:
            user_data["profile"] = UserProfileSerializer(
                profile
            ).data

        return Response(
            user_data,
            status=status.HTTP_200_OK,
        )
