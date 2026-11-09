from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class CandidateStatus(str, Enum):
    ELIGIBLE = "eligible"
    QUEUED = "queued"
    SKIPPED = "skipped"
    STALE = "stale"


class ExerciseStatus(str, Enum):
    GENERATING = "generating"
    GENERATION_FAILED = "generation_failed"
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    PUBLISHED = "published"
    STALE = "stale"
    SKIPPED = "skipped"
    ARCHIVED = "archived"


@dataclass(frozen=True)
class ExerciseIssue:
    code: str
    message: str
    blocking: bool = True


@dataclass(frozen=True)
class CodepointRange:
    start: int
    end: int
