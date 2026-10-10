# Accurate_Feeds

Scraper y clasificador ligero para detectar artículos relevantes sobre blockchain/Web3 a partir de una lista de URLs base (Google Sheets).
Interfaz en Streamlit con progreso, registros en vivo y filtros por fecha y score.

---

## Funciones

- Lectura de URLs base desde Google Sheets.
- Extracción de enlaces de artículos y contenido (título + primeros párrafos).
- Clasificación semántica con embeddings y similitud coseno.
- Detección de fecha del artículo (meta tags, `<time>`, clases comunes y patrón en la URL).
- UI con barra de progreso, logs por enlace, filtros y tabla.
- Cache del modelo para evitar recargas entre ejecuciones.

---

## Estructura

```
lns-accurate-feeds/
├─ app/
│  └─ main.py                 # UI Streamlit + orquestación
├─ scripts/
│  ├─ __init__.py
│  └─ fetch_from_sources.py   # utilidades (Google Sheets, heurística de enlaces, temas)
├─ requirements.txt
├─ .gitignore
└─ README.md
```

---

## Requisitos

- Python 3.12 (fijado en `.python-version`, que es lo que lee Render; `PYTHON_VERSION` en el panel tiene prioridad). `torch==2.2.2` no publica wheels para 3.13+.
- Dependencias recomendadas:
  ```
  streamlit==1.36.0
  sentence-transformers==2.7.0
  torch==2.3.1 --index-url https://download.pytorch.org/whl/cpu
  gspread==6.0.2
  google-auth==2.33.0
  beautifulsoup4==4.12.3
  requests==2.32.3
  pandas==2.2.2
  python-dateutil==2.9.0.post0
  urllib3==2.2.3
  ```

---

## Configuración de credenciales (Google Sheets)

El acceso se realiza con Service Account.

1. Google Cloud: habilita Sheets API y Drive API.
2. Crea una Service Account y descarga el JSON.
3. Comparte la hoja con el email de la Service Account.
4. No subas el JSON al repositorio. Añádelo a `.gitignore`.

Para despliegue en Streamlit Cloud usa Secrets; en local utiliza una ruta de archivo. El proyecto soporta ambas vías.

---

## Configuración de la aplicación

En `app/main.py`:

```python
SHEET_CONFIG = {
    "KEY": "TU_SHEET_ID",
    "NAME": "urls",
    "CREDS_PATH": "credentials_google_accurate_feeds.json"  # solo en local
}
```

Barra lateral:

- Máx. fuentes: número de URLs base a procesar.
- Máx. enlaces por fuente: límite de enlaces por dominio.
- Umbral de relevancia: score mínimo (0 a 1).
- Fecha desde: filtro temporal.

---

## Ejecución local

```bash
pip install -r requirements.txt
streamlit run app/main.py --server.fileWatcherType none
```

La primera ejecución puede tardar mientras se descarga el modelo. A partir de entonces se usa la cache (`@st.cache_resource`).

---

## Despliegue

### Streamlit Community Cloud

1. Sube el repo a GitHub.
2. Crea la app en Streamlit Cloud.
3. En Secrets añade:

```
[gcp_service_account]
type="service_account"
project_id="..."
private_key_id="..."
private_key="-----BEGIN PRIVATE KEY-----
...
-----END PRIVATE KEY-----
"
client_email="...@...iam.gserviceaccount.com"

[sheets]
sheet_key="TU_SHEET_ID"
sheet_name="urls"
```

4. (Opcional) `.streamlit/config.toml`:
```
[server]
fileWatcherType = "none"
```

### Render

Start command:
```
streamlit run app/main.py --server.port $PORT --server.address 0.0.0.0 --server.fileWatcherType none
```

Variables de entorno recomendadas para cache persistente del modelo:
```
HF_HOME=/var/data/hf_cache
TRANSFORMERS_CACHE=/var/data/hf_cache/transformers
SENTENCE_TRANSFORMERS_HOME=/var/data/hf_cache/sentence_transformers
```

---

## Flujo de datos

1. Lectura de hoja: `read_base_urls()` obtiene la columna A sin cabecera.
2. Scraping por fuente:
   - Descarga HTML con `requests` y reintentos.
   - Extrae `<a href>`; filtra por patrones de artículos.
3. Extracción de contenido:
   - Título (`<title>` o `<h1>`).
   - Primeros párrafos significativos.
   - Fecha por orden de confianza: meta tags (`article:published_time`, `datePublished`, etc.), `<time datetime>`, clases comunes, patrón `YYYY/MM/DD` o `YYYY-MM-DD` en la URL. Si no se detecta, usa la fecha actual y se marca como no detectada.
4. Embeddings y score:
   - Embedding del texto del artículo.
   - Similitud coseno contra embeddings de la lista de temas.
   - Se queda el máximo score por tema; si supera el umbral, se considera relevante.
5. Presentación y filtros en UI.

---

## Modelos de Machine Learning

### Qué modelo se usa

- `sentence-transformers/all-MiniLM-L6-v2`
  - Longitud del embedding: 384 dimensiones.
  - Entrenado para similitud semántica a nivel de frase/oración.
  - Rápido en CPU, ideal para PoC y despliegues ligeros.

### Por qué este modelo

- Compromiso equilibrado entre calidad y velocidad.
- Latencias bajas sin GPU.
- Tamaño reducido que acelera descarga y cold start.
- Rendimiento sólido para tareas de búsqueda semántica y clasificación por similitud.

### Cómo funciona la clasificación

1. Se define un conjunto de temas de referencia (lista de strings).
2. Se calculan embeddings de los temas una sola vez.
3. Para cada artículo:
   - Se obtiene su embedding.
   - Se calcula la similitud coseno entre el embedding del artículo y el embedding de cada tema.
   - Se toma el score máximo:
     ```
     score = max( cos(emb_articulo, emb_tema_i) )
     ```
   - Si `score >= umbral`, el artículo se considera relevante y se etiqueta con el tema de mayor similitud.

La similitud coseno mide el ángulo entre vectores normalizados. Valores cercanos a 1 indican alta similitud semántica; 0 implica ortogonalidad; negativos indican disimilitud.

### Decisiones de diseño

- Mean pooling y normalización integradas en `SentenceTransformer`.
- Texto limitado a los primeros párrafos para reducir latencia y ruido.
- Umbral por defecto 0.55–0.65; ajústalo según precisión/recobrado deseados.

### Alternativas y extensiones

- Modelos más grandes: `all-MiniLM-L12-v2`.
- Multilingüe: `paraphrase-multilingual-MiniLM-L12-v2`.
- Modelos e5-small/e5-base para retrieval.
- Entrenamiento fino con datos históricos para ajustar por dominio.

---

## Personalización

- Añadir temas: edita `temas` en `scripts/fetch_from_sources.py`.
- Ampliar heurística de enlaces: patrones por dominio en `es_enlace_articulo` y lista negra si es necesario.
- Umbral por dominio: tabla `{dominio: umbral}` aplicada tras el cálculo de similitud.

---

## Buenas prácticas de rendimiento

- Limitar fuentes y enlaces por fuente durante el PoC.
- Timeouts de red y reintentos.
- User-Agent explícito.
- Cache de modelo con `@st.cache_resource`.
- Texto truncado a 2–3 párrafos para acelerar embeddings.

---

## Resolución de problemas

- Streamlit y torch: usar `--server.fileWatcherType none`.
- Error de fecha tipo "module is not callable": usar `datetime.datetime(...)`, no `dt(...)`.
- Hoja inaccesible: revisar `SHEET_KEY`, `SHEET_NAME` y compartir con la Service Account.
- Git push pide contraseña: usar Personal Access Token o SSH.
- Cold start lento: normal por descarga del modelo; usar cache persistente en Render.

---

## Seguridad

- No subir JSON de credenciales al repositorio.
- Usar Secrets (Streamlit Cloud) o variables de entorno (Render).
- Rotar claves si se incluyeron en commits anteriores.

---

## Licencia

MIT.
