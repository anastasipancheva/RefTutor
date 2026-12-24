from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class HomeworkContent:
    content_type: str
    content_data: str
    description: Optional[str] = None
