
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from connectors.base import BaseJobConnector
from connectors.exceptions import (
    ConnectorConfigurationError,
    ConnectorResponseError,
)
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class OracleConnector(BaseJobConnector):
    SOURCE_TYPE = "oracle"

    PAGE_SIZE = 100

    def get_career_site_config(self):
        career_url = (self.job_source.source_url or "").strip()

        if not career_url:
            raise ConnectorConfigurationError(
                "Oracle career-site URL is required in source_url."
            )

        parsed = urlparse(career_url)

        if not parsed.scheme or not parsed.netloc:
            raise ConnectorConfigurationError(
                "Invalid Oracle career-site URL."
            )

        match = re.search(
            r"/hcmUI/CandidateExperience/([^/]+)/sites/([^/?#]+)",
            parsed.path,
        )

        if not match:
            raise ConnectorConfigurationError(
                "Expected Oracle Candidate Experience URL format: "
                "https://tenant.oraclecloud.com/"
                "hcmUI/CandidateExperience/en/sites/CX_1/requisitions"
            )

        language = match.group(1)
        site_number = (
            self.job_source.board_token or match.group(2)
        ).strip()

        return (
            f"{parsed.scheme}://{parsed.netloc}",
            language,
            site_number,
        )

    @staticmethod
    def clean_html(value):
        if not value:
            return ""

        return BeautifulSoup(
            value,
            "html.parser",
        ).get_text(separator="\n", strip=True)

    @staticmethod
    def normalize_work_mode(value):
        value = str(value or "").upper()

        if "REMOTE" in value:
            return "remote"

        if "HYBRID" in value:
            return "hybrid"

        if "ON_SITE" in value or "ONSITE" in value:
            return "onsite"

        return "unknown"

    @staticmethod
    def normalize_employment_type(value):
        value = str(value or "").lower()

        if "intern" in value or "trainee" in value:
            return "internship"

        if "contract" in value:
            return "contract"

        if "part" in value:
            return "part_time"

        if "temporary" in value:
            return "temporary"

        if any(
            word in value
            for word in (
                "full time",
                "full-time",
                "regular",
                "permanent",
            )
        ):
            return "full_time"

        return "unknown"

    def fetch_job_details(
        self,
        origin,
        requisition_id,
        site_number,
    ):
        endpoint = (
            f"{origin}/hcmRestApi/resources/latest/"
            "recruitingCEJobRequisitionDetails"
        )

        finder = (
            f'ById;Id="{requisition_id}",'
            f"siteNumber={site_number}"
        )

        response = self.get_json(
            endpoint,
            params={
                "onlyData": "true",
                "expand": "all",
                "finder": finder,
            },
        )

        if not isinstance(response, dict):
            return {}

        details = response.get("items", [])

        if isinstance(details, list) and details:
            return details[0]

        return response

    def normalize_job(
        self,
        job,
        details,
        origin,
        language,
        site_number,
    ):
        requisition_id = str(job.get("Id") or "")

        if not requisition_id:
            return None

        details = details or {}

        title = (
            job.get("Title")
            or details.get("Title")
            or ""
        ).strip()

        city = job.get("PrimaryLocation", "") or ""

        country = (
            job.get("PrimaryLocationCountry")
            or "India"
        )

        description = (
            details.get("ExternalDescriptionStr")
            or job.get("ShortDescriptionStr")
            or ""
        )

        requirements = (
            details.get("ExternalQualificationsStr")
            or job.get("ExternalQualificationsStr")
            or ""
        )

        responsibilities = (
            details.get("ExternalResponsibilitiesStr")
            or job.get("ExternalResponsibilitiesStr")
            or ""
        )

        application_url = (
            job.get("ExternalUrl")
            or job.get("PostingUrl")
            or details.get("ExternalUrl")
            or (
                f"{origin}/hcmUI/CandidateExperience/"
                f"{language}/sites/{site_number}/job/{requisition_id}"
            )
        )

        return {
            "external_job_id": requisition_id,
            "title": title,
            "description": self.clean_html(description),
            "requirements": self.clean_html(requirements),
            "responsibilities": self.clean_html(responsibilities),
            "category": (
                details.get("Category")
                or details.get("JobFunction")
                or job.get("JobFunction")
                or "Technology"
            ),
            "location": ", ".join(
                str(value)
                for value in (city, country)
                if value
            ),
            "city": city,
            "state": "",
            "country": country,
            "work_mode": self.normalize_work_mode(
                job.get("WorkplaceType")
                or details.get("WorkplaceType")
            ),
            "employment_type": self.normalize_employment_type(
                details.get("WorkerType")
                or details.get("JobType")
                or job.get("WorkerType")
                or job.get("JobType")
            ),
            "application_url": application_url,
            "source_url": application_url,
            "posted_at": (
                job.get("PostedDate")
                or details.get("ExternalPostedStartDate")
            ),
            "raw_data": {
                "provider": "Oracle Recruiting Cloud",
                "requisition_id": requisition_id,
                "workplace_type": job.get("WorkplaceType"),
                "category": details.get("Category"),
                "job_function": details.get("JobFunction"),
                "number_of_openings": details.get("NumberOfOpenings"),
                "skills": details.get("skills"),
                "original_listing": job,
                "original_details": details,
            },
        }

    def fetch_jobs(self):
        origin, language, site_number = (
            self.get_career_site_config()
        )

        endpoint = (
            f"{origin}/hcmRestApi/resources/latest/"
            "recruitingCEJobRequisitions"
        )

        jobs = []
        offset = 0

        while True:
            finder = (
                f"findReqs;siteNumber={site_number},"
                f"limit={self.PAGE_SIZE},"
                f"offset={offset},"
                "sortBy=POSTING_DATES_DESC"
            )

            response = self.get_json(
                endpoint,
                params={
                    "onlyData": "true",
                    "expand": "requisitionList.secondaryLocations",
                    "finder": finder,
                },
            )

            if not isinstance(response, dict):
                raise ConnectorResponseError(
                    "Invalid Oracle Recruiting response."
                )

            items = response.get("items", [])

            if not isinstance(items, list) or not items:
                break

            search_result = items[0]

            if not isinstance(search_result, dict):
                raise ConnectorResponseError(
                    "Invalid Oracle search result."
                )

            requisitions = search_result.get(
                "requisitionList", []
            )

            if not isinstance(requisitions, list):
                raise ConnectorResponseError(
                    "Oracle requisitionList is not a list."
                )

            if not requisitions:
                break

            for requisition in requisitions:
                requisition_id = requisition.get("Id")

                if not requisition_id:
                    continue

                details = {}

                try:
                    details = self.fetch_job_details(
                        origin,
                        requisition_id,
                        site_number,
                    )
                except Exception:
                    self.collection_complete = False
                    pass

                normalized = self.normalize_job(
                    requisition,
                    details,
                    origin,
                    language,
                    site_number,
                )

                if normalized:
                    jobs.append(normalized)

            offset += len(requisitions)

            total_count = int(
                search_result.get("TotalJobsCount") or 0
            )

            if total_count and offset >= total_count:
                break

            if len(requisitions) < self.PAGE_SIZE:
                break

        return jobs
