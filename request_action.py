from dataclasses import dataclass
from enum import Enum


class Decision(Enum):
    APPROVE = "approve_request_"
    REJECT = "reject_request_"


@dataclass(frozen=True)
class RequestAction:
    decision: Decision
    request_id: int

    def __post_init__(self):
        if not isinstance(self.decision, Decision) or type(self.request_id) is not int or self.request_id <= 0:
            raise ValueError("Некорректное действие с заявкой")

    def pack(self) -> str:
        return f"{self.decision.value}{self.request_id}"

    @classmethod
    def parse(cls, data: str):
        for decision in Decision:
            if data.startswith(decision.value):
                suffix = data[len(decision.value):]
                if suffix.isascii() and suffix.isdecimal():
                    return cls(decision, int(suffix))
        raise ValueError("Некорректная кнопка заявки")
