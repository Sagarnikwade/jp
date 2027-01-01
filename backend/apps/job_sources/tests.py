from datetime import timedelta
from unittest.mock import Mock, patch

from django.test import TestCase
from django.utils import timezone

from apps.companies.models import Company
from apps.job_sources.models import JobSource, JobSyncHistory
from apps.job_sources.services import JobCollectionService


class IncompleteCollectionTests(TestCase):
	def setUp(self):
		company = Company.objects.create(name="Test Company")
		self.job_source = JobSource.objects.create(
			company=company,
			source_type=JobSource.SourceType.GREENHOUSE,
			source_name="Test board",
			source_url="https://boards.greenhouse.io/test",
			board_token="test",
		)

	@patch("apps.job_sources.services.JobPersistenceService.deactivate_stale_jobs")
	@patch("apps.job_sources.services.JobPersistenceService.save_jobs")
	@patch("apps.job_sources.services.ConnectorRegistry.create")
	def test_incomplete_result_keeps_stale_jobs_active(
		self,
		create_connector,
		save_jobs,
		deactivate_stale_jobs,
	):
		connector = Mock()
		connector.fetch_jobs.return_value = [{"external_job_id": "1"}]
		connector.collection_complete = False
		create_connector.return_value = connector
		save_jobs.return_value = {
			"total": 1,
			"created": 1,
			"updated": 0,
			"failed": 0,
			"errors": [],
		}

		result = JobCollectionService.sync_source(self.job_source)

		deactivate_stale_jobs.assert_not_called()
		self.assertFalse(result["success"])
		self.assertFalse(result["collection_complete"])
		self.job_source.refresh_from_db()
		self.assertEqual(self.job_source.consecutive_failures, 0)
		self.assertGreater(
			self.job_source.next_sync_at,
			timezone.now() + timedelta(hours=5),
		)

		history = JobSyncHistory.objects.get(id=result["history_id"])
		self.assertEqual(history.status, JobSyncHistory.Status.PARTIAL)
		self.assertFalse(history.details["collection_complete"])
