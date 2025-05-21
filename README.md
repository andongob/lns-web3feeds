# TGN Feeds

Este proyecto automatiza la **detección y visualización de contenido relevante** en base a temas clave definidos por el equipo. Utiliza URLs de referencia que el equipo incorpora en una hoja de Google Sheets y permite tanto una extracción manual como un escaneo automático de artículos relevantes. 

**TGN Feeds** es la herramienta diseñada para los dinamizadores de la plataforma The Glocal Network. Te permite estar siempre al día con noticias, recursos y artículos relevantes para tus comunidades, sin tener que navegar entre decenas de webs. Solo con las palabras clave que te importan.

## Objetivo del proyecto

- Detectar noticias o artículos recientes en páginas web confiables que estén relacionadas con **empleo, emprendimiento, juventud, innovación, economía social**, etc.
- Clasificarlos o marcarlos como relevantes mediante comparación semántica (no por coincidencia literal).
- Visualizarlos desde una interfaz Streamlit usable por cualquier miembro del equipo.
- Exportar, filtrar o enviar por correo las noticias detectadas como más útiles.

---

## ¿Qué resuelve?

- Evita que el equipo pierda tiempo escaneando manualmente decenas de webs.
- Permite que las noticias lleguen filtradas por interés temático.
- Todo en una herramienta accesible y reutilizable sin depender de grandes infraestructuras.

* Ahorra tiempo: no más búsquedas manuales.
* Mayor impacto: comparte contenido útil y validado con tus comunidades.
* Actualización constante: detecta automáticamente nuevos artículos relacionados con tus temas.
* Personalizable: cada dinamizador puede ajustar las fuentes o palabras clave.

---



### ¿Cómo funciona?

1. Configuras las webs a vigilar y los temas clave.
2. TGN Feeds escanea automáticamente el contenido más reciente.
3. Te muestra lo que realmente importa, y puedes compartirlo directamente.

---

## Estructura del proyecto

```
auto_content_streamlit/
├── app/
│   └── main.py                  # Interfaz Streamlit con pestañas
├── scripts/
│   ├── fetch_and_classify.py    # Clasificación manual (modelo zero-shot)
│   ├── fetch_from_sources.py    # Extracción automática + detección semántica
│   └── email_sender.py          # Envío de resumen por correo
├── credentials_google_auto_content_feed.json
├── requirements.txt
├── README.md
```

---

## Requisitos técnicos

- Python 3.10 (preferido)
- Cuenta de Google Cloud (gratuita, sin coste por uso si se permanece dentro de cuotas razonables)
- Hoja de cálculo de Google Sheets compartida con una cuenta de servicio
- Navegador moderno

> ⚠️ Si tu organización no permite cuentas de servicio externas, necesitarás que un administrador acepte manualmente el acceso a la hoja.

---

## Instalación paso a paso

### 1. Crear y activar entorno virtual

```bash
python3.10 -m venv auto_content_streamlit
source auto_content_streamlit/bin/activate
```

### 2. Instalar dependencias necesarias

```bash
pip install -r requirements.txt
pip install sentence-transformers tabulate
```

### 3. Configurar acceso a Google Sheets

- Crear un proyecto en [Google Cloud Console](https://console.cloud.google.com)
- Activar APIs de Google Sheets y Drive
- Crear una cuenta de servicio y descargar el archivo JSON
- Renombrar el archivo a: `credentials_google_auto_content_feed.json`
- Compartir la hoja con el email de esa cuenta de servicio

---

## 📋 Formato de la hoja de Google Sheets

Nombre de la pestaña: `urls`

| url         |
| ----------- |
| https://... |
| https://... |

Estas URLs serán las fuentes base desde donde se extraerán artículos.

---

## Problemas resueltos durante el desarrollo

| Problema                                                   | Solución                                                                      |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `ModuleNotFoundError: transformers`                      | Instalar dentro del entorno virtual con `pip install transformers`           |
| `torch.classes RuntimeError` al usar PyTorch y Streamlit | Solucionado al usar Python 3.10 y desactivar watcher de Streamlit              |
| `KeyError: 'clasificacion'`                              | Sucede cuando la hoja está vacía o mal estructurada                          |
| Streamlit usa entorno incorrecto                           | Lanzar con:`auto_content_streamlit/bin/python -m streamlit run app/main.py`  |
| `tabulate` no instalado para `df.to_markdown()`        | Instalar con:`pip install tabulate`                                          |
| No se detectaban artículos relevantes                     | Se mejoró el scraping y se pasó a embeddings semánticos (no clasificación) |

---

## ¿Cómo se usa?

### Lanzar la app en servidor local

```bash
auto_content_streamlit/bin/python -m streamlit run app/main.py
```

Esto abrirá la aplicación en tu navegador en `http://localhost:8501`

### Opciones dentro de la app:

- **Manual:** leer las URLs de la hoja de cálculo y clasificarlas.
- **Automático:** escanear las webs e identificar artículos relevantes usando semántica.

### Enviar resultados por correo (opcional):

```python
from scripts.email_sender import enviar_email
enviar_email(df, ["equipo@ejemplo.com"], "tu_email@gmail.com", "tu_clave_app")
```

---

## Automatizar con cron

Puedes ejecutar el procesamiento varias veces al día:

```bash
0 8,11,13,16 * * * /ruta/a/auto_content_streamlit/bin/python scripts/fetch_from_sources.py
```

---

## Créditos

Desarrollado por [Ana Ndongo](https://lanavajasuiza.tech) como herramienta de innovación tecnológica para dinamización de comunidades (Urbegi / TGN).

---
