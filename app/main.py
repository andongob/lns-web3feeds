import sys
import os
import time
import datetime as dt
from typing import List, Dict
import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from sentence_transformers import SentenceTransformer, util
from requests.adapters import HTTPAdapter, Retry
import urllib3
# --- imports extra, arriba del todo ---
import re
from datetime import date
from dateutil import parser


# Desactivar advertencias SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configuración de página de Streamlit (DEBE SER EL PRIMER COMANDO)
st.set_page_config(page_title="Accurate_Feeds", layout="wide")

# Configuración de paths
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Importación de módulos propios
from scripts.fetch_from_sources import (
    read_base_urls as gsheet_read,
    es_enlace_articulo as base_es_enlace_articulo,
    temas
)

# Constantes
SHEET_CONFIG = {
    "KEY": "1krxzIvoV0LtURVHJLxqVHsKLacyOZspc7l_B4NFtAgs",
    "NAME": "urls",
    "CREDS_PATH": "credentials_google_accurate_feeds.json"
}

# Cargar modelo una sola vez a nivel de aplicación
@st.cache_resource
def load_model():
    return SentenceTransformer("all-MiniLM-L6-v2")

MODEL = load_model()

class WebScraper:
    def __init__(self):
        self.session = self._configure_session()
        self.model = MODEL
        self.temas_embeddings = self.model.encode(temas, convert_to_tensor=True)

    @staticmethod
    def _configure_session() -> requests.Session:
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive"
        })
        retries = Retry(
            total=3, backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "HEAD"]
        )
        session.mount("https://", HTTPAdapter(max_retries=retries))
        session.mount("http://", HTTPAdapter(max_retries=retries))
        return session

    # ✅ añade este wrapper para usar tu detector original
    def es_enlace_articulo(self, href: str) -> bool:
        if not href:
            return False
        href = href.lower()
        if href.startswith("#") or href.startswith("mailto:"):
            return False
        if href.endswith((".jpg",".png",".svg",".webp",".gif",".css",".js",".ico",".mp4",".avi",".mov",".zip",".rar",".7z",".json",".xml",".csv")):
            return False
        return base_es_enlace_articulo(href)

    def fetch(self, url: str, timeout: int = 8) -> requests.Response:
        return self.session.get(url, timeout=timeout, verify=False)

    def extract_article_links(self, base_url: str) -> List[str]:
        try:
            if not base_url.startswith(('http://', 'https://')):
                st.warning(f"URL inválida: {base_url}")
                return []
            r = self.fetch(base_url)
            if r.status_code != 200:
                st.warning(f"Estado HTTP {r.status_code} para {base_url}")
                return []
            soup = BeautifulSoup(r.text, "html.parser")
            links = []
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if self.es_enlace_articulo(href):
                    full_url = urljoin(base_url, href)
                    if full_url.startswith(('http://','https://')):
                        links.append(full_url)
            return list(dict.fromkeys(links))
        except Exception as e:
            st.error(f"Error al procesar {base_url}: {str(e)}")
            return []

    # ✅ mueve y corrige este método DENTRO de la clase
    def extract_article_content(self, url: str) -> dict:
        try:
            r = self.fetch(url)
            if r.status_code != 200:
                return {}
            if r.encoding is None:
                r.encoding = r.apparent_encoding
            soup = BeautifulSoup(r.text, "html.parser")

            # --- fecha: meta, <time>, clases comunes, url ---
            candidates = []

            meta_keys = [
                "article:published_time","article:modified_time",
                "og:published_time","publication_date","date","datePublished","dateModified"
            ]
            for attr in ("property","name","itemprop"):
                for key in meta_keys:
                    m = soup.find("meta", attrs={attr: key})
                    if m and m.get("content"):
                        candidates.append(m["content"])

            t = soup.find("time", attrs={"datetime": True})
            if t and t.get("datetime"):
                candidates.append(t["datetime"])

            cls_list = ["date","time","published","post-date","article-date","entry-date","meta-date","datetime","timestamp"]
            for cls in cls_list:
                el = soup.find(["time","span","div","p"], class_=lambda x: x and cls in x.lower())
                if el:
                    candidates.append(el.get_text(strip=True))

            dt_obj, detected = None, False
            for raw in candidates:
                try:
                    dt_obj = parser.parse(raw, dayfirst=True, fuzzy=True)
                    detected = True
                    break
                except Exception:
                    continue

            if not dt_obj:
                m = re.search(r"(\d{4})[/-](\d{2})[/-](\d{2})", url)
                if m:
                    dt_obj = dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))  # ✅
                    detected = True


            if not dt_obj:
                dt_obj = dt.datetime.today()  # ✅
            fecha_date = dt_obj.date()

            def _as_date(x):
                return x if isinstance(x, dt.date) and not isinstance(x, dt.datetime) else x.date()
            # y usa: fecha_date = _as_date(dt_obj)



            # --- título + texto ---
            title = soup.title.string.strip() if soup.title else ""
            if not title:
                h1 = soup.find("h1")
                if h1:
                    title = h1.get_text(strip=True)

            paragraphs = []
            main_content = soup.find(["article","main"]) or soup
            for p in main_content.find_all("p"):
                txt = p.get_text(strip=True)
                if len(txt) > 50 and not any(s in txt.lower() for s in ("cookie","suscríbete","newsletter")):
                    paragraphs.append(txt)
                if len(paragraphs) >= 3:
                    break

            text = " ".join(paragraphs)
            if not (title or text):
                return {}

            return {
                "content": f"{title}. {text}".strip(),
                "fecha": fecha_date,              # ⬅️ date object
                "title": title,
                "fecha_detectada": detected       # ⬅️ True si la fecha es real
            }

        except Exception as e:
            st.error(f"Error al extraer contenido de {url}: {str(e)}")
            return {}


def extract_article_content(self, url: str) -> dict:
    try:
        r = self.fetch(url)
        if r.status_code != 200:
            st.warning(f"Estado HTTP {r.status_code} para {url}")
            return {}

        if r.encoding is None:
            r.encoding = r.apparent_encoding

        soup = BeautifulSoup(r.text, "html.parser")
        
        # Lista extendida de búsqueda de fechas
        fecha = None
        
        # 1. Buscar en meta tags (más común y confiable)
        meta_date_properties = [
            'article:published_time',
            'article:modified_time',
            'og:published_time',
            'publication_date',
            'date',
            'datePublished',
            'dateModified'
        ]
        
        for prop in meta_date_properties:
            meta = soup.find('meta', attrs={'property': prop}) or soup.find('meta', attrs={'name': prop})
            if meta:
                fecha = meta.get('content', '').split('T')[0]
                break

        # 2. Buscar elementos HTML con atributos de fecha
        if not fecha:
            date_classes = [
                'date',
                'time',
                'published',
                'post-date',
                'article-date',
                'entry-date',
                'meta-date',
                'datetime',
                'timestamp'
            ]
            
            for class_name in date_classes:
                date_element = soup.find(['time', 'span', 'div', 'p'], 
                                      attrs={'class': lambda x: x and class_name in x.lower() if x else False})
                if date_element:
                    # Si encuentra un elemento time con datetime
                    if date_element.name == 'time' and date_element.get('datetime'):
                        fecha = date_element['datetime'].split('T')[0]
                        break
                    # Si no, intentar extraer el texto
                    fecha_texto = date_element.get_text().strip()
                    if fecha_texto:
                        # Aquí podrías añadir parsing de diferentes formatos de fecha
                        try:
                            # Intentar varios formatos comunes
                            from dateutil import parser
                            fecha_parseada = parser.parse(fecha_texto, fuzzy=True)
                            fecha = fecha_parseada.strftime('%Y-%m-%d')
                            break
                        except:
                            continue

        # 3. Buscar en la URL
        if not fecha:
            import re
            # Buscar patrones de fecha en la URL (YYYY/MM/DD o YYYY-MM-DD)
            date_patterns = [
                r'/(\d{4})/(\d{2})/(\d{2})/',
                r'(\d{4})-(\d{2})-(\d{2})',
            ]
            for pattern in date_patterns:
                match = re.search(pattern, url)
                if match:
                    fecha = f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
                    break

        # Si aún no tenemos fecha, usar la actual
        if not fecha:
            fecha = dt.date.today().isoformat()

        # Extraer título y contenido
        title = ""
        if soup.title:
            title = soup.title.string.strip()
        elif soup.find("h1"):
            title = soup.find("h1").get_text(strip=True)

        # Extraer contenido con mejor detección de párrafos relevantes
        paragraphs = []
        main_content = soup.find(['article', 'main']) or soup
        
        for p in main_content.find_all(['p', 'div'], class_=lambda x: x and 'content' in x.lower() if x else False):
            text = p.get_text(strip=True)
            if len(text) > 50 and not any(skip in text.lower() for skip in ['cookie', 'subscribe', 'newsletter']):
                paragraphs.append(text)

        if not paragraphs:  # Si no encontró párrafos específicos, buscar todos los <p>
            for p in soup.find_all('p'):
                text = p.get_text(strip=True)
                if len(text) > 50:
                    paragraphs.append(text)

        text = " ".join(paragraphs[:3])
        
        if not text and not title:
            return {}

        if self.debug:
            st.write(f"Fecha encontrada para {url}: {fecha}")

        return {
            "content": f"{title}. {text}".strip(),
            "fecha": fecha,
            "title": title,
            "fecha_detectada": fecha != dt.date.today().isoformat()  # Indica si se encontró una fecha real
        }

    except Exception as e:
        st.error(f"Error al extraer contenido de {url}: {str(e)}")
        return {}

class AccurateFeeds:
    def __init__(self):
        self.scraper = WebScraper()
        self._setup_sidebar()
        
    def _setup_sidebar(self):
        st.sidebar.header("Opciones PoC")
        self.debug = st.sidebar.toggle("Debug", value=True)
        self.max_sources = st.sidebar.number_input("Máx. fuentes", 1, 100, 5)
        self.max_links = st.sidebar.number_input("Máx. enlaces por fuente", 1, 100, 12)
        self.threshold = st.sidebar.slider("Umbral relevancia", 0.0, 1.0, 0.55, 0.01)

        # Añadir filtro de fecha
        st.sidebar.markdown("---")
        st.sidebar.header("📅 Filtro temporal")
        self.fecha_desde = st.sidebar.date_input(
            "Mostrar artículos desde",
            dt.date.today() - dt.timedelta(days=7)  # Por defecto, última semana
        )
        
        # FAQ y Guía
        st.sidebar.markdown("---")
        st.sidebar.header("📖 Guía de Uso")
        
        with st.sidebar.expander("ℹ️ ¿Cómo funciona?"):
            st.markdown("""
            **Accurate_Feeds** analiza automáticamente contenido web para encontrar 
            artículos relevantes sobre blockchain y tecnologías relacionadas.

            1. Lee URLs desde una hoja de Google Sheets
            2. Extrae enlaces y contenido de cada fuente
            3. Analiza la relevancia usando IA
            4. Muestra los resultados más relevantes
            """)

        with st.sidebar.expander("🎯 Sobre el Score de Relevancia"):
            st.markdown("""
            El **score** (0-1) indica qué tan relevante es un artículo:
            - **> 0.8**: Muy relevante
            - **0.6-0.8**: Relevante
            - **< 0.6**: Poco relevante

            Se calcula usando:
            - Similitud semántica con temas clave
            - Análisis de contexto
            - Procesamiento de lenguaje natural
            """)

        with st.sidebar.expander("⚙️ Configuración"):
            st.markdown("""
            - **Máx. fuentes**: Número de URLs base a procesar
            - **Máx. enlaces**: Enlaces a analizar por fuente
            - **Umbral**: Score mínimo para considerar relevante
            - **Debug**: Muestra información detallada del proceso
            - **Fecha desde**: Filtrar artículos por fecha
            """)

    def process_sources(self) -> List[Dict]:
        urls = gsheet_read(SHEET_CONFIG["KEY"], SHEET_CONFIG["NAME"], SHEET_CONFIG["CREDS_PATH"])
        if not urls:
            st.error("No se encontraron URLs en la hoja.")
            return []

        results = []
        progress_bar = st.progress(0)
        status = st.empty()
        debug_container = st.empty()

        for i, base_url in enumerate(urls[:self.max_sources], 1):
            status.markdown(f"**Procesando fuente {i}/{self.max_sources}:** {base_url}")
            
            links = self.scraper.extract_article_links(base_url)[:self.max_links]
            if self.debug:
                st.write(f"Enlaces encontrados en {base_url}: {len(links)}")
            
            for url in links:
                content_data = self.scraper.extract_article_content(url)
                if content_data and content_data.get("content"):
                    embedding = self.scraper.model.encode(content_data["content"], convert_to_tensor=True)
                    similarities = util.cos_sim(embedding, self.scraper.temas_embeddings)
                    max_sim = float(similarities.max())
                    tema_index = int(similarities.argmax())  # ⬅️ que sea int

                    fecha_articulo = content_data["fecha"]  # ⬅️ ya es date

                    if max_sim >= self.threshold and fecha_articulo >= self.fecha_desde:
                        results.append({
                            "url": url,
                            "fecha": fecha_articulo.isoformat(),           # para mostrar/ordenar
                            "fecha_detectada": content_data["fecha_detectada"],  # ⬅️ añade el flag
                            "score": round(max_sim, 3),
                            "tema_detectado": temas[tema_index],
                            "titulo": content_data["title"],
                            "snippet": content_data["content"][:300]
                        })

            
            progress_bar.progress(i / self.max_sources)

        # Ordenar resultados por fecha (más recientes primero)
        results.sort(key=lambda x: x["fecha"], reverse=True)
        return results

def main():
    st.title("Accurate_Feeds")
    
    app = AccurateFeeds()
    
    st.markdown("""
    🔍 **Accurate_Feeds** es una herramienta de análisis automático de contenido web 
    especializada en blockchain y tecnologías relacionadas.
    
    Para comenzar, ajusta los parámetros en el sidebar y haz clic en "Iniciar proceso".
    """)

    with st.expander("📊 Parámetros Actuales"):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Máx. Fuentes", app.max_sources)
        with col2:
            st.metric("Máx. Enlaces/Fuente", app.max_links)
        with col3:
            st.metric("Umbral Relevancia", f"{app.threshold:.2f}")
        with col4:
            st.metric("Fecha desde", app.fecha_desde.strftime("%Y-%m-%d"))

    if st.button("🚀 Iniciar proceso"):
        with st.spinner("Procesando fuentes..."):
            results = app.process_sources()
            if results:
                st.success(f"✅ Se encontraron {len(results)} artículos relevantes")
                
                # Filtros
                col1, col2 = st.columns(2)
                with col1:
                    score_filter = st.slider("Filtrar por score mínimo", 0.0, 1.0, app.threshold)
                with col2:
                    fecha_filter = st.date_input("Filtrar desde fecha", app.fecha_desde)
                
                filtered_results = [
                    r for r in results 
                    if r['score'] >= score_filter and 
                    dt.datetime.strptime(r['fecha'], "%Y-%m-%d").date() >= fecha_filter
                ]
                
                # Mostrar resultados detallados
                # En la visualización de resultados
                for result in filtered_results:
                    fecha_icon = "📅" if result.get('fecha_detectada', False) else "⚠️"
                    st.markdown(f"""
                    ---
                    ### 📄 [{result['titulo']}]({result['url']})
                    - {fecha_icon} **Fecha:** {result['fecha']} {"(detectada)" if result.get('fecha_detectada', False) else "(fecha actual)"}
                    - 📊 **Score de relevancia:** {result['score']}
                    - 🏷️ **Tema detectado:** {result['tema_detectado']}
                    - 📝 **Extracto:**
                    > {result['snippet']}
                    """)
                
                # Vista en tabla
                st.subheader("📊 Vista en tabla")
                df = pd.DataFrame(filtered_results)
                st.dataframe(df.sort_values('fecha', ascending=False))
                
                # Estadísticas
                st.subheader("📈 Estadísticas")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Score Promedio", f"{df['score'].mean():.3f}")
                with col2:
                    st.metric("Artículos Encontrados", len(filtered_results))
                with col3:
                    st.metric("Días analizados", (dt.date.today() - fecha_filter).days)
            else:
                st.warning("⚠️ No se encontraron resultados relevantes")

if __name__ == "__main__":
    main()