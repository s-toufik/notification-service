from typing import Protocol


class Sleeper(Protocol):
    async def sleep(self, seconds: float) -> None: ...
