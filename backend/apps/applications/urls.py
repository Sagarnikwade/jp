
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.applications.views import JobApplicationViewSet
from apps.applications.saved_views import SavedJobViewSet


router = DefaultRouter()

router.register(
    "saved",
    SavedJobViewSet,
    basename="saved-job",
)

router.register(
    "tracking",
    JobApplicationViewSet,
    basename="job-application",
)


urlpatterns = [
    path("", include(router.urls)),
]
