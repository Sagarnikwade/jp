
from urllib.parse import urlparse

from connectors.base import BaseJobConnector
from connectors.exceptions import ConnectorConfigurationError, ConnectorResponseError
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class WorkableConnector(BaseJobConnector):
    SOURCE_TYPE = "workable"

    BASE_URL = "https://www.workable.com/api/accounts"

    @staticmethod
    def normalize_employment_type(value):
        value = str(value or "").lower()

        if any(word in value for word in ("intern", "trainee")):
            return "internship"

        if "contract" in value or "freelance" in value:
            return "contract"

        if "part" in value:
            return "part_time"

        if "temporary" in value:
            return "temporary"

        if any(word in value for word in ("full", "permanent", "regular")):
            return "full_time"

        return "unknown"

    @staticmethod
    def normalize_work_mode(job):
        workplace = str(
            job.get("workplace_type") or ""
        ).lower()

        if workplace == "remote":
            return "remote"

        if workplace == "hybrid":
            return "hybrid"

        if workplace in ("on_site", "onsite"):
            return "onsite"

        location = job.get("location") or {}

        if isinstance(location, dict):
            if location.get("telecommuting") is True:
                return "remote"

        if job.get("telecommuting") is True:
            return "remote"

        return "unknown"

    def get_subdomain(self):
        identifier = (self.job_source.board_token or "").strip()

        if identifier:
            return identifier

        careers_url = (self.job_source.source_url or "").strip()

        if careers_url:
            hostname = urlparse(careers_url).hostname or ""

            if hostname.endswith(".workable.com"):
                return hostname.split(".")[0]

        raise ConnectorConfigurationError(
            "Workable account subdomain is missing. "
            "Set board_token to the Workable account subdomain."
        )

    def normalize_job(self, job, subdomain):
        external_id = str(
            job.get("id")
            or job.get("shortcode")
            or job.get("code")
            or ""
        )

        if not external_id:
            return None

        location = job.get("location") or {}

        if not isinstance(location, dict):
            location = {}

        city = location.get("city") or job.get("city", "")
        state = (
            location.get("region")
            or location.get("region_code")
            or job.get("state", "")
        )
        country = (
            location.get("country")
            or job.get("country")
            or "India"
        )

        location_text = (
            location.get("location_str")
            or ", ".join(
                str(value)
                for value in (city, state, country)
                if value
            )
        )

        title = (
            job.get("full_title")
            or job.get("title")
            or ""
        ).strip()

        application_url = (
            job.get("application_url")
            or job.get("url")
            or ""
        )

        source_url = (
            job.get("url")
            or job.get("application_url")
            or ""
        )

        return {
            "external_job_id": external_id,
            "title": title,
            "description": job.get("description", ""),
            "requirements": job.get("requirements", ""),
            "responsibilities": job.get("responsibilities", ""),
            "category": (
                job.get("function")
                or job.get("industry")
                or job.get("department")
                or "Technology"
            ),
            "location": location_text,
            "city": city,
            "state": state,
            "country": country,
            "work_mode": self.normalize_work_mode(job),
            "employment_type": self.normalize_employment_type(
                job.get("employment_type")
            ),
            "application_url": application_url,
            "source_url": source_url,
            "posted_at": (
                job.get("published_on")
                or job.get("created_at")
            ),
            "raw_data": {
                "provider": "Workable",
                "shortcode": job.get("shortcode"),
                "code": job.get("code"),
                "department": job.get("department"),
                "experience": job.get("experience"),
                "education": job.get("education"),
                "industry": job.get("industry"),
                "function": job.get("function"),
                "workplace_type": job.get("workplace_type"),
                "original_job": job,
            },
        }

    def fetch_jobs(self):
        subdomain = self.get_subdomain()

        endpoint = f"{self.BASE_URL}/{subdomain}"

        response = self.get_json(
            endpoint,
            params={"details": "true"},
        )

        if not isinstance(response, dict):
            raise ConnectorResponseError(
                "Invalid Workable API response."
            )

        jobs = response.get("jobs", [])

        if not isinstance(jobs, list):
            raise ConnectorResponseError(
                "Workable jobs response is not a list."
            )

        normalized_jobs = []

        for job in jobs:
            if not isinstance(job, dict):
                continue

            # Only collect publicly published jobs.
            if job.get("state") and job["state"] != "published":
                continue

            normalized = self.normalize_job(job, subdomain)

            if normalized:
                normalized_jobs.append(normalized)

        return normalized_jobs
