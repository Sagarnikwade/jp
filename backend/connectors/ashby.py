
from .base import BaseJobConnector
from .exceptions import (
    ConnectorConfigurationError,
    ConnectorResponseError,
)
from .registry import ConnectorRegistry


@ConnectorRegistry.register
class AshbyConnector(BaseJobConnector):

    CONNECTOR_NAME = "Ashby"
    SOURCE_TYPE = "ashby"

    BASE_URL = "https://api.ashbyhq.com/posting-api/job-board"

    def fetch_jobs(self):
        board_name = self.job_source.board_token

        if not board_name:
            raise ConnectorConfigurationError(
                "Ashby job board name is required in board_token."
            )

        url = f"{self.BASE_URL}/{board_name}"

        response = self.get_json(
            url,
            params={"includeCompensation": "true"},
        )

        if not isinstance(response, dict):
            raise ConnectorResponseError(
                "Invalid Ashby API response."
            )

        jobs = response.get("jobs")

        if not isinstance(jobs, list):
            raise ConnectorResponseError(
                "Ashby response does not contain a valid jobs list."
            )

        normalized_jobs = []

        for job in jobs:
            if not isinstance(job, dict):
                continue

            if job.get("isListed") is False:
                continue

            normalized = self.normalize_job(job)

            if normalized:
                normalized_jobs.append(normalized)

        return normalized_jobs

    def normalize_job(self, job):
        job_id = job.get("id") or job.get("jobUrl")

        title = job.get("title")

        if not job_id or not title:
            return None

        workplace = (
            job.get("workplaceType") or ""
        ).lower()

        work_mode_mapping = {
            "remote": "remote",
            "hybrid": "hybrid",
            "onsite": "onsite",
        }

        work_mode = work_mode_mapping.get(
            workplace,
            "unknown",
        )

        employment = (
            job.get("employmentType") or ""
        ).lower()

        employment_mapping = {
            "fulltime": "full_time",
            "parttime": "part_time",
            "intern": "internship",
            "contract": "contract",
            "temporary": "temporary",
        }

        employment_type = employment_mapping.get(
            employment.replace("_", "").replace("-", ""),
            "unknown",
        )

        address = (
            (job.get("address") or {}).get("postalAddress")
            or {}
        )

        application_url = (
            job.get("applyUrl")
            or job.get("jobUrl")
            or ""
        )

        compensation = job.get("compensation") or {}

        secondary_locations = [
            item.get("location", "")
            for item in job.get("secondaryLocations", [])
            if isinstance(item, dict)
        ]

        location = job.get("location") or ""

        if secondary_locations:
            location = ", ".join(
                filter(None, [location, *secondary_locations])
            )

        return {
            "external_job_id": str(job_id),
            "title": title.strip(),
            "description": (
                job.get("descriptionPlain")
                or job.get("descriptionHtml")
                or ""
            ),
            "requirements": "",
            "responsibilities": "",
            "category": job.get("department") or "",
            "experience_min": None,
            "experience_max": None,
            "skills": [],
            "location": location,
            "city": address.get("addressLocality") or "",
            "state": address.get("addressRegion") or "",
            "country": address.get("addressCountry") or "",
            "work_mode": work_mode,
            "employment_type": employment_type,
            "salary_min": None,
            "salary_max": None,
            "salary_currency": "INR",
            "salary_period": "unknown",
            "application_url": application_url,
            "source_url": job.get("jobUrl") or application_url,
            "posted_at": job.get("publishedAt"),
            "expires_at": None,
            "is_active": True,
            "raw_data": {
                **job,
                "compensation": compensation,
            },
        }
