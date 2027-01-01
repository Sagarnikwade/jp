
import json
import re
from urllib.parse import urljoin, urlparse, urldefrag

from bs4 import BeautifulSoup

from connectors.base import BaseJobConnector
from connectors.exceptions import ConnectorConfigurationError
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class CompanyCareersConnector(BaseJobConnector):
    SOURCE_TYPE = "company_careers"
    MAX_JOBS = 1000

    JOB_URL_PATTERN = re.compile(
        r"/(jobs?|careers?|openings?|positions?)/",
        re.IGNORECASE,
    )

    def get_career_url(self):
        career_url = (self.job_source.source_url or "").strip()

        if not career_url:
            raise ConnectorConfigurationError(
                "Company career-page URL is required."
            )

        parsed = urlparse(career_url)

        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ConnectorConfigurationError(
                "Invalid company career-page URL."
            )

        return career_url

    @staticmethod
    def extract_json_ld(soup):
        jobs = []

        for script in soup.find_all(
            "script",
            type="application/ld+json",
        ):
            raw = script.string or script.get_text(strip=True)

            if not raw:
                continue

            try:
                data = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                continue

            candidates = []

            if isinstance(data, list):
                candidates.extend(data)

            elif isinstance(data, dict):
                candidates.append(data)

                graph = data.get("@graph")

                if isinstance(graph, list):
                    candidates.extend(graph)

            for item in candidates:
                if not isinstance(item, dict):
                    continue

                item_type = item.get("@type", [])

                if isinstance(item_type, str):
                    item_type = [item_type]

                if any(
                    value in (
                        "JobPosting",
                        "https://schema.org/JobPosting",
                        "http://schema.org/JobPosting",
                    )
                    for value in item_type
                ):
                    jobs.append(item)

        return jobs

    @staticmethod
    def get_text(value):
        if isinstance(value, dict):
            return (
                value.get("name")
                or value.get("value")
                or ""
            )

        if isinstance(value, list):
            return ", ".join(
                CompanyCareersConnector.get_text(item)
                for item in value
                if item
            )

        return str(value or "")

    @staticmethod
    def clean_html(value):
        if not value:
            return ""

        soup = BeautifulSoup(str(value), "html.parser")
        return soup.get_text(" ", strip=True)

    @staticmethod
    def extract_location(job):
        locations = job.get("jobLocation") or []

        if isinstance(locations, dict):
            locations = [locations]

        cities = []
        states = []
        countries = []

        for location in locations:
            if not isinstance(location, dict):
                continue

            address = location.get("address") or {}

            if not isinstance(address, dict):
                continue

            city = address.get("addressLocality", "")
            state = address.get("addressRegion", "")
            country = address.get("addressCountry", "")

            if isinstance(country, dict):
                country = country.get("name", "")

            if city and city not in cities:
                cities.append(city)

            if state and state not in states:
                states.append(state)

            if country and country not in countries:
                countries.append(country)

        return {
            "city": ", ".join(cities),
            "state": ", ".join(states),
            "country": ", ".join(countries),
        }

    @staticmethod
    def normalize_employment_type(value):
        value = CompanyCareersConnector.get_text(value).lower()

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
            for word in ("full-time", "full time", "permanent")
        ):
            return "full_time"

        return "unknown"

    @staticmethod
    def normalize_work_mode(job):
        location_type = str(
            job.get("jobLocationType") or ""
        ).upper()

        if "TELECOMMUTE" in location_type:
            return "remote"

        title = str(job.get("title") or "").lower()
        description = str(job.get("description") or "").lower()

        if "hybrid" in title or "hybrid" in description:
            return "hybrid"

        if "remote" in title or "remote" in description:
            return "remote"

        return "unknown"

    @staticmethod
    def get_external_id(job, job_url):
        identifier = job.get("identifier")

        if isinstance(identifier, dict):
            value = identifier.get("value")
            if value:
                return str(value)

        if identifier:
            return str(identifier)

        return job_url

    def discover_job_urls(self, career_url):
        response = self.get(career_url)

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        discovered = {}

        for job in self.extract_json_ld(soup):
            job_url = job.get("url")

            if job_url:
                absolute_url = urljoin(career_url, job_url)
                absolute_url, _ = urldefrag(absolute_url)
                discovered[absolute_url] = job

        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()

            if not href or href.startswith(("mailto:", "tel:", "javascript:")):
                continue

            absolute_url = urljoin(career_url, href)
            absolute_url, _ = urldefrag(absolute_url)

            parsed = urlparse(absolute_url)

            if parsed.netloc != urlparse(career_url).netloc:
                continue

            if not self.JOB_URL_PATTERN.search(parsed.path):
                continue

            final_path_part = parsed.path.rstrip("/").split("/")[-1].lower()
            if final_path_part in {
                "career",
                "careers",
                "jobs",
                "jobsearch",
                "openings",
                "positions",
                "saved-jobs",
                "search",
            }:
                continue

            if absolute_url not in discovered:
                discovered[absolute_url] = None

            if len(discovered) >= self.MAX_JOBS:
                break

        return discovered

    def fetch_job_details(self, job_url):
        response = self.get(job_url)

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        jobs = self.extract_json_ld(soup)

        if jobs:
            return jobs[0]

        return {}

    def normalize_job(self, job_url, details):
        title = str(details.get("title") or "").strip()

        if not title:
            return None

        location = self.extract_location(details)

        description = self.clean_html(
            details.get("description")
        )

        external_id = self.get_external_id(
            details,
            job_url,
        )

        hiring_organization = details.get(
            "hiringOrganization"
        ) or {}

        company_name = (
            hiring_organization.get("name", "")
            if isinstance(hiring_organization, dict)
            else ""
        )

        return {
            "external_job_id": external_id,
            "title": title,
            "description": description,
            "requirements": self.clean_html(
                details.get("qualifications")
                or details.get("educationRequirements")
            ),
            "responsibilities": self.clean_html(
                details.get("responsibilities")
            ),
            "category": self.get_text(
                details.get("occupationalCategory")
                or details.get("industry")
                or "Technology"
            ),
            "location": ", ".join(
                value
                for value in (
                    location["city"],
                    location["state"],
                    location["country"],
                )
                if value
            ),
            "city": location["city"],
            "state": location["state"],
            "country": location["country"] or "India",
            "work_mode": self.normalize_work_mode(details),
            "employment_type": self.normalize_employment_type(
                details.get("employmentType")
            ),
            "application_url": job_url,
            "source_url": job_url,
            "posted_at": details.get("datePosted"),
            "expires_at": details.get("validThrough"),
            "raw_data": {
                "provider": "Company Careers",
                "company_name": company_name,
                "identifier": details.get("identifier"),
                "industry": details.get("industry"),
                "occupational_category": details.get(
                    "occupationalCategory"
                ),
                "original_job_posting": details,
            },
        }

    def fetch_jobs(self):
        career_url = self.get_career_url()

        discovered = self.discover_job_urls(career_url)
        if len(discovered) >= self.MAX_JOBS:
            self.collection_complete = False

        normalized_jobs = []

        for job_url, listing_data in discovered.items():
            try:
                details = listing_data or self.fetch_job_details(
                    job_url
                )

                if not details:
                    self.collection_complete = False
                    continue

                normalized = self.normalize_job(
                    job_url,
                    details,
                )

                if normalized:
                    normalized_jobs.append(normalized)

            except Exception:
                self.collection_complete = False
                continue

        # This generic crawler does not follow every ATS-specific pagination
        # scheme, so its results must never be treated as exhaustive.
        self.collection_complete = False
        return normalized_jobs
