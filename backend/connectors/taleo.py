
import json
import re
from urllib.parse import urljoin, urlparse, parse_qs

from bs4 import BeautifulSoup

from connectors.base import BaseJobConnector
from connectors.exceptions import ConnectorConfigurationError
from connectors.registry import ConnectorRegistry


@ConnectorRegistry.register
class TaleoConnector(BaseJobConnector):
    SOURCE_TYPE = "taleo"
    MAX_JOBS = 2000

    def get_career_config(self):
        career_url = (self.job_source.source_url or "").strip()

        if not career_url:
            raise ConnectorConfigurationError(
                "Taleo career-section URL is required."
            )

        parsed = urlparse(career_url)

        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ConnectorConfigurationError(
                "Invalid Taleo career-section URL."
            )

        if not parsed.hostname.endswith(".taleo.net"):
            raise ConnectorConfigurationError(
                "This connector supports public Taleo career sites "
                "hosted on taleo.net."
            )

        match = re.search(
            r"/careersection/([^/]+)",
            parsed.path,
            re.IGNORECASE,
        )

        if not match:
            raise ConnectorConfigurationError(
                "Taleo career-section code was not found in the URL."
            )

        return {
            "base_url": f"{parsed.scheme}://{parsed.netloc}",
            "career_section": match.group(1),
            "career_url": career_url,
        }

    @staticmethod
    def extract_job_id(url):
        parsed = urlparse(url)
        query = parse_qs(parsed.query)

        job_ids = query.get("job", [])

        if job_ids:
            return str(job_ids[0])

        match = re.search(
            r"/job/([^/?#]+)",
            parsed.path,
            re.IGNORECASE,
        )

        return match.group(1) if match else None

    @staticmethod
    def extract_json_ld(soup):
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

                if "JobPosting" in item_type:
                    return item

        return {}

    @staticmethod
    def clean_html(value):
        if not value:
            return ""

        soup = BeautifulSoup(str(value), "html.parser")
        return soup.get_text(" ", strip=True)

    @staticmethod
    def get_location(job):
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
        value = str(value or "").lower()

        if "intern" in value:
            return "internship"

        if "contract" in value:
            return "contract"

        if "part" in value:
            return "part_time"

        if "temporary" in value:
            return "temporary"

        if "full" in value or "permanent" in value:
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

    def get_search_url(self, config, page):
        return (
            f"{config['base_url']}/careersection/"
            f"{config['career_section']}/jobsearch.ftl"
            f"?lang=en&portal=101430233&"
            f"f=LOCATION(0)&ignoreSavedQuery"
            f"&page={page}"
        )

    def discover_jobs(self, config):
        discovered = {}
        seen_pages = set()

        for page in range(1, 101):
            search_url = self.get_search_url(config, page)

            if search_url in seen_pages:
                break

            seen_pages.add(search_url)

            response = self.get(search_url)

            soup = BeautifulSoup(
                response.text,
                "html.parser",
            )

            page_jobs = 0

            for anchor in soup.find_all("a", href=True):
                href = anchor["href"]

                if "jobdetail.ftl" not in href.lower():
                    continue

                job_url = urljoin(search_url, href)
                job_id = self.extract_job_id(job_url)

                if not job_id or job_id in discovered:
                    continue

                title = anchor.get_text(" ", strip=True)

                discovered[job_id] = {
                    "id": job_id,
                    "title": title,
                    "url": job_url,
                }

                page_jobs += 1

                if len(discovered) >= self.MAX_JOBS:
                    return list(discovered.values())

            if page_jobs == 0:
                break

        return list(discovered.values())

    def fetch_job_details(self, job_url):
        response = self.get(job_url)

        soup = BeautifulSoup(
            response.text,
            "html.parser",
        )

        return self.extract_json_ld(soup), soup

    def normalize_job(self, listing, details, soup):
        job_id = str(listing["id"])

        title = (
            details.get("title")
            or listing.get("title")
            or ""
        ).strip()

        if not title:
            title_tag = soup.find(
                ["h1", "h2"],
                class_=re.compile(
                    r"job.*title|title.*job",
                    re.IGNORECASE,
                ),
            )

            if title_tag:
                title = title_tag.get_text(" ", strip=True)

        if not title:
            return None

        description = details.get("description", "")

        if not description:
            description_tag = soup.find(
                id=re.compile(
                    r"job.*description|description.*job",
                    re.IGNORECASE,
                )
            )

            if description_tag:
                description = str(description_tag)

        location = self.get_location(details)

        return {
            "external_job_id": job_id,
            "title": title,
            "description": self.clean_html(description),
            "requirements": self.clean_html(
                details.get("qualifications")
                or details.get("educationRequirements")
            ),
            "responsibilities": self.clean_html(
                details.get("responsibilities")
            ),
            "category": str(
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
                "provider": "Oracle Taleo",
                "job_id": job_id,
                "identifier": details.get("identifier"),
                "industry": details.get("industry"),
                "occupational_category": details.get(
                    "occupationalCategory"
                ),
                "employment_type": details.get("employmentType"),
                "original_job_posting": details,
            },
        }

    def fetch_jobs(self):
        config = self.get_career_config()

        listings = self.discover_jobs(config)
        if len(listings) >= self.MAX_JOBS:
            self.collection_complete = False

        normalized_jobs = []

        for listing in listings:
            try:
                details, soup = self.fetch_job_details(
                    listing["url"]
                )

                normalized = self.normalize_job(
                    listing,
                    details,
                    soup,
                )

                if normalized:
                    normalized_jobs.append(normalized)

            except Exception:
                self.collection_complete = False
                continue

        return normalized_jobs
