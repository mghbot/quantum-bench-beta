from abc import ABC, abstractmethod
from typing import Any, Dict

class BaseProbe(ABC):
    name: str = "base"

    def pre_compile(self, descriptor: dict) -> None:
        pass

    def post_compile(self, circuit: Any, adapter: Any, descriptor: dict) -> None:
        pass

    def post_execute(self, result: Any, descriptor: dict) -> None:
        pass

    @abstractmethod
    def get_metrics(self) -> Dict[str, Any]:
        ...

    def reset(self):
        pass
