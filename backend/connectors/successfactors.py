
import re
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from connectors.base import BaseJobConnector
from connectors.exceptions import (
    ConnectorConfigurationError,
    ConnectorRequestError,
    ConnectorResponseError,
)
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class SuccessFactorsConnector(BaseJobConnector):
    SOURCE_TYPE = "successfactors"

    PAGE_SIZE = 10
    MAX_RESULTS = 2000
    DEFAULT_LOCALE = "en_US"

    def get_career_site(self):
        career_url = (self.job_source.source_url or "").strip()

        if not career_url:
            raise ConnectorConfigurationError(
                "SuccessFactors career-site URL is required."
            )

        parsed = urlparse(career_url)

        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ConnectorConfigurationError(
                "Invalid SuccessFactors career-site URL."
            )

        return career_url.rstrip("/"), parsed.netloc

    @staticmethod
    def clean_html(value):
        if not value:
            return ""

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
            for word in ("full time", "full-time", "permanent", "regular")
        ):
            return "full_time"

        return "unknown"

    @staticmethod
    def normalize_work_mode(value):
        value = str(value or "").lower()

        if "remote" in value:
            return "remote"

        if "hybrid" in value:
            return "hybrid"

        if "on-site" in value or "onsite" in value:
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
                f"SuccessFactors search failed: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise ConnectorResponseError(
                "Invalid SuccessFactors search response."
            )

        return data

    def build_job_url(self, career_site, item, locale):
        response = item.get("response", item)

        existing_url = (
            response.get("url")
            or response.get("jobUrl")
        )

        if existing_url:
            return urljoin(career_site + "/", existing_url)

        job_id = str(response.get("id") or "")
        slug = (
            response.get("urlTitle")
            or response.get("unifiedUrlTitle")
            or "job"
        )

        if not job_id:
            return ""

        return (
            f"{career_site}/job/{slug}/"
            f"{job_id}-{locale}/"
        )

    def fetch_job_description(self, job_url):
        if not job_url:
            return {}

        try:
            response = self.get(job_url)
            soup = BeautifulSoup(response.text, "html.parser")

            description_parts = []

            for element in soup.select(
                '[itemprop="description"]'
            ):
                text = element.get_text(
                    separator="\n",
                    strip=True,
                )

                if text:
                    description_parts.append(text)

            if not description_parts:
                description_element = soup.select_one(
                    ".job-description, "
                    ".jobDescription, "
                    ".job-detail"
                )

                if description_element:
                    description_parts.append(
                        description_element.get_text(
                            separator="\n",
                            strip=True,
                        )
                    )

            title_element = soup.select_one(
                'h1, [itemprop="title"]'
            )

            return {
                "description": "\n\n".join(
                    dict.fromkeys(description_parts)
                ),
                "title": (
                    title_element.get_text(strip=True)
                    if title_element
                    else ""
                ),
            }

        except Exception:
            return {}

    def normalize_job(
        self,
        item,
        career_site,
        locale,
    ):
        response = item.get("response", item)

        job_id = str(response.get("id") or "")

        if not job_id:
            return None

        job_url = self.build_job_url(
            career_site,
            item,
            locale,
        )

        title = (
            response.get("unifiedStandardTitle")
            or response.get("title")
            or ""
        ).strip()

        locations = response.get("jobLocationShort") or []

        if isinstance(locations, str):
            locations = [locations]

        location_text = ", ".join(
            str(location).strip()
            for location in locations
            if location
        )

        details = self.fetch_job_description(job_url)

        description = details.get("description", "")

        if not title:
            title = details.get("title", "")

        return {
            "external_job_id": f"{job_id}-{locale}",
            "title": title,
            "description": description,
            "requirements": "",
            "responsibilities": "",
            "category": (
                response.get("jobCategory")
                or response.get("jobFunction")
                or "Technology"
            ),
            "location": location_text,
            "city": "",
            "state": "",
            "country": "",
            "work_mode": self.normalize_work_mode(
                response.get("workplaceType")
            ),
            "employment_type": self.normalize_employment_type(
                response.get("employmentType")
            ),
            "application_url": job_url,
            "source_url": job_url,
            "posted_at": (
                response.get("unifiedStandardStart")
                or response.get("postedDate")
            ),
            "raw_data": {
                "provider": "SAP SuccessFactors",
                "job_id": job_id,
                "locale": locale,
                "url_title": response.get("urlTitle"),
                "locations": locations,
                "original_listing": response,
            },
        }

    def fetch_career_site_jobs(self, career_site):
        endpoint = (
            f"{career_site}/services/recruiting/v1/jobs"
        )

        locale = self.DEFAULT_LOCALE
        jobs = []
        page_number = 0
        total_jobs = None

        while len(jobs) < self.MAX_RESULTS:
            payload = {
                "locale": locale,
                "pageNumber": page_number,
                "keywords": "",
                "location": "",
                "facetFilters": [],
            }

            response = self.post_search(
                endpoint,
                payload,
            )

            listings = response.get("jobSearchResult", [])

            if not isinstance(listings, list):
                raise ConnectorResponseError(
                    "SuccessFactors jobSearchResult is invalid."
                )

            if not listings:
                break

            if total_jobs is None:
                total_jobs = int(
                    response.get("totalJobs") or 0
                )

            for item in listings:
                normalized = self.normalize_job(
                    item,
                    career_site,
                    locale,
                )

                if normalized:
                    jobs.append(normalized)

                if len(jobs) >= self.MAX_RESULTS:
                    break

            page_number += 1

            if total_jobs and len(jobs) >= total_jobs:
                break

            if len(listings) < self.PAGE_SIZE:
                break

        if total_jobs and total_jobs > self.MAX_RESULTS:
            self.collection_complete = False

        return jobs

    def fetch_sitemap_jobs(self, career_site):
        sitemap_url = urljoin(
            career_site + "/",
            "sitemap.xml",
        )

        response = self.get(sitemap_url)

        try:
            root = ET.fromstring(response.content)
        except ET.ParseError as exc:
            raise ConnectorResponseError(
                "Invalid SuccessFactors sitemap XML."
            ) from exc

        urls = []

        for element in root.iter():
            if element.tag.endswith("loc") and element.text:
                job_url = element.text.strip()

                if re.search(r"/job/[^/]+/\d+", job_url):
                    urls.append(job_url)

        if len(urls) > self.MAX_RESULTS:
            self.collection_complete = False

        jobs = []
        seen_ids = set()

        for job_url in urls[:self.MAX_RESULTS]:
            match = re.search(
                r"/job/([^/]+)/(\d+)(?:-([a-z]{2,3}_[A-Z]{2}))?/?$",
                urlparse(job_url).path,
            )

            if not match:
                continue

            slug, job_id, locale = match.groups()
            locale = locale or self.DEFAULT_LOCALE

            external_id = f"{job_id}-{locale}"

            if external_id in seen_ids:
                continue

            seen_ids.add(external_id)

            details = self.fetch_job_description(job_url)

            if not details.get("title") and not details.get("description"):
                self.collection_complete = False
                continue

            jobs.append({
                "external_job_id": external_id,
                "title": details.get("title") or slug.replace("-", " "),
                "description": details.get("description", ""),
                "requirements": "",
                "responsibilities": "",
                "category": "Technology",
                "location": "",
                "city": "",
                "state": "",
                "country": "",
                "work_mode": "unknown",
                "employment_type": "unknown",
                "application_url": job_url,
                "source_url": job_url,
                "posted_at": None,
                "raw_data": {
                    "provider": "SAP SuccessFactors",
                    "job_id": job_id,
                    "locale": locale,
                    "url_title": slug,
                    "discovery_method": "sitemap",
                },
            })

        return jobs

    def fetch_jobs(self):
        career_site, hostname = self.get_career_site()

        # Career Site Builder JSON endpoint is supported
        # by some jobs.hr.cloud.sap implementations.
        if hostname.endswith(".jobs.hr.cloud.sap"):
            try:
                return self.fetch_career_site_jobs(career_site)
            except Exception:
                # Try sitemap when this implementation does
                # not expose the JSON endpoint.
                pass

        return self.fetch_sitemap_jobs(career_site)
