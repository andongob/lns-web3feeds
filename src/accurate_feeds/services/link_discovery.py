from urllib.parse import urljoin

from bs4 import BeautifulSoup


GENERAL_PATTERNS = [
    "/noticia",
    "/berria",
    "/actualidad",
    "/articulo",
    "/blog",
    "/news",
    "/post",
    "/article",
    "/stories",
    "/2020",
    "/2021",
    "/2022",
    "/2023",
    "/2024",
    "/2025",
    "/2026",
]

PORTAL_PATTERNS = {
    "coindesk.com": ["/story", "/article", "/business", "/markets", "/policy"],
    "cointelegraph.com": ["/news", "/magazine", "/press-releases", "/education", "/analysis"],
    "decrypt.co": ["/news", "/article", "/explainers"],
    "theblock.co": ["/post", "/research", "/news"],
    "blog.chain.link": ["/", "/?p="],
    "web3.university": ["/articles", "/blog"],
    "messari.io": ["/article", "/research", "/report"],
    "vitalik.eth.limo": ["/", "/#"],
}

SKIP_SUFFIXES = (
    ".jpg",
    ".png",
    ".svg",
    ".webp",
    ".gif",
    ".css",
    ".js",
    ".ico",
    ".mp4",
    ".avi",
    ".mov",
    ".zip",
    ".rar",
    ".7z",
    ".json",
    ".xml",
    ".csv",
)


def is_article_link(href: str | None) -> bool:
    if not href:
        return False

    normalized = href.lower()
    if normalized.startswith("#") or normalized.startswith("mailto:"):
        return False
    if normalized.endswith(SKIP_SUFFIXES):
        return False

    if any(pattern in normalized for pattern in GENERAL_PATTERNS):
        return True

    for portal, patterns in PORTAL_PATTERNS.items():
        if portal in normalized and any(pattern in normalized for pattern in patterns):
            return True

    if "arxiv.org" in normalized and ("/abs/" in normalized or normalized.endswith(".pdf")):
        return True
    if "scholar.google.com" in normalized and "/scholar?" in normalized:
        return True
    if "mit.edu" in normalized and ("/publication" in normalized or "/news" in normalized):
        return True
    if normalized.endswith(".pdf"):
        return True

    return False


def extract_article_links(base_url: str, html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links: list[str] = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if is_article_link(href):
            full_url = urljoin(base_url, href)
            if full_url.startswith(("http://", "https://")):
                links.append(full_url)
    return list(dict.fromkeys(links))

