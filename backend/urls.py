from django.urls import path, include

# Single source of truth for API routes lives in api/urls.py
urlpatterns = [
    path("api/", include("api.urls")),
]
