from functools import cached_property

from pycraftcore.application_configuration import ApplicationConfiguration
from pycraftcore.application_configuration.model import TopicOperation
from pycraftcore.logger.port import Logger
from pycraftcore.messaging.adapter import KafkaEventConsumer

NOTIFICATION_REQUESTS: str = "notification_requests"


class MessagingDI:
    def __init__(self, configuration: ApplicationConfiguration, logger: Logger) -> None:
        self._configuration = configuration
        self._logger = logger

    @cached_property
    def requests(self) -> TopicOperation:
        return self._configuration.operation.topic(NOTIFICATION_REQUESTS)

    @cached_property
    def consumer(self) -> KafkaEventConsumer:
        return KafkaEventConsumer(self.requests, self._logger)
