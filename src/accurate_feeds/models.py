from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Article:
    url: str
    title: str
    content: str
    published_date: date
    published_date_detected: bool


@dataclass(frozen=True)
class ScoredArticle:
    article: Article
    score: float
    topic: str

