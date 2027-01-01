
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.analytics.views import DashboardView
from apps.analytics.alert_views import JobAlertViewSet
from apps.analytics.match_views import JobAlertMatchViewSet


router = DefaultRouter()

router.register(
    "alerts",
    JobAlertViewSet,
    basename="job-alert",
)

router.register(
    "matches",
    JobAlertMatchViewSet,
    basename="job-alert-match",
)


urlpatterns = [
    path(
        "dashboard/",
        DashboardView.as_view(),
        name="dashboard",
    ),
    path("", include(router.urls)),
]
