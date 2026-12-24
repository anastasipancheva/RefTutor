from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TutorProfile:
    name: str
    subjects: str
    cost: float
    username: Optional[str] = None
    link: Optional[str] = None
