from bs4 import BeautifulSoup

from accurate_feeds.models import Article
from accurate_feeds.services.date_parser import extract_published_date


class ArticleExtractor:
    def extract(self, url: str, html: str) -> Article | None:
        soup = BeautifulSoup(html, "html.parser")
        published_date, detected = extract_published_date(soup, url)

        title = ""
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
        elif soup.find("h1"):
            title = soup.find("h1").get_text(strip=True)

        paragraphs: list[str] = []
        main_content = soup.find(["article", "main"]) or soup
        for paragraph in main_content.find_all("p"):
            text = paragraph.get_text(strip=True)
            if len(text) > 50 and not any(skip in text.lower() for skip in ("cookie", "suscribete", "newsletter")):
                paragraphs.append(text)
            if len(paragraphs) >= 3:
                break

        content = f"{title}. {' '.join(paragraphs)}".strip()
        if not title and not paragraphs:
            return None

        return Article(
            url=url,
            title=title,
            content=content,
            published_date=published_date,
            published_date_detected=detected,
        )

