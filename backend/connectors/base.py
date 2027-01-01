
from abc import ABC, abstractmethod

import requests

from .exceptions import (
    ConnectorConfigurationError,
    ConnectorRequestError,
)


class BaseJobConnector(ABC):

    CONNECTOR_NAME = None
    SOURCE_TYPE = None

    REQUEST_TIMEOUT = 30

    def __init__(self, job_source):
        self.job_source = job_source

        if not self.SOURCE_TYPE:
            raise ConnectorConfigurationError(
                "Connector SOURCE_TYPE is not configured."
            )

        if not self.job_source.is_active:
            raise ConnectorConfigurationError(
                "This job source is inactive."
            )

        self.collection_complete = True
        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": (
                "PersonalJobPortal/1.0 "
                "(Job aggregation; respectful API usage)"
            ),
            "Accept": "application/json",
        })

    @abstractmethod
    def fetch_jobs(self):
        """
        Fetch jobs from the external source.

        Return:
            A list of raw job dictionaries.
        """
        raise NotImplementedError

    def get(self, url, params=None, headers=None):
        try:
            response = self.session.get(
                url,
                params=params,
                headers=headers,
                timeout=self.REQUEST_TIMEOUT,
            )

            response.raise_for_status()
            return response

        except requests.RequestException as exc:
            raise ConnectorRequestError(
                f"{self.CONNECTOR_NAME} request failed: {exc}"
            ) from exc

    def get_json(self, url, params=None, headers=None):
        response = self.get(
            url=url,
            params=params,
            headers=headers,
        )

        try:
            return response.json()

        except ValueError as exc:
            raise ConnectorRequestError(
                f"{self.CONNECTOR_NAME} returned invalid JSON."
            ) from exc

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
