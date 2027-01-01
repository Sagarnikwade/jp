
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from connectors.base import BaseJobConnector
from connectors.exceptions import ConnectorConfigurationError, ConnectorResponseError
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class SmartRecruitersConnector(BaseJobConnector):
    SOURCE_TYPE = "smartrecruiters"

    BASE_URL = "https://api.smartrecruiters.com/v1/companies"
    PAGE_SIZE = 100

    def get_company_identifier(self):
        identifier = (self.job_source.board_token or "").strip()

        if identifier:
            return identifier

        careers_url = (self.job_source.source_url or "").strip()

        if careers_url:
            path_parts = [
                part for part in urlparse(careers_url).path.split("/")
                if part
            ]

            if path_parts:
                return path_parts[0]

        raise ConnectorConfigurationError(
            "SmartRecruiters company identifier is missing. "
            "Set board_token to the company identifier."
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
    def get_label(value):
        if isinstance(value, dict):
            return value.get("label", "") or ""

        return str(value or "")

    @staticmethod
    def normalize_employment_type(value):
        value = value.lower()

        if any(word in value for word in ("intern", "trainee")):
            return "internship"

        if any(word in value for word in ("contract", "freelance")):
            return "contract"

        if "part" in value:
            return "part_time"

        if "temporary" in value:
            return "temporary"

        if any(word in value for word in ("permanent", "full", "regular")):
            return "full_time"

        return "unknown"

    @staticmethod
    def normalize_work_mode(location):
        if not isinstance(location, dict):
            return "unknown"

        remote = location.get("remote")

        if remote is True:
            return "remote"

        if remote is False:
            return "onsite"

        location_type = str(
            location.get("locationType", "")
        ).lower()

        if "hybrid" in location_type:
            return "hybrid"

        if "remote" in location_type:
            return "remote"

        if "onsite" in location_type:
            return "onsite"

        return "unknown"

    def fetch_posting_details(self, company_identifier, posting_id):
        url = (
            f"{self.BASE_URL}/{company_identifier}"
            f"/postings/{posting_id}"
        )

        return self.get_json(url)

    def normalize_job(self, posting, company_identifier):
        posting_id = str(
            posting.get("id") or posting.get("uuid") or ""
        )

        if not posting_id:
            return None

        location = posting.get("location") or {}
        employment = posting.get("typeOfEmployment") or {}
        department = posting.get("department") or {}
        function = posting.get("function") or {}
        experience = posting.get("experienceLevel") or {}

        job_ad = posting.get("jobAd") or {}

        description = self.clean_html(
            job_ad.get("jobDescription", "")
        )

        requirements = self.clean_html(
            job_ad.get("qualifications", "")
        )

        additional_info = self.clean_html(
            job_ad.get("additionalInformation", "")
        )

        company_description = self.clean_html(
            job_ad.get("companyDescription", "")
        )

        responsibilities = ""

        if additional_info:
            responsibilities = additional_info

        if not description:
            description = company_description

        location_parts = [
            location.get("city"),
            location.get("region"),
            location.get("country"),
        ]

        job_location = ", ".join(
            str(part)
            for part in location_parts
            if part
        )

        application_url = (
            posting.get("applyUrl")
            or posting.get("postingUrl")
            or ""
        )

        source_url = (
            posting.get("postingUrl")
            or application_url
        )

        return {
            "external_job_id": posting_id,
            "title": posting.get("name", "").strip(),
            "description": description,
            "requirements": requirements,
            "responsibilities": responsibilities,
            "category": (
                self.get_label(function)
                or self.get_label(department)
                or "Technology"
            ),
            "location": job_location,
            "city": location.get("city", ""),
            "state": location.get("region", ""),
            "country": location.get("country", "India"),
            "work_mode": self.normalize_work_mode(location),
            "employment_type": self.normalize_employment_type(
                self.get_label(employment)
            ),
            "application_url": application_url,
            "source_url": source_url,
            "posted_at": (
                posting.get("releasedDate")
                or posting.get("postedDate")
            ),
            "raw_data": {
                "provider": "SmartRecruiters",
                "uuid": posting.get("uuid"),
                "ref_number": posting.get("refNumber"),
                "experience_level": self.get_label(experience),
                "department": self.get_label(department),
                "function": self.get_label(function),
                "industry": self.get_label(posting.get("industry")),
                "company_description": company_description,
                "original_posting": posting,
            },
        }

    def fetch_jobs(self):
        company_identifier = self.get_company_identifier()

        endpoint = (
            f"{self.BASE_URL}/{company_identifier}/postings"
        )

        jobs = []
        offset = 0

        while True:
            response = self.get_json(
                endpoint,
                params={
                    "limit": self.PAGE_SIZE,
                    "offset": offset,
                    "destination": "PUBLIC",
                },
            )

            if not isinstance(response, dict):
                raise ConnectorResponseError(
                    "Invalid SmartRecruiters postings response."
                )

            postings = response.get("content", [])

            if not isinstance(postings, list):
                raise ConnectorResponseError(
                    "SmartRecruiters response content is not a list."
                )

            if not postings:
                break

            returned_limit = int(
                response.get("limit") or self.PAGE_SIZE
            )

            total_found = int(
                response.get("totalFound") or 0
            )

            for posting in postings:
                posting_id = (
                    posting.get("id")
                    or posting.get("uuid")
                )

                if not posting_id:
                    continue

                try:
                    details = self.fetch_posting_details(
                        company_identifier,
                        posting_id,
                    )

                    if isinstance(details, dict):
                        posting = {**posting, **details}

                except Exception:
                    # Preserve the public listing if detail retrieval fails.
                    self.collection_complete = False
                    pass

                normalized = self.normalize_job(
                    posting,
                    company_identifier,
                )

                if normalized:
                    jobs.append(normalized)

            offset += len(postings)

            if len(postings) < returned_limit:
                break

            if total_found and offset >= total_found:
                break

        return jobs
