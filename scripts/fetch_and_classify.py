# Aquí irá el script que conecta con Google Sheets, hace scraping y clasificación

import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pandas as pd
import requests
from bs4 import BeautifulSoup
from transformers import pipeline
import datetime

# Configuración del modelo zero-shot
classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")

# Temáticas posibles
temas = ["blockchain",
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
    "innovación tecnológica"]

# Leer datos desde Google Sheets
def read_urls(sheet_key, sheet_name, credentials_path):
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = ServiceAccountCredentials.from_json_keyfile_name(credentials_path, scope)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(sheet_key).worksheet(sheet_name)
    urls = sheet.col_values(1)[1:]  # Ignorar encabezado
    return urls

# Extraer contenido de una URL
def extract_content(url):
    try:
        response = requests.get(url, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.title.string if soup.title else ""
        paragraph = soup.find("p").get_text() if soup.find("p") else ""
        return f"{title}. {paragraph}"
    except Exception as e:
        return ""

# Clasificar contenido
def classify_content(text):
    if not text.strip():
        return "sin clasificar"
    result = classifier(text, temas)
    return result["labels"][0] if result else "sin clasificar"

# Generar dataframe procesado
def process_urls(urls):
    data = []
    for url in urls:
        contenido = extract_content(url)
        categoria = classify_content(contenido)
        data.append({
            "url": url,
            "contenido": contenido[:300],
            "clasificacion": categoria,
            "fecha": datetime.datetime.now().isoformat(timespec='minutes')
        })
    return pd.DataFrame(data)