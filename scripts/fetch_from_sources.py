# --- scripts/fetch_from_sources.py ---
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
import requests
from bs4 import BeautifulSoup
from sentence_transformers import SentenceTransformer, util
import datetime
from urllib.parse import urljoin

# Cargar modelo de embeddings
model = SentenceTransformer('all-MiniLM-L6-v2')

# Lista de temas como base para comparación semántica
temas = [
    "blockchain",
    "Web3",
    "criptomonedas",
    "bitcoin",
    "ethereum",
    "NFT",
    "DeFi",
    "contratos inteligentes",
    "DAO",
    "tokenización",
    "identidad digital",
    "seguridad",
    "regulación",
    "trading",
    "tokenomics",
    "minería",
    "staking",
    "metaverso",
    "gaming Web3",
    "economía descentralizada",
    "DAO governance",
    "wallets",
    "interoperabilidad",
    "privacidad",
    "proyectos Web3",
    "tendencias cripto",
    "airdrops",
    "finanzas descentralizadas",
    "Web3 social",
    "infraestructura blockchain",
    "block explorers",
    "innovación tecnológica"
]


# Convertir temas a embeddings
temas_embeddings = model.encode(temas, convert_to_tensor=True)

# Leer URLs base desde Google Sheets
def read_base_urls(sheet_key, sheet_name, credentials_path):
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_path, scope)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(sheet_key).worksheet(sheet_name)
    urls = sheet.col_values(1)[1:]  # Ignora encabezado
    return urls

def es_enlace_articulo(href):
    href = href.lower()

    # Patrones generales y por año, típicos de artículos
    patrones_generales = [
        "/noticia", "/berria", "/actualidad", "/articulo", "/blog", "/news", "/post", "/article", "/stories",
        "/2022", "/2023", "/2024", "/2025", "/2021", "/2020"
    ]

    # Patrones para medios y recursos Web3/cripto concretos
    portales = {
        "coindesk.com": ["/story", "/article", "/business", "/markets", "/policy"],
        "cointelegraph.com": ["/news", "/magazine", "/press-releases", "/education", "/analysis"],
        "decrypt.co": ["/news", "/article", "/explainers"],
        "theblock.co": ["/post", "/research", "/news"],
        "blog.chain.link": ["/", "/?p="],  # En Chainlink Blog, la mayoría de links fuera de la home son posts
        "web3.university": ["/articles", "/blog"],
        "messari.io": ["/article", "/research", "/report"],
        "vitalik.eth.limo": ["/", "/#"],  # Suele tener posts como fragmentos o en la raíz
        # Añade más según patrones detectados
    }

    # Si la URL contiene algún patrón general
    if any(p in href for p in patrones_generales):
        return True

    # Por cada portal, si el dominio está en la URL y contiene uno de sus patrones de artículos
    for portal, patterns in portales.items():
        if portal in href and any(p in href for p in patterns):
            return True

    # Algunos portales científicos (arxiv, scholar) suelen tener '/abs/', 'pdf', 'search' o 'article'
    if "arxiv.org" in href and ("/abs/" in href or ".pdf" in href):
        return True
    if "scholar.google.com" in href and "/scholar?" in href:
        return True
    if "mit.edu" in href and ("/publication" in href or "/news" in href):
        return True

    # Caso especial: Whitepapers o pdfs
    if href.endswith('.pdf'):
        return True

    return False


# Obtener enlaces de artículos desde una URL base
def extract_article_links(base_url):
    try:
        response = requests.get(base_url, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        article_links = set()
        for a in soup.find_all("a", href=True):
            href = a['href']
            if href.startswith("#") or href.startswith("mailto:"):
                continue
            if es_enlace_articulo(href):
                full_url = urljoin(base_url, href)
                article_links.add(full_url)
        return list(article_links)
    except Exception:
        return []

# Extraer contenido de un artículo individual
def extract_article_content(url):
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.title.string.strip() if soup.title else ""
        paragraphs = soup.find_all("p")
        texto = " ".join(p.get_text() for p in paragraphs[:3])
        return f"{title}. {texto}"
    except:
        return ""

# Evaluar relevancia semántica con respecto a los temas
def es_relevante(texto, umbral=0.5):
    if not texto.strip():
        return False
    embedding_texto = model.encode(texto, convert_to_tensor=True)
    similitudes = util.cos_sim(embedding_texto, temas_embeddings)
    max_similitud = float(similitudes.max())
    return max_similitud >= umbral

# Procesar múltiples fuentes y detectar relevancia

def process_sources(sheet_key, sheet_name, credentials_path):
    base_urls = read_base_urls(sheet_key, sheet_name, credentials_path)
    resultados = []
    for base in base_urls:
        enlaces = extract_article_links(base)
        for url in enlaces:
            contenido = extract_article_content(url)
            if es_relevante(contenido):
                resultados.append({
                    "url": url,
                    "contenido": contenido[:300],
                    "relevante": True,
                    "fecha": datetime.datetime.now().isoformat(timespec='minutes')
                })
    return pd.DataFrame(resultados)

# Uso manual:
# df = process_sources("SHEET_ID", "urls", "credentials_google_auto_content_feed.json")
# df.to_csv("relevantes.csv", index=False)
