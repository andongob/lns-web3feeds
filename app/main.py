# Aquí irá la lógica de visualización en Streamlit

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
import pandas as pd
from scripts.fetch_and_classify import read_urls, process_urls
from scripts.fetch_from_sources import process_sources

# Configuración
SHEET_KEY = "1krxzIvoV0LtURVHJLxqVHsKLacyOZspc7l_B4NFtAgs"
SHEET_NAME = "urls"
CREDENTIALS_PATH = "credentials_google_accurate_feeds.json"

st.set_page_config(page_title="Auto Content Feed", layout="wide")
st.title("📰 Accurate_Feeds")

# Tabs para diferentes métodos de extracción
tabs = st.tabs(["Manual (desde Google Sheet)", "Automático (detecta contenido relevante)"])

with tabs[0]:
    st.subheader("🔎 Clasificación manual desde URLs en la hoja de cálculo")
    if st.button("🔄 Actualizar desde hoja"):
        with st.spinner("Leyendo URLs y clasificando contenido..."):
            urls = read_urls(SHEET_KEY, SHEET_NAME, CREDENTIALS_PATH)
            df_manual = process_urls(urls)
            st.session_state['df_manual'] = df_manual

    if 'df_manual' in st.session_state:
        df = st.session_state['df_manual']
        filtro = st.selectbox("Filtrar por categoría:", ["todos"] + df['clasificacion'].unique().tolist())
        if filtro != "todos":
            df = df[df['clasificacion'] == filtro]
        st.dataframe(df, use_container_width=True)
    else:
        st.info("Haz clic en 'Actualizar desde hoja' para procesar las URLs.")

with tabs[1]:
    st.subheader("📡 Escaneo automático de fuentes web relevantes")
    if st.button("📥 Buscar noticias relevantes ahora"):
        with st.spinner("Buscando artículos recientes en fuentes configuradas..."):
            df_auto = process_sources(SHEET_KEY, SHEET_NAME, CREDENTIALS_PATH)
            st.session_state['df_auto'] = df_auto

    if 'df_auto' in st.session_state:
        df = st.session_state['df_auto'].copy()
        df['url'] = df['url'].apply(lambda x: f"[🔗 Ver artículo]({x})")
        st.markdown(df.to_markdown(index=False), unsafe_allow_html=True)

    else:
        st.info("Haz clic en 'Buscar noticias relevantes ahora' para lanzar el escaneo.")
