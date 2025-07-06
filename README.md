# Accurate Feeds

Este proyecto automatiza la **detección, clasificación y visualización de noticias y artículos relevantes** sobre el ecosistema **Web3, blockchain y tecnologías descentralizadas**. Extrae información desde fuentes fiables, seleccionadas y configurables, y ayuda a estar siempre al día sin perder tiempo navegando manualmente entre decenas de webs.

**Accurate Feeds** está diseñado para analistas, dinamizadores de comunidad, divulgadores y cualquier persona interesada en seguir la actualidad de Web3 y blockchain. Proporciona una interfaz sencilla y visual basada en Streamlit, que permite filtrar, clasificar y exportar contenidos clave.

---

## Objetivo del proyecto

- Detectar y reunir automáticamente **noticias, artículos, recursos y tendencias** sobre Web3, blockchain, criptomonedas, DeFi, NFT, DAOs y tecnologías asociadas.
- Filtrar y clasificar los resultados por **relevancia semántica** (no solo por coincidencia de palabras clave), facilitando la curación de contenidos.
- Visualizar el resultado en una **interfaz Streamlit** accesible desde cualquier navegador.
- Permitir la exportación y distribución (por email, CSV, etc.) de las noticias seleccionadas como más útiles o impactantes.

---

## ¿Qué resuelve?

- Evita el rastreo manual diario de docenas de webs y fuentes de noticias.
- Centraliza y **filtra el flujo informativo**, resaltando solo lo relevante para la comunidad Web3/blockchain.
- Ahorra tiempo y mejora la toma de decisiones, manteniendo a tu equipo o comunidad siempre informados.
- **Personalizable:** puedes ajustar las fuentes y los temas de interés en cualquier momento.

---

## ¿Cómo funciona?

1. Configuras las fuentes de información (URLs) y los temas clave que te interesan.
2. Accurate Feeds escanea periódicamente las fuentes, extrae los contenidos más recientes y filtra por relevancia.
3. Te muestra una selección priorizada en una app Streamlit, lista para ser consultada, compartida o exportada.

---

## Estructura del proyecto

```
accurate-feeds/
├── app/
│   └── main.py                  # Interfaz Streamlit con pestañas
├── scripts/
│   ├── fetch_and_classify.py    # Clasificación manual (modelo zero-shot)
│   ├── fetch_from_sources.py    # Extracción automática + detección semántica
│   └── email_sender.py          # Envío de resumen por correo
├── credentials_google_accurate_feeds.json
├── requirements.txt
├── README.md
```

---

## Requisitos técnicos

- Python 3.10 (recomendado)
- Cuenta de Google Cloud (puedes usar una gratuita, dentro de los límites razonables)
- Hoja de cálculo Google Sheets compartida con una cuenta de servicio
- Navegador moderno (Chrome, Firefox, Edge...)

> ⚠️ Si tu organización no permite cuentas de servicio externas, deberás solicitar acceso manual al administrador.

---

## Instalación paso a paso

### 1. Crear y activar el entorno virtual

```bash
python3.10 -m venv accurate-feeds
source accurate-feeds/bin/activate
```

### 2. Instalar las dependencias necesarias

```bash
pip install -r requirements.txt
pip install sentence-transformers tabulate
```

### 3. Configurar acceso a Google Sheets

- Crea un proyecto en [Google Cloud Console](https://console.cloud.google.com)
- Activa las APIs de Google Sheets y Google Drive
- Crea una cuenta de servicio y descarga el archivo JSON
- Renombra el archivo a: `credentials_google_accurate_feeds.json`
- Comparte la hoja de cálculo con el email de la cuenta de servicio

---

## Formato de la hoja de Google Sheets

Nombre de la pestaña: `urls`

| url         |
| ----------- |
| https://... |
| https://... |

Estas URLs serán las **fuentes base** desde donde se extraerán artículos y noticias.

---

## Problemas resueltos durante el desarrollo

| Problema                                                   | Solución                                                                      |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `ModuleNotFoundError: transformers`                      | Instalar dentro del entorno virtual con `pip install transformers`           |
| `torch.classes RuntimeError` al usar PyTorch y Streamlit | Solucionado al usar Python 3.10 y desactivar watcher de Streamlit              |
| `KeyError: 'clasificacion'`                              | Sucede cuando la hoja está vacía o mal estructurada                          |
| Streamlit usa entorno incorrecto                           | Lanzar con:`accurate-feeds/bin/python -m streamlit run app/main.py`          |
| `tabulate` no instalado para `df.to_markdown()`        | Instalar con:`pip install tabulate`                                          |
| No se detectaban artículos relevantes                     | Se mejoró el scraping y se pasó a embeddings semánticos (no clasificación) |


---

## Pasos para crear un archivo de credenciales Google (cuenta de servicio)

### 1. Ve a Google Cloud Console

* Entra en [https://console.cloud.google.com/](https://console.cloud.google.com/)
* Inicia sesión con la cuenta de Google que quieres usar para tu nuevo proyecto.

---

### 2. Crea un nuevo proyecto (o elige uno existente)

* Arriba a la izquierda, haz clic en el  selector de proyectos .
* Haz clic en " Nuevo Proyecto ", ponle nombre (ej: `accurate-feeds`) y créalo.

---

### 3. Activa las APIs necesarias

* Ve a "APIs y servicios" > "Biblioteca"
* Busca y activa:
  * Google Drive API
  * Google Sheets API

---

### 4. Crea una cuenta de servicio

* Ve a "IAM y administración" > "Cuentas de servicio"
* Haz clic en " Crear cuenta de servicio "
* Ponle un nombre, ej: `accurate-feeds-bot`
* Clic en " Crear y continuar "
* No es necesario añadir roles extra para este caso, pero puedes poner “Editor” o “Propietario” para pruebas.
* Siguiente > Hecho

---

### 5. Genera y descarga el archivo de credenciales

* Busca tu nueva cuenta de servicio en la lista.
* Haz clic en el email de la cuenta.
* Ve a la pestaña " Claves " o " Keys "
* Clic en " Añadir clave " > " Crear clave nueva "
* Elige JSON y descarga el archivo.

Renómbralo si quieres, por ejemplo:

`credentials_google_accurate_feeds.json`

---

### 6. Comparte tu Google Sheet con el email de la cuenta de servicio

* Abre tu hoja de Google Sheets donde pondrás las URLs.
* Clic en “Compartir”.
* Pega el email de la cuenta de servicio (sale en el JSON y en la consola, algo así como `accurate-feeds-bot@tu-proyecto.iam.gserviceaccount.com`)
* Da acceso de “Editor” o “Lector” según tu flujo.

---

### 7. Coloca el archivo JSON en tu proyecto

* Ponlo en la carpeta raíz de tu proyecto (donde lo espera tu script Python).

---

## ¡Arrancar el proyecto!


streamlit run app/main.py

---

### ¿Dudas habituales?

* ¿El archivo .json es sensible?

  Sí, es privado. No lo subas a GitHub ni a repos públicos.
* ¿Y si quiero usar otra cuenta?

  Solo repite los pasos con la cuenta y proyecto adecuados.
* ¿No me deja ver la hoja?

  Asegúrate de haber compartido la hoja con el email de la cuenta de servicio, no con tu email personal.


## ¿Cómo se usa?

### Lanzar la app en servidor local

```bash
accurate-feeds/bin/python -m streamlit run app/main.py
```

Esto abrirá la aplicación en tu navegador en `http://localhost:8501`

### Opciones dentro de la app:

- Manual: leer las URLs de la hoja de cálculo y clasificarlas.
- Automático: escanear las webs e identificar artículos relevantes usando análisis semántico.

### Enviar resultados por correo (opcional):

```python
from scripts.email_sender import enviar_email
enviar_email(df, ["equipo@ejemplo.com"], "tu_email@gmail.com", "tu_clave_app")
```

---

## Automatizar con cron

Puedes ejecutar el procesamiento varias veces al día:

```bash
0 8,11,13,16 * * * /ruta/a/accurate-feeds/bin/python scripts/fetch_from_sources.py
```

---

## Créditos

Desarrollado por [lanavajasuiza.tech](https://lanavajasuiza.tech) como herramienta para la curación inteligente de noticias y recursos en el ecosistema Web3 y blockchain.

---
