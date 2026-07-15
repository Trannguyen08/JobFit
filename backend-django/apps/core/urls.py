from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SessionViewSet, JobSourceViewSet

router = DefaultRouter()
router.register("sessions", SessionViewSet, basename="session")
router.register("job-sources", JobSourceViewSet, basename="job-source")

urlpatterns = [
    path("", include(router.urls)),
]
