from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TutorProfile:
    name: str
    subjects: str
    cost: float
    username: Optional[str] = None
    link: Optional[str] = None

    @classmethod
    def from_row(cls, row):
        if row is None:
            return cls(name="Репетитор", subjects="Не указано", cost=1000)
        return cls(name=row[1], username=row[2], subjects=row[3], cost=row[4], link=row[5])

    def updated(self, changes, link):
        """Пустое значение в диалоге означает сохранение прежнего поля."""
        return TutorProfile(
            name=changes.get("name") or self.name,
            username=changes.get("username") or self.username,
            subjects=changes.get("subjects") or self.subjects,
            cost=changes.get("cost") or self.cost,
            link=link or self.link,
        )
