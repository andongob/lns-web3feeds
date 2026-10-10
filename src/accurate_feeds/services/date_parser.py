import datetime as dt
import re
from dateutil import parser
from bs4 import BeautifulSoup


META_KEYS = [
    "article:published_time",
    "article:modified_time",
    "og:published_time",
    "publication_date",
    "date",
    "datePublished",
    "dateModified",
]

DATE_CLASSES = [
    "date",
    "time",
    "published",
    "post-date",
    "article-date",
    "entry-date",
    "meta-date",
    "datetime",
    "timestamp",
]


def extract_published_date(soup: BeautifulSoup, url: str) -> tuple[dt.date, bool]:
    candidates: list[str] = []

    for attr in ("property", "name", "itemprop"):
        for key in META_KEYS:
            meta = soup.find("meta", attrs={attr: key})
            if meta and meta.get("content"):
                candidates.append(meta["content"])

    time_tag = soup.find("time", attrs={"datetime": True})
    if time_tag and time_tag.get("datetime"):
        candidates.append(time_tag["datetime"])

    for cls in DATE_CLASSES:
        element = soup.find(["time", "span", "div", "p"], class_=lambda value: value and cls in value.lower())
        if element:
            candidates.append(element.get_text(strip=True))

    for raw_value in candidates:
        try:
            return parser.parse(raw_value, dayfirst=True, fuzzy=True).date(), True
        except Exception:
            continue

    match = re.search(r"(\d{4})[/-](\d{2})[/-](\d{2})", url)
    if match:
        return dt.date(int(match.group(1)), int(match.group(2)), int(match.group(3))), True

    return dt.date.today(), False

