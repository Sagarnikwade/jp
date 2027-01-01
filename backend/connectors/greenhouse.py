
from bs4 import BeautifulSoup

from .base import BaseJobConnector
from .exceptions import (
    ConnectorConfigurationError,
    ConnectorResponseError,
)
from .registry import ConnectorRegistry


@ConnectorRegistry.register
class GreenhouseConnector(BaseJobConnector):

    CONNECTOR_NAME = "Greenhouse"
    SOURCE_TYPE = "greenhouse"

    BASE_URL = "https://boards-api.greenhouse.io/v1/boards"

    def fetch_jobs(self):
        board_token = self.job_source.board_token

        if not board_token:
            raise ConnectorConfigurationError(
                "Greenhouse board_token is required."
            )

        url = f"{self.BASE_URL}/{board_token}/jobs"

        response = self.get_json(
            url,
            params={"content": "true"},
        )

        if not isinstance(response, dict):
            raise ConnectorResponseError(
                "Invalid Greenhouse API response."
            )

        jobs = response.get("jobs")

        if not isinstance(jobs, list):
            raise ConnectorResponseError(
                "Greenhouse response does not contain a valid jobs list."
            )

        normalized_jobs = []

        for job in jobs:
            if not isinstance(job, dict):
                continue

            normalized = self.normalize_job(job)

            if normalized:
                normalized_jobs.append(normalized)

        return normalized_jobs

    def normalize_job(self, job):
        job_id = job.get("id")
        title = job.get("title")

        if not job_id or not title:
            return None

        location_data = job.get("location") or {}
        location = location_data.get("name", "")

        description_html = job.get("content", "")
        description = BeautifulSoup(
            description_html,
            "html.parser",
        ).get_text(separator="\n", strip=True)

        departments = job.get("departments") or []
        department_names = [
            item.get("name", "")
            for item in departments
            if isinstance(item, dict) and item.get("name")
        ]

        offices = job.get("offices") or []
        office_names = [
            item.get("location") or item.get("name", "")
            for item in offices
            if isinstance(item, dict)
        ]

        application_url = job.get("absolute_url", "")

        return {
            "external_job_id": str(job_id),
            "title": title.strip(),
            "description": description,
            "requirements": "",
            "responsibilities": "",
            "category": ", ".join(department_names),
            "experience_min": None,
            "experience_max": None,
            "skills": [],
            "location": location,
            "city": "",
            "state": "",
            "country": "",
            "work_mode": "unknown",
            "employment_type": "unknown",
            "salary_min": None,
            "salary_max": None,
            "salary_currency": "INR",
            "salary_period": "unknown",
            "application_url": application_url,
            "source_url": application_url,
            "posted_at": job.get("updated_at"),
            "expires_at": None,
            "is_active": True,
            "raw_data": {
                **job,
                "office_locations": office_names,
            },
        }
