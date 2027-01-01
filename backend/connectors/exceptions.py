
class ConnectorError(Exception):
    """Base exception for job connector errors."""


class ConnectorConfigurationError(ConnectorError):
    """Raised when connector configuration is invalid."""


class ConnectorRequestError(ConnectorError):
    """Raised when an external source request fails."""


class ConnectorResponseError(ConnectorError):
    """Raised when an external source returns invalid data."""
