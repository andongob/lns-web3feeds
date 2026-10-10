from dataclasses import dataclass
from datetime import date

from accurate_feeds.clients.http_client import HttpClient
from accurate_feeds.clients.sheets_client import SheetsClient
from accurate_feeds.models import ScoredArticle
from accurate_feeds.services.article_extractor import ArticleExtractor
from accurate_feeds.services.classifier import SemanticClassifier
from accurate_feeds.services.link_discovery import extract_article_links


@dataclass(frozen=True)
class PipelineOptions:
    max_sources: int
    max_links: int
    threshold: float
    since: date


class FeedPipeline:
    def __init__(
        self,
        sheets_client: SheetsClient,
        http_client: HttpClient,
        extractor: ArticleExtractor,
        classifier: SemanticClassifier,
    ):
        self.sheets_client = sheets_client
        self.http_client = http_client
        self.extractor = extractor
        self.classifier = classifier

    def run(self, options: PipelineOptions, progress_callback=None) -> tuple[list[ScoredArticle], list[str]]:
        base_urls = self.sheets_client.read_base_urls()
        results: list[ScoredArticle] = []
        events: list[str] = []

        for index, base_url in enumerate(base_urls[: options.max_sources], start=1):
            if progress_callback:
                progress_callback(index, options.max_sources, base_url)

            if not base_url.startswith(("http://", "https://")):
                events.append(f"URL invalida omitida: {base_url}")
                continue

            try:
                source_response = self.http_client.get(base_url)
            except Exception as exc:
                events.append(f"Error al descargar fuente {base_url}: {exc}")
                continue

            if source_response.status_code != 200:
                events.append(f"Estado HTTP {source_response.status_code} para fuente {base_url}")
                continue

            article_links = extract_article_links(base_url, source_response.text)[: options.max_links]
            events.append(f"Fuente {base_url}: {len(article_links)} enlaces candidatos")

            for article_url in article_links:
                try:
                    article_response = self.http_client.get(article_url)
                except Exception as exc:
                    events.append(f"Error al descargar articulo {article_url}: {exc}")
                    continue

                if article_response.status_code != 200:
                    events.append(f"Estado HTTP {article_response.status_code} para articulo {article_url}")
                    continue

                article = self.extractor.extract(article_url, article_response.text)
                if not article or not article.content.strip():
                    continue

                score, topic = self.classifier.score(article.content)
                if score >= options.threshold and article.published_date >= options.since:
                    results.append(ScoredArticle(article=article, score=round(score, 3), topic=topic))

        results.sort(key=lambda item: item.article.published_date.isoformat(), reverse=True)
        return results, events
