# Accurate_Feeds

Aplicación en Python para descubrir y clasificar artículos relevantes sobre blockchain y Web3 a partir de una lista de URLs base almacenada en Google Sheets. La interfaz está construida con Streamlit y el núcleo del procesamiento se apoya en `sentence-transformers` para puntuar relevancia semántica.

## Qué hace

- Lee URLs base desde una hoja de Google Sheets.
- Descubre enlaces candidatos a artículo mediante heurísticas por patrón.
- Extrae título, fecha estimada/publicada y fragmento de contenido.
- Calcula embeddings y asigna score + tema más cercano.
- Muestra resultados filtrables por score y fecha en una UI de Streamlit.
- Expone logs de ejecución cuando el modo `Debug` está activo.

## Arquitectura actual

Tras el refactor, el proyecto queda separado en UI, configuración, clientes externos y servicios de dominio:

```text
lns-web3feeds/
├─ app/
│  └─ main.py
├─ src/
│  └─ accurate_feeds/
│     ├─ clients/
│     │  ├─ http_client.py
│     │  └─ sheets_client.py
│     ├─ constants/
│     │  └─ topics.py
│     ├─ services/
│     │  ├─ article_extractor.py
│     │  ├─ classifier.py
│     │  ├─ date_parser.py
│     │  ├─ link_discovery.py
│     │  └─ pipeline.py
│     ├─ config.py
│     └─ models.py
├─ scripts/
│  └─ fetch_from_sources.py
├─ requirements.txt
└─ README.md
```

### Responsabilidades por módulo

- `app/main.py`: UI de Streamlit, lectura de inputs, carga cacheada del pipeline y render de resultados.
- `src/accurate_feeds/config.py`: carga de configuración desde variables de entorno o `st.secrets`.
- `src/accurate_feeds/clients/http_client.py`: cliente HTTP con headers y reintentos.
- `src/accurate_feeds/clients/sheets_client.py`: lectura de URLs base desde Google Sheets.
- `src/accurate_feeds/services/link_discovery.py`: heurísticas para detectar enlaces tipo artículo.
- `src/accurate_feeds/services/article_extractor.py`: extracción de título, texto y fecha.
- `src/accurate_feeds/services/date_parser.py`: parsing de fecha desde HTML o URL.
- `src/accurate_feeds/services/classifier.py`: scoring semántico contra la taxonomía de temas.
- `src/accurate_feeds/services/pipeline.py`: orquestación end-to-end.
- `src/accurate_feeds/models.py`: modelos `Article` y `ScoredArticle`.

## Flujo de procesamiento

1. `SheetsClient` lee la columna A de la hoja configurada.
2. `HttpClient` descarga el HTML de cada fuente.
3. `link_discovery.extract_article_links()` filtra anchors que parecen artículos.
4. `ArticleExtractor` obtiene título, primeros párrafos y fecha.
5. `SemanticClassifier` calcula el embedding del artículo y lo compara con los temas definidos en `topics.py`.
6. `FeedPipeline` filtra por score mínimo y fecha mínima.
7. Streamlit renderiza tarjetas, tabla y métricas.

## Requisitos

- Python 3.11 o superior
- Dependencias definidas en [requirements.txt](/home/andongob/Documentos/LNS/LNS_WEB_APP/lns-web3feeds/requirements.txt)

Dependencias principales:

```text
streamlit==1.35.0
sentence-transformers==2.7.0
transformers==4.41.1
torch==2.2.2
pandas==2.2.2
requests==2.32.2
beautifulsoup4==4.12.3
gspread==6.0.0
oauth2client==4.1.3
python-dateutil==2.9.0.post0
```

## Configuración

La aplicación soporta configuración por variables de entorno y por `st.secrets`.

### Variables de entorno

```bash
SHEET_KEY="TU_SHEET_ID"
SHEET_NAME="urls"
GOOGLE_CREDS_PATH="credentials_google_accurate_feeds.json"
MODEL_NAME="all-MiniLM-L6-v2"
REQUEST_TIMEOUT="8"
VERIFY_SSL="false"
```

Notas:

- `SHEET_KEY` tiene un valor por defecto en código para la PoC actual, pero conviene sobreescribirlo fuera del repositorio.
- `SHEET_NAME` por defecto es `urls`.
- `GOOGLE_CREDS_PATH` apunta al JSON de la Service Account en local.
- `VERIFY_SSL=false` mantiene el comportamiento actual; para endurecer el entorno, actívalo y corrige los certificados de origen si hace falta.

### Streamlit Secrets

El código actual busca estas claves:

```toml
[sheets]
sheet_key = "TU_SHEET_ID"
sheet_name = "urls"
creds_path = "credentials_google_accurate_feeds.json"

[model]
name = "all-MiniLM-L6-v2"

[http]
timeout = "8"
verify_ssl = "false"
```

## Credenciales de Google Sheets

El acceso se realiza con Service Account.

1. Habilita Google Sheets API y Google Drive API en Google Cloud.
2. Crea una Service Account.
3. Descarga el JSON de credenciales.
4. Comparte la hoja con el email de la Service Account.
5. No subas ese JSON al repositorio.

En local, usa `GOOGLE_CREDS_PATH`. En despliegue, lo correcto es inyectar secretos y no mantener el archivo en el árbol del proyecto.

## Ejecución local

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/main.py --server.fileWatcherType none
```

La primera ejecución puede tardar por la descarga del modelo.

## Uso de la interfaz

En la barra lateral puedes ajustar:

- `Debug`: muestra logs del pipeline.
- `Máx. fuentes`: cuántas URLs base procesar.
- `Máx. enlaces por fuente`: recorte por dominio/fuente.
- `Umbral relevancia`: score mínimo para aceptar un artículo.
- `Mostrar articulos desde`: fecha mínima de publicación.

Al ejecutar:

- La app muestra progreso por fuente.
- Si `Debug` está activo, enseña eventos y errores del pipeline.
- Los resultados se pueden volver a filtrar por score y fecha.

## Modelo de clasificación

Modelo por defecto:

- `all-MiniLM-L6-v2`

Estrategia:

1. Se define una lista fija de temas en `src/accurate_feeds/constants/topics.py`.
2. Se calculan embeddings de esos temas una sola vez al cargar el pipeline.
3. Cada artículo se compara con esa base mediante similitud coseno.
4. Se conserva el score máximo y el tema asociado.

Este enfoque es rápido y adecuado para PoC, pero no sustituye un clasificador entrenado con datos propios.

## Personalización

### Añadir o cambiar temas

Edita:

- [src/accurate_feeds/constants/topics.py](/home/andongob/Documentos/LNS/LNS_WEB_APP/lns-web3feeds/src/accurate_feeds/constants/topics.py)

### Ajustar heurísticas de descubrimiento

Edita:

- [src/accurate_feeds/services/link_discovery.py](/home/andongob/Documentos/LNS/LNS_WEB_APP/lns-web3feeds/src/accurate_feeds/services/link_discovery.py)

### Ajustar extracción de contenido o fecha

Edita:

- [src/accurate_feeds/services/article_extractor.py](/home/andongob/Documentos/LNS/LNS_WEB_APP/lns-web3feeds/src/accurate_feeds/services/article_extractor.py)
- [src/accurate_feeds/services/date_parser.py](/home/andongob/Documentos/LNS/LNS_WEB_APP/lns-web3feeds/src/accurate_feeds/services/date_parser.py)

## Limitaciones conocidas

- La detección de enlaces es heurística y puede dejar fuera artículos válidos o incluir enlaces no deseados.
- La extracción de contenido depende de HTML poco uniforme entre medios.
- Si no se detecta fecha, se usa la fecha actual como fallback y el resultado se marca como `estimada`.
- El pipeline es secuencial; con muchas fuentes puede ser lento.
- `scripts/fetch_from_sources.py` sigue existiendo como módulo legado y todavía no está consolidado con la nueva arquitectura.
- La aplicación todavía depende de un archivo de credenciales local si no se configura `st.secrets`.

## Rendimiento

- El modelo se cachea con `@st.cache_resource`.
- El contenido se limita a los primeros párrafos significativos.
- El cliente HTTP usa reintentos automáticos para códigos transitorios.
- Para PoC, conviene mantener bajo `Máx. fuentes` y `Máx. enlaces por fuente`.

## Verificación básica

Para validar sintaxis:

```bash
python3 -m py_compile app/main.py
python3 -m py_compile src/accurate_feeds/config.py src/accurate_feeds/models.py
python3 -m py_compile src/accurate_feeds/clients/http_client.py src/accurate_feeds/clients/sheets_client.py
python3 -m py_compile src/accurate_feeds/services/article_extractor.py src/accurate_feeds/services/classifier.py
python3 -m py_compile src/accurate_feeds/services/date_parser.py src/accurate_feeds/services/link_discovery.py src/accurate_feeds/services/pipeline.py
```

## Problemas frecuentes

- `No se encontraron resultados relevantes`: baja el umbral o amplía el rango de fechas.
- Error leyendo la hoja: revisa `SHEET_KEY`, `SHEET_NAME`, permisos de la Service Account y ruta del JSON.
- Arranque lento: normal en el primer uso por descarga del modelo.
- Problemas SSL: el comportamiento actual permite `VERIFY_SSL=false`; si activas verificación, asegúrate de que los certificados remotos sean válidos.

## Seguridad

- No subas el JSON de credenciales.
- No mantengas secretos en `app/main.py`.
- Usa variables de entorno o `st.secrets`.
- Si un secreto se versionó o compartió, rótalo.

## Siguientes pasos recomendados

- Consolidar o retirar `scripts/fetch_from_sources.py`.
- Añadir tests para `date_parser`, `link_discovery` y `pipeline`.
- Mover credenciales fuera del árbol del repositorio.
- Añadir persistencia de resultados y observabilidad más estructurada.
