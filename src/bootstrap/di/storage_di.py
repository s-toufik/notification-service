from collections.abc import Callable
from functools import cached_property

from pycraftcore.application_configuration import ApplicationConfiguration
from pycraftcore.application_configuration.model import DatabaseOperation
from pycraftcore.logger.port import Logger
from pycraftcore.repository.adapter import (
    PostgresRepository,
    PostgresRepositoryFactory,
    PostgresSettingsMapper,
)
from pycraftcore.repository.port import AsyncRepositoryFactory

NOTIFICATIONS_POSTGRESQL: str = "notifications_postgresql"
NOTIFICATIONS: str = "notifications"

Register = Callable[[AsyncRepositoryFactory], AsyncRepositoryFactory]


class StorageDI:
    def __init__(
        self, configuration: ApplicationConfiguration, logger: Logger, register: Register
    ) -> None:
        self._configuration = configuration
        self._logger = logger
        self._register = register

    async def repository(self) -> PostgresRepository:
        factory = PostgresRepositoryFactory(PostgresSettingsMapper(self._operation)())
        self._register(factory)
        repository = await factory.connect()
        self._logger.info(f"Storing notifications in PostgreSQL '{self._operation.database}'")
        return repository

    @cached_property
    def notifications(self) -> str:
        return self._operation.collection(NOTIFICATIONS)

    @cached_property
    def _operation(self) -> DatabaseOperation:
        return self._configuration.operation.database(NOTIFICATIONS_POSTGRESQL)
