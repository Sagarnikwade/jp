
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.job_sources.views import JobSourceViewSet
from apps.job_sources.sync_views import (
    SyncSingleSourceView,
    SyncAllSourcesView,
)

router = DefaultRouter()
router.register("list", JobSourceViewSet, basename="job-source")

urlpatterns = [
    path("sync/all/", SyncAllSourcesView.as_view(), name="sync-all"),
    path(
        "sync/<int:source_id>/",
        SyncSingleSourceView.as_view(),
        name="sync-single",
    ),
    path("", include(router.urls)),
]
