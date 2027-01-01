
import json
import re
from urllib.parse import urlparse, urljoin

from bs4 import BeautifulSoup

from connectors.base import BaseJobConnector
from connectors.exceptions import ConnectorConfigurationError
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class JobviteConnector(BaseJobConnector):
    SOURCE_TYPE = "jobvite"

    MAX_JOBS = 2000

    def get_career_site(self):
        career_url = (self.job_source.source_url or "").strip()
        company_slug = (self.job_source.board_token or "").strip()

        if not career_url and not company_slug:
            raise ConnectorConfigurationError(
                "Jobvite career-site URL or company slug is required."
            )

        if career_url:
            parsed = urlparse(career_url)

            if parsed.scheme not in ("http", "https"):
                raise ConnectorConfigurationError(
                    "Invalid Jobvite career-site URL."
                )

            if parsed.hostname == "jobs.jobvite.com":
                parts = [
                    part for part in parsed.path.split("/")
                    if part
                ]

                if not company_slug and parts:
                    company_slug = parts[0]

            elif not company_slug:
                raise ConnectorConfigurationError(
                    "For custom career domains, set board_token "
                    "to the Jobvite company slug."
                )

        if not company_slug:
            raise ConnectorConfigurationError(
                "Jobvite company slug could not be determined."
            )

        return f"https://jobs.jobvite.com/{company_slug}"

    @staticmethod
    def extract_json_ld(soup):
        for script in soup.find_all(
            "script",
            type="application/ld+json",
        ):
            raw_json = (
                script.string
                or script.get_text(strip=True)
            )

            if not raw_json:
                continue

            try:
                data = json.loads(raw_json)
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
                JobviteConnector.get_text(item)
                for item in value
                if item
            )

        return str(value or "")

    @staticmethod
    def normalize_employment_type(value):
        value = JobviteConnector.get_text(value).lower()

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
            for word in ("full-time", "full time", "permanent", "regular")
        ):
            return "full_time"

        return "unknown"

    @staticmethod
    def normalize_work_mode(job):
        job_location_type = str(
            job.get("jobLocationType") or ""
        ).upper()

        if "TELECOMMUTE" in job_location_type:
            return "remote"

        title = str(job.get("title") or "").lower()
        description = str(job.get("description") or "").lower()

        if "hybrid" in title or "hybrid" in description:
            return "hybrid"

        if "remote" in title or "remote" in description:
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
        jobs_url = f"{career_site}/jobs"

        response = self.get(jobs_url)

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        discovered = {}

        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]

            match = re.search(
                r"/job/([^/?#]+)",
                urlparse(href).path,
            )

            if not match:
                continue

            job_id = match.group(1)

            if job_id in discovered:
                continue

            job_url = urljoin(career_site + "/", href)

            discovered[job_id] = {
                "id": job_id,
                "url": job_url,
                "title": anchor.get_text(" ", strip=True),
            }

            if len(discovered) >= self.MAX_JOBS:
                break

        return list(discovered.values())

    def fetch_job_details(self, job_url):
        response = self.get(job_url)

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        return self.extract_json_ld(soup)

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

        hiring_organization = details.get(
            "hiringOrganization"
        ) or {}

        if isinstance(hiring_organization, dict):
            company_name = hiring_organization.get("name", "")
        else:
            company_name = ""

        return {
            "external_job_id": job_id,
            "title": title,
            "description": str(description),
            "requirements": self.get_text(
                details.get("qualifications")
                or details.get("educationRequirements")
            ),
            "responsibilities": self.get_text(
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
            "application_url": listing["url"],
            "source_url": listing["url"],
            "posted_at": details.get("datePosted"),
            "expires_at": details.get("validThrough"),
            "raw_data": {
                "provider": "Jobvite",
                "job_id": job_id,
                "company_name": company_name,
                "identifier": details.get("identifier"),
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
                self.collection_complete = False
                continue

        return normalized_jobs
