import datetime as dt
import os
import sys

import pandas as pd
import streamlit as st
from sentence_transformers import SentenceTransformer

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.append(SRC_DIR)

from accurate_feeds.clients.http_client import HttpClient
from accurate_feeds.clients.sheets_client import SheetsClient
from accurate_feeds.config import AppConfig
from accurate_feeds.constants.topics import TOPICS
from accurate_feeds.services.article_extractor import ArticleExtractor
from accurate_feeds.services.classifier import SemanticClassifier
from accurate_feeds.services.pipeline import FeedPipeline, PipelineOptions

st.set_page_config(page_title="Accurate_Feeds", layout="wide")


@st.cache_resource
def load_pipeline(config: AppConfig) -> FeedPipeline:
    model = SentenceTransformer(config.model_name)
    classifier = SemanticClassifier(model=model, topics=TOPICS)
    sheets_client = SheetsClient(
        sheet_key=config.sheets.key,
        sheet_name=config.sheets.name,
        credentials_path=config.sheets.creds_path,
    )
    http_client = HttpClient(timeout=config.request_timeout, verify_ssl=config.verify_ssl)
    extractor = ArticleExtractor()
    return FeedPipeline(
        sheets_client=sheets_client,
        http_client=http_client,
        extractor=extractor,
        classifier=classifier,
    )


def setup_sidebar() -> dict:
    st.sidebar.header("Opciones")
    debug = st.sidebar.toggle("Debug", value=True)
    max_sources = st.sidebar.number_input("Max. fuentes", 1, 100, 5)
    max_links = st.sidebar.number_input("Max. enlaces por fuente", 1, 100, 12)
    threshold = st.sidebar.slider("Umbral relevancia", 0.0, 1.0, 0.55, 0.01)
    since = st.sidebar.date_input("Mostrar articulos desde", dt.date.today() - dt.timedelta(days=7))

    st.sidebar.markdown("---")
    st.sidebar.header("Guia")
    with st.sidebar.expander("Como funciona"):
        st.markdown(
            """
            1. Lee URLs base desde Google Sheets.
            2. Descubre enlaces candidatos por heuristica.
            3. Extrae titulo, fecha y primeros parrafos.
            4. Puntua relevancia semantica frente a temas Web3.
            """
        )

    return {
        "debug": debug,
        "max_sources": max_sources,
        "max_links": max_links,
        "threshold": threshold,
        "since": since,
    }


def render_results(results, default_threshold: float, default_since: dt.date) -> None:
    st.success(f"Se encontraron {len(results)} articulos relevantes")

    col1, col2 = st.columns(2)
    with col1:
        score_filter = st.slider("Filtrar por score minimo", 0.0, 1.0, default_threshold)
    with col2:
        since_filter = st.date_input("Filtrar desde fecha", default_since)

    filtered_results = [
        result
        for result in results
        if result.score >= score_filter and result.article.published_date >= since_filter
    ]

    for result in filtered_results:
        published_label = "detectada" if result.article.published_date_detected else "estimada"
        st.markdown(
            f"""
            ---
            ### [{result.article.title or result.article.url}]({result.article.url})
            - Fecha: {result.article.published_date.isoformat()} ({published_label})
            - Score de relevancia: {result.score}
            - Tema detectado: {result.topic}
            - Extracto:
            > {result.article.content[:300]}
            """
        )

    if not filtered_results:
        st.warning("No quedan resultados tras aplicar los filtros.")
        return

    dataframe = pd.DataFrame(
        [
            {
                "url": result.article.url,
                "titulo": result.article.title,
                "fecha": result.article.published_date.isoformat(),
                "fecha_detectada": result.article.published_date_detected,
                "score": result.score,
                "tema_detectado": result.topic,
                "snippet": result.article.content[:300],
            }
            for result in filtered_results
        ]
    )
    st.subheader("Vista en tabla")
    st.dataframe(dataframe.sort_values("fecha", ascending=False))

    st.subheader("Estadisticas")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Score promedio", f"{dataframe['score'].mean():.3f}")
    with col2:
        st.metric("Articulos encontrados", len(filtered_results))
    with col3:
        st.metric("Dias analizados", (dt.date.today() - since_filter).days)


def main() -> None:
    st.title("Accurate_Feeds")
    st.markdown(
        """
        Accurate_Feeds analiza contenido web para encontrar articulos relevantes
        sobre blockchain y tecnologias relacionadas.
        """
    )

    sidebar = setup_sidebar()
    config = AppConfig.from_runtime(getattr(st, "secrets", None))
    pipeline = load_pipeline(config)

    with st.expander("Parametros actuales"):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Max. fuentes", sidebar["max_sources"])
        with col2:
            st.metric("Max. enlaces/fuente", sidebar["max_links"])
        with col3:
            st.metric("Umbral", f"{sidebar['threshold']:.2f}")
        with col4:
            st.metric("Fecha desde", sidebar["since"].strftime("%Y-%m-%d"))

    if st.button("Iniciar proceso"):
        progress_bar = st.progress(0)
        status = st.empty()
        log_container = st.empty()

        def on_progress(index: int, total: int, base_url: str) -> None:
            progress_bar.progress(index / total)
            status.markdown(f"**Procesando fuente {index}/{total}:** {base_url}")

        options = PipelineOptions(
            max_sources=sidebar["max_sources"],
            max_links=sidebar["max_links"],
            threshold=sidebar["threshold"],
            since=sidebar["since"],
        )

        with st.spinner("Procesando fuentes..."):
            try:
                results, events = pipeline.run(options, progress_callback=on_progress)
            except Exception as exc:
                st.error(f"Error al ejecutar el pipeline: {exc}")
                return

        if sidebar["debug"] and events:
            log_container.code("\n".join(events), language="text")

        if results:
            render_results(results, sidebar["threshold"], sidebar["since"])
        else:
            st.warning("No se encontraron resultados relevantes")


if __name__ == "__main__":
    main()
