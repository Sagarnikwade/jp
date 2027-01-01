
import json
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from connectors.base import BaseJobConnector
from connectors.exceptions import ConnectorConfigurationError
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class ICIMSConnector(BaseJobConnector):
    SOURCE_TYPE = "icims"

    MAX_PAGES = 100
    MAX_JOBS = 2000

    def get_career_site(self):
        career_url = (self.job_source.source_url or "").strip()

        if not career_url:
            raise ConnectorConfigurationError(
                "iCIMS career-site URL is required."
            )

        parsed = urlparse(career_url)

        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ConnectorConfigurationError(
                "Invalid iCIMS career-site URL."
            )

        return f"{parsed.scheme}://{parsed.netloc}"

    @staticmethod
    def extract_json_ld(soup):
        results = []

        for script in soup.find_all(
            "script",
            type="application/ld+json",
        ):
            if not script.string and not script.get_text(strip=True):
                continue

            raw_json = script.string or script.get_text(strip=True)

            try:
                data = json.loads(raw_json)
            except (json.JSONDecodeError, TypeError):
                continue

            if isinstance(data, list):
                results.extend(data)

            elif isinstance(data, dict):
                graph = data.get("@graph")

                if isinstance(graph, list):
                    results.extend(graph)

                results.append(data)

        for item in results:
            if not isinstance(item, dict):
                continue

            item_type = item.get("@type", [])

            if isinstance(item_type, str):
                item_type = [item_type]

            if any(
                value in ("JobPosting", "https://schema.org/JobPosting")
                for value in item_type
            ):
                return item

        return {}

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
                ICIMSConnector.get_text(item)
                for item in value
                if item
            )

        return str(value or "")

    @staticmethod
    def normalize_employment_type(value):
        value = ICIMSConnector.get_text(value).lower()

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

        title_description = (
            str(job.get("title") or "")
            + " "
            + str(job.get("description") or "")
        ).lower()

        if "hybrid" in title_description:
            return "hybrid"

        if "remote" in title_description:
            return "remote"

        return "unknown"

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

    def discover_jobs(self, career_site):
        jobs = {}
        search_url = urljoin(
            career_site,
            "/jobs/search",
        )

        for page_number in range(self.MAX_PAGES):
            response = self.get(
                search_url,
                params={
                    "ss": "1",
                    "in_iframe": "1",
                    "pr": page_number,
                },
            )

            soup = BeautifulSoup(
                response.text,
                "html.parser",
            )

            page_job_count = 0

            for anchor in soup.find_all("a", href=True):
                href = anchor["href"]

                match = re.search(
                    r"/jobs/(\d+)/[^/?#]+/job/?",
                    urlparse(href).path,
                )

                if not match:
                    continue

                job_id = match.group(1)

                if job_id in jobs:
                    continue

                job_url = urljoin(career_site, href)

                jobs[job_id] = {
                    "id": job_id,
                    "url": job_url,
                    "title": anchor.get_text(" ", strip=True),
                }

                page_job_count += 1

                if len(jobs) >= self.MAX_JOBS:
                    break

            if len(jobs) >= self.MAX_JOBS:
                break

            if page_job_count == 0:
                break

        return list(jobs.values())

    def fetch_job_details(self, job_url):
        response = self.get(job_url)

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        job_data = self.extract_json_ld(soup)

        if not job_data:
            return {}

        return job_data

    def normalize_job(self, listing, details):
        job_id = str(listing["id"])

        title = (
            details.get("title")
            or listing.get("title")
            or ""
        ).strip()

        if not title:
            return None

        location = self.extract_location(details)

        description = details.get("description", "")

        requirements = (
            details.get("qualifications")
            or details.get("educationRequirements")
            or ""
        )

        responsibilities = (
            details.get("responsibilities")
            or ""
        )

        return {
            "external_job_id": job_id,
            "title": title,
            "description": str(description),
            "requirements": self.get_text(requirements),
            "responsibilities": self.get_text(responsibilities),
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
            "application_url": listing["url"],
            "source_url": listing["url"],
            "posted_at": details.get("datePosted"),
            "expires_at": details.get("validThrough"),
            "raw_data": {
                "provider": "iCIMS",
                "job_id": job_id,
                "identifier": details.get("identifier"),
                "hiring_organization": details.get(
                    "hiringOrganization"
                ),
                "industry": details.get("industry"),
                "occupational_category": details.get(
                    "occupationalCategory"
                ),
                "employment_type": details.get("employmentType"),
                "job_location_type": details.get(
                    "jobLocationType"
                ),
                "base_salary": details.get("baseSalary"),
                "original_job_posting": details,
            },
        }

    def fetch_jobs(self):
        career_site = self.get_career_site()

        listings = self.discover_jobs(career_site)
        if len(listings) >= self.MAX_JOBS:
            self.collection_complete = False

        normalized_jobs = []

        for listing in listings:
            try:
                details = self.fetch_job_details(
                    listing["url"]
                )

                if not details:
                    self.collection_complete = False
                    continue

                normalized = self.normalize_job(
                    listing,
                    details,
                )

                if normalized:
                    normalized_jobs.append(normalized)

            except Exception:
                # One unavailable job should not stop other jobs.
                self.collection_complete = False
                continue

        return normalized_jobs
