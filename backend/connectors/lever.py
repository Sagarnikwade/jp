
from .base import BaseJobConnector
from .exceptions import (
    ConnectorConfigurationError,
    ConnectorResponseError,
)
from .registry import ConnectorRegistry


@ConnectorRegistry.register
class LeverConnector(BaseJobConnector):

    CONNECTOR_NAME = "Lever"
    SOURCE_TYPE = "lever"

    BASE_URL = "https://api.lever.co/v0/postings"

    def fetch_jobs(self):
        site_slug = self.job_source.board_token

        if not site_slug:
            raise ConnectorConfigurationError(
                "Lever site slug is required in board_token."
            )

        url = f"{self.BASE_URL}/{site_slug}"

        response = self.get_json(
            url,
            params={"mode": "json"},
        )

        if not isinstance(response, list):
            raise ConnectorResponseError(
                "Invalid Lever API response."
            )

        normalized_jobs = []

        for job in response:
            if not isinstance(job, dict):
                continue

            normalized = self.normalize_job(job)

            if normalized:
                normalized_jobs.append(normalized)

        return normalized_jobs

    def normalize_job(self, job):
        job_id = job.get("id")
        title = job.get("text")

        if not job_id or not title:
            return None

        categories = job.get("categories") or {}
        workplace_type = (
            job.get("workplaceType") or ""
        ).lower()

        if workplace_type == "remote":
            work_mode = "remote"
        elif workplace_type == "hybrid":
            work_mode = "hybrid"
        elif workplace_type == "on-site":
            work_mode = "onsite"
        else:
            work_mode = "unknown"

        commitment = (
            categories.get("commitment") or ""
        ).lower()

        if "intern" in commitment:
            employment_type = "internship"
        elif "contract" in commitment:
            employment_type = "contract"
        elif "part" in commitment:
            employment_type = "part_time"
        elif "full" in commitment:
            employment_type = "full_time"
        else:
            employment_type = "unknown"

        application_url = (
            job.get("applyUrl")
            or job.get("hostedUrl")
            or ""
        )

        description = (
            job.get("descriptionPlain")
            or job.get("description")
            or ""
        )

        return {
            "external_job_id": str(job_id),
            "title": title.strip(),
            "description": description,
            "requirements": "",
            "responsibilities": "",
            "category": (
                categories.get("department")
                or categories.get("team")
                or ""
            ),
            "experience_min": None,
            "experience_max": None,
            "skills": job.get("tags") or [],
            "location": categories.get("location") or "",
            "city": "",
            "state": "",
            "country": job.get("country") or "",
            "work_mode": work_mode,
            "employment_type": employment_type,
            "salary_min": None,
            "salary_max": None,
            "salary_currency": "INR",
            "salary_period": "unknown",
            "application_url": application_url,
            "source_url": job.get("hostedUrl") or application_url,
            "posted_at": None,
            "expires_at": None,
            "is_active": True,
            "raw_data": job,
        }
