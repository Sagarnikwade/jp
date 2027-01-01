
import io
import ipaddress
import json
import re
import socket

from urllib.parse import urlparse
from html import unescape

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Company
from .serializers import CompanySerializer


MAX_PDF_SIZE = 10 * 1024 * 1024
MAX_HTML_SIZE = 2 * 1024 * 1024


def validate_public_url(url):
    """Block localhost and private/internal network addresses."""

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are allowed.")

    if not parsed.hostname:
        raise ValueError("Invalid website URL.")

    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")

    hostname = parsed.hostname

    try:
        addresses = socket.getaddrinfo(
            hostname,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )

        if not addresses:
            raise ValueError("Website address could not be resolved.")

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                raise ValueError("Private or internal URLs are not allowed.")

    except socket.gaierror:
        raise ValueError("Website could not be reached.")


def extract_company_from_website(url):

    validate_public_url(url)

    response = requests.get(
        url,
        timeout=15,
        allow_redirects=False,
        stream=True,
        headers={
            "User-Agent": "CareerHubCompanyImporter/1.0"
        },
    )

    if response.status_code in (301, 302, 303, 307, 308):
        raise ValueError(
            "Website redirected. Please enter its final HTTPS URL."
        )

    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")

    if "text/html" not in content_type.lower():
        raise ValueError("The URL does not contain an HTML webpage.")

    content = bytearray()

    for chunk in response.iter_content(chunk_size=8192):
        content.extend(chunk)

        if len(content) > MAX_HTML_SIZE:
            raise ValueError("Website page is too large to process.")

    soup = BeautifulSoup(bytes(content), "html.parser")

    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    description = ""
    site_name = ""

    meta_description = soup.find(
        "meta",
        attrs={"name": re.compile("^description$", re.I)}
    )

    if meta_description:
        description = meta_description.get("content", "")

    og_name = soup.find(
        "meta",
        property="og:site_name"
    )

    if og_name:
        site_name = og_name.get("content", "")

    if not site_name:
        og_name = soup.find(
            "meta",
            property="og:title"
        )

        if og_name:
            site_name = og_name.get("content", "")

    company_name = site_name or title

    # Remove common website title suffixes.
    if company_name:
        company_name = re.split(
            r"\s+[|–—-]\s+",
            company_name
        )[0].strip()

    careers_url = ""

    for link in soup.find_all("a", href=True):
        href = link["href"]
        text = link.get_text(" ", strip=True).lower()

        if "career" in text or "jobs" in text:
            if href.startswith("http"):
                careers_url = href
                break

    # Look for Organization JSON-LD data.
    for script in soup.find_all(
        "script",
        type="application/ld+json"
    ):
        try:
            data = json.loads(script.string or script.get_text())

            objects = data if isinstance(data, list) else [data]

            for item in objects:
                if isinstance(item, dict) and "@graph" in item:
                    objects.extend(item["@graph"])

            for item in objects:
                if not isinstance(item, dict):
                    continue

                item_type = item.get("@type", [])

                if isinstance(item_type, str):
                    item_type = [item_type]

                if "Organization" in item_type or "Corporation" in item_type:
                    company_name = item.get("name") or company_name
                    description = item.get("description") or description
                    break

        except (ValueError, TypeError):
            continue

    if not company_name:
        raise ValueError(
            "Company name could not be extracted. Enter details manually."
        )

    return {
        "name": unescape(company_name)[:200],
        "website": url,
        "careers_url": careers_url,
        "industry": "Information Technology",
        "headquarters": "",
        "country": "India",
        "description": unescape(description),
        "is_active": True,
    }


def extract_company_from_pdf(uploaded_file):

    if uploaded_file.size > MAX_PDF_SIZE:
        raise ValueError("PDF size must not exceed 10 MB.")

    if not uploaded_file.name.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported.")

    reader = PdfReader(io.BytesIO(uploaded_file.read()))

    if reader.is_encrypted:
        raise ValueError("Password-protected PDFs are not supported.")

    text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages[:10]
    )

    if not text.strip():
        raise ValueError(
            "No readable text found. Scanned PDFs require OCR."
        )

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    company_name = lines[0][:200] if lines else ""

    url_match = re.search(
        r"https?://[^\s<>\"']+",
        text
    )

    website = url_match.group(0).rstrip(".,)") if url_match else ""

    return {
        "name": company_name,
        "website": website,
        "careers_url": "",
        "industry": "Information Technology",
        "headquarters": "",
        "country": "India",
        "description": text[:5000],
        "is_active": True,
    }


class CompanyViewSet(viewsets.ModelViewSet):

    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    permission_classes = [IsAuthenticated]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "name",
        "industry",
        "headquarters",
        "country",
    ]

    ordering_fields = [
        "name",
        "created_at",
        "updated_at",
    ]

    ordering = ["name"]

    @action(
        detail=False,
        methods=["post"],
        url_path="import-url",
    )
    def import_url(self, request):

        url = request.data.get("url", "").strip()

        if not url:
            return Response(
                {"detail": "Company website URL is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            data = extract_company_from_website(url)

            return Response(
                {
                    "message": "Company details extracted successfully.",
                    "company": data,
                },
                status=status.HTTP_200_OK,
            )

        except (ValueError, requests.RequestException) as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

    @action(
        detail=False,
        methods=["post"],
        url_path="upload-pdf",
        parser_classes=[MultiPartParser, FormParser],
    )
    def upload_pdf(self, request):

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            return Response(
                {"detail": "Please upload a PDF file."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            data = extract_company_from_pdf(uploaded_file)

            return Response(
                {
                    "message": "PDF processed successfully.",
                    "company": data,
                },
                status=status.HTTP_200_OK,
            )

        except (ValueError, Exception) as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
