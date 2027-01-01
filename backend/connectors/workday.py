
import re
from urllib.parse import urlparse

from connectors.base import BaseJobConnector
from connectors.exceptions import (
    ConnectorConfigurationError,
    ConnectorRequestError,
    ConnectorResponseError,
)
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class WorkdayConnector(BaseJobConnector):
    SOURCE_TYPE = "workday"

    PAGE_SIZE = 20
    MAX_RESULTS = 2000

    def get_site_config(self):
        careers_url = (self.job_source.source_url or "").strip()

        if not careers_url:
            raise ConnectorConfigurationError(
                "Workday career-site URL is required in source_url."
            )

        parsed = urlparse(careers_url)

        if not parsed.scheme or not parsed.netloc:
            raise ConnectorConfigurationError(
                "Invalid Workday career-site URL."
            )

        hostname = parsed.hostname or ""

        match = re.match(
            r"^(?P<tenant>[a-zA-Z0-9-]+)\.wd\d+\.myworkdayjobs\.com$",
            hostname,
            re.IGNORECASE,
        )

        if not match:
            match = re.match(
                r"^(?P<tenant>[a-zA-Z0-9-]+)\.myworkdaysite\.com$",
                hostname,
                re.IGNORECASE,
            )

        if not match:
            raise ConnectorConfigurationError(
                "Unsupported Workday career-site host."
            )

        tenant = match.group("tenant")

        path_parts = [
            part for part in parsed.path.split("/") if part
        ]

        if not path_parts:
            raise ConnectorConfigurationError(
                "Workday career-site name is missing from URL."
            )

        if re.fullmatch(r"[a-z]{2}-[A-Z]{2}", path_parts[0]):
            path_parts = path_parts[1:]

        if not path_parts:
            raise ConnectorConfigurationError(
                "Workday career-site name is missing from URL."
            )

        site = (
            self.job_source.board_token or path_parts[0]
        ).strip()

        origin = f"{parsed.scheme}://{parsed.netloc}"

        return origin, tenant, site

    @staticmethod
    def clean_html(value):
        if not value:
            return ""

        from bs4 import BeautifulSoup

        return BeautifulSoup(
            value,
            "html.parser",
        ).get_text(separator="\n", strip=True)

    @staticmethod
    def normalize_employment_type(value):
        value = str(value or "").lower()

        if "intern" in value or "trainee" in value:
            return "internship"

        if "contract" in value or "freelance" in value:
            return "contract"

        if "part" in value:
            return "part_time"

        if "temporary" in value:
            return "temporary"

        if any(
            word in value
            for word in ("full time", "full-time", "regular", "permanent")
        ):
            return "full_time"

        return "unknown"

    @staticmethod
    def normalize_work_mode(value):
        value = str(value or "").lower()

        if "remote" in value:
            return "remote"

        if "hybrid" in value or "flex" in value:
            return "hybrid"

        if "onsite" in value or "on-site" in value:
            return "onsite"

        return "unknown"

    def post_search(self, endpoint, payload):
        try:
            response = self.session.post(
                endpoint,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

        except Exception as exc:
            raise ConnectorRequestError(
                f"Workday search request failed: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise ConnectorResponseError(
                "Invalid Workday search response."
            )

        return data

    def fetch_job_details(self, base_endpoint, external_path):
        if not external_path:
            return {}

        endpoint = (
            base_endpoint.rstrip("/")
            + "/"
            + external_path.lstrip("/")
        )

        response = self.get_json(endpoint)

        if not isinstance(response, dict):
            return {}

        return response.get("jobPostingInfo") or response

    def normalize_job(self, listing, details, origin):
        details = details or {}

        external_path = listing.get("externalPath", "")

        job_info = details

        external_id = (
            job_info.get("jobReqId")
            or job_info.get("requisitionId")
            or listing.get("bulletFields", [""])[0]
        )

        if not external_id:
            external_id = external_path.rstrip("/").split("/")[-1]

        if not external_id:
            return None

        title = (
            job_info.get("title")
            or listing.get("title")
            or ""
        ).strip()

        locations = (
            job_info.get("locationsText")
            or listing.get("locationsText")
            or ""
        )

        country = (
            job_info.get("country")
            or "India"
        )

        city = job_info.get("primaryLocation", "") or ""

        application_url = (
            job_info.get("externalUrl")
            or job_info.get("externalApplyUrl")
            or (
                f"{origin}{external_path}"
                if external_path
                else ""
            )
        )

        description = self.clean_html(
            job_info.get("jobDescription", "")
        )

        qualifications = self.clean_html(
            job_info.get("qualifications", "")
        )

        responsibilities = self.clean_html(
            job_info.get("responsibilities", "")
        )

        return {
            "external_job_id": str(external_id),
            "title": title,
            "description": description,
            "requirements": qualifications,
            "responsibilities": responsibilities,
            "category": (
                job_info.get("jobFamily")
                or job_info.get("jobFamilyGroup")
                or "Technology"
            ),
            "location": locations,
            "city": city,
            "state": "",
            "country": country,
            "work_mode": self.normalize_work_mode(
                job_info.get("remoteType")
            ),
            "employment_type": self.normalize_employment_type(
                job_info.get("timeType")
                or job_info.get("workerType")
            ),
            "application_url": application_url,
            "source_url": application_url,
            "posted_at": job_info.get("startDate"),
            "raw_data": {
                "provider": "Workday",
                "external_path": external_path,
                "posted_on": listing.get("postedOn"),
                "bullet_fields": listing.get("bulletFields", []),
                "job_family": job_info.get("jobFamily"),
                "job_family_group": job_info.get("jobFamilyGroup"),
                "worker_type": job_info.get("workerType"),
                "time_type": job_info.get("timeType"),
                "remote_type": job_info.get("remoteType"),
                "original_listing": listing,
                "original_details": job_info,
            },
        }

    def fetch_jobs(self):
        origin, tenant, site = self.get_site_config()

        base_endpoint = (
            f"{origin}/wday/cxs/{tenant}/{site}"
        )

        search_endpoint = f"{base_endpoint}/jobs"

        jobs = []
        seen_paths = set()
        offset = 0
        total = None

        while offset < self.MAX_RESULTS:
            payload = {
                "appliedFacets": {},
                "limit": self.PAGE_SIZE,
                "offset": offset,
                "searchText": "",
            }

            response = self.post_search(
                search_endpoint,
                payload,
            )

            listings = response.get("jobPostings", [])

            if not isinstance(listings, list):
                raise ConnectorResponseError(
                    "Workday jobPostings is not a list."
                )

            if not listings:
                break

            if total is None:
                total = min(
                    int(response.get("total") or 0),
                    self.MAX_RESULTS,
                )

            new_listings = []

            for listing in listings:
                external_path = listing.get("externalPath")

                if not external_path or external_path in seen_paths:
                    continue

                seen_paths.add(external_path)
                new_listings.append(listing)

            if not new_listings:
                break

            for listing in new_listings:
                details = {}

                try:
                    details = self.fetch_job_details(
                        base_endpoint,
                        listing.get("externalPath"),
                    )
                except Exception:
                    # Keep the listing when details are unavailable.
                    self.collection_complete = False
                    pass

                normalized = self.normalize_job(
                    listing,
                    details,
                    origin,
                )

                if normalized:
                    jobs.append(normalized)

            offset += len(listings)

            if total and offset >= total:
                break

            if len(listings) < self.PAGE_SIZE:
                break

        if total and total >= self.MAX_RESULTS and offset >= self.MAX_RESULTS:
            self.collection_complete = False

        return jobs
