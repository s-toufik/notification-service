import os
from dataclasses import dataclass
from pathlib import Path

import dotenv

DEFAULT_DEPLOYMENT_ENVIRONMENT: str = "unknown"


@dataclass(frozen=True, slots=True)
class ProcessSettings:
    environment: str
    configuration_directory: Path
    deployment_environment: str = DEFAULT_DEPLOYMENT_ENVIRONMENT

    @classmethod
    def from_environment(cls) -> ProcessSettings:
        dotenv.load_dotenv()
        directory = os.getenv("CONFIGURATION_DIR", "./config")

        return cls(
            environment=os.getenv("APP_ENV", "debug"),
            configuration_directory=Path(directory),
            deployment_environment=os.getenv("DEPLOYMENT_ENVIRONMENT", "").strip()
            or DEFAULT_DEPLOYMENT_ENVIRONMENT,
        )
