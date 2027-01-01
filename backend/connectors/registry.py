
from .exceptions import ConnectorConfigurationError


class ConnectorRegistry:

    _connectors = {}

    @classmethod
    def register(cls, connector_class):
        source_type = connector_class.SOURCE_TYPE

        if not source_type:
            raise ConnectorConfigurationError(
                "Connector must define SOURCE_TYPE."
            )

        if source_type in cls._connectors:
            raise ConnectorConfigurationError(
                f"Connector already registered: {source_type}"
            )

        cls._connectors[source_type] = connector_class

        return connector_class

    @classmethod
    def get_connector(cls, source_type):
        connector_class = cls._connectors.get(source_type)

        if connector_class is None:
            raise ConnectorConfigurationError(
                f"No connector registered for: {source_type}"
            )

        return connector_class

    @classmethod
    def create(cls, job_source):
        connector_class = cls.get_connector(
            job_source.source_type
        )

        return connector_class(job_source)

    @classmethod
    def registered_sources(cls):
        return list(cls._connectors.keys())
