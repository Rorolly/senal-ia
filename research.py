"""Structured records from official API documents and reusable AI references."""
import datetime as dt
from hashlib import sha256
import re
from urllib.parse import urlencode

API = "APIs y precios"
LOCAL = "Modelos abiertos e IA local"
AGENTS = "Agentes y automatización"
EVAL = "Evaluaciones reproducibles"

COMMERCIAL = {
    "apache-2.0", "mit", "bsd-2-clause", "bsd-3-clause", "isc", "0bsd",
    "mpl-2.0", "gpl-2.0", "gpl-3.0", "agpl-3.0", "lgpl-2.1", "lgpl-3.0",
    "unlicense", "cc0-1.0", "cc-by-4.0", "cc-by-sa-4.0",
}
PIPELINES = {
    "text-generation": "generar o transformar texto",
    "image-text-to-text": "responder preguntas sobre imágenes y texto",
    "automatic-speech-recognition": "transcribir grabaciones",
    "image-to-image": "transformar imágenes",
    "text-to-image": "generar imágenes a partir de texto",
    "text-to-audio": "generar audio a partir de texto",
    "image-classification": "clasificar imágenes",
    "feature-extraction": "extraer representaciones para búsquedas o clasificación",
}


def date_iso(value):
    for fmt in ("%Y-%m-%d", "%b %d, %Y", "%B %d, %Y"):
        try:
            return dt.datetime.strptime(value.strip("* "), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def resource(label, url):
    return {"label": label, "url": url}


def official_item(source, title, url, published, **metadata):
    return dict(source=source, title=title, url=url, category="Noticias",
                summary=metadata.pop("summary", None), published=published,
                focus=[API], **metadata)


def api_reference(provider, base, rate):
    return official_item(provider, "Precios y límites · " + provider, base, None,
                         summary_es="Consulta las tarifas vigentes y los límites de la API del proveedor. Úsalo para estimar el coste mensual y dimensionar el volumen de consultas.",
                         kind="Tarifas y límites vigentes", resources=[resource("Límites oficiales", rate)],
                         practical="Estima el coste con tus tokens de entrada y salida por separado. Consulta en tu cuenta el nivel aplicable y prueba qué ocurre cuando recibe un 429.")


def retirement_rows(provider, ref, body):
    today = dt.datetime.now(dt.UTC).date().isoformat()
    seen = set()
    rows = []
    for line in body.splitlines():
        if not line.startswith("|"):
            continue
        cols = [re.sub(r"<[^>]+>", "", cell).strip() for cell in line.strip().strip("|").split("|")]
        openai = provider == "OpenAI API" and len(cols) == 5
        claude = provider == "Claude API" and len(cols) == 3
        if not (openai or claude):
            continue
        end = date_iso(cols[0])
        ids = re.findall(r"\x60([a-z0-9][a-z0-9._:-]*)\x60", cols[1], re.I)
        if not end or not ids or ids[0] in seen:
            continue
        seen.add(ids[0])
        start = date_iso(cols[4]) if openai else None
        replacement = cols[3 if openai else 2]
        replacement = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", replacement).replace(chr(96), "").strip()
        if replacement.strip("—- ") in {"", "N/A", "None"}:
            replacement = None
        label = "Retiro anunciado" if end >= today else "Fecha de retiro pasada"
        query = urlencode({"modelo": ids[0]})
        summary = f"{provider} indica el {end} como fecha de retiro de {ids[0]}."
        if replacement:
            summary += " El reemplazo indicado es " + replacement + "."
        rows.append(official_item(
            provider, f"{ids[0]} · {label.lower()}", f"{ref}?{query}", start,
            summary_es=summary, kind=label, deadline=end, affected=ids,
            replacement=replacement, resources=[resource("Calendario oficial de retiros", ref)],
            practical="Busca estos identificadores en configuración, código y uso de API. Si aparecen, prueba el reemplazo con ejemplos reales y verifica coste, latencia y formato de respuesta.",
        ))
    recent = sorted(rows, key=lambda row: row["deadline"], reverse=True)
    upcoming = sorted((row for row in recent if row["deadline"] >= today), key=lambda row: row["deadline"])
    return upcoming[:12] + [row for row in recent if row["deadline"] < today][:6]


def changelog_entries(provider, url, body):
    year = None
    published = None
    current = []
    groups = []
    for line in body.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            if published:
                groups.append((published, current))
            published, current = None, []
            heading = line.lstrip("# ").strip()
            if line.startswith("## "):
                found = re.search(r"20\d\d", heading)
                year = found.group() if found else None
            else:
                published = date_iso(heading) or (date_iso(f"{heading}, {year}") if year else None)
        elif published and line.strip():
            current.append(line.strip())
    if published:
        groups.append((published, current))
    entries = []
    for when, lines in groups:
        for line in lines:
            value = line.lstrip("*- ").strip()
            if len(value) < 45:
                continue
            if re.search(r"\b(rate limits?|requests per minute|tokens per minute|usage limits?|quota)\b", value, re.I):
                kind = "Límites de API"
            elif re.search(r"\b(pricing|price increase|price reduction|per million tokens)\b", value, re.I):
                kind = "Precios de API"
            elif re.search(r"\b(deprecated|retired|migration|breaking change)\b", value, re.I):
                kind = "Migraciones de API"
            else:
                continue
            if entries and len(entries) >= 12:
                return entries
            fingerprint = sha256(line.encode()).hexdigest()[:10]
            label = re.search(r"\[([^\]]{4,72})\]\(https?://", value)
            title = f"{kind} · {label.group(1) if label else provider}"
            entries.append(official_item(provider, title, f"{url}?entrada={fingerprint}", when,
                                         summary=value, kind=kind,
                                         resources=[resource("Registro oficial de cambios", url)],
                                         practical="Comprueba si el cambio se aplica a tu plan, modelo o endpoint. Repite una solicitud representativa y compara el resultado con tu configuración actual."))
    return entries


def model_entries(models):
    for model in models:
        tags = model.get("tags", [])
        model_id = model.get("id", "")
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", model_id):
            continue
        pipeline = PIPELINES.get(model.get("pipeline_tag"))
        license_id = next((tag[8:] for tag in tags if tag.startswith("license:")), None)
        if license_id in {"other", "unknown"}:
            license_id = None
        local = "gguf" in tags and model.get("gated") is False
        purpose = f"El catálogo de Hugging Face lo clasifica para {pipeline}." if pipeline else "Modelo publicado en Hugging Face. Consulta su ficha para identificar la tarea y las instrucciones de uso."
        if local:
            purpose += " La ficha ofrece un formato GGUF para probarlo en un motor local compatible."
        yield dict(source="Hugging Face Hub", title=model_id, url="https://huggingface.co/" + model_id,
                   category="Modelos", summary=None, published=model.get("lastModified"),
                   summary_es=purpose, focus=[LOCAL], local=local, license=license_id,
                   license_scope="Modelo", topics=tags[:12],
                   practical="Abre la ficha para elegir una variante, comprobar sus requisitos y medir el uso de memoria con una entrada pequeña.")


def guides():
    return [
        dict(
            source="Guías de Señal IA", title="Gemma 4 E2B · Funciona en local",
            url="https://ai.google.dev/gemma/docs/core", category="Modelos", summary=None, published=None,
            focus=[LOCAL], local=True, license="Apache-2.0", license_scope="Modelo",
            memory="2,9 GB de GPU/TPU para cargar los pesos Q4_0. El contexto y el motor requieren memoria adicional.",
            summary_es="Modelo multimodal de pesos disponibles para responder preguntas sobre texto e imágenes en un equipo compatible.",
            practical="Abre una imagen pequeña y pide una descripción de dos frases. Anota el consumo máximo de memoria para el tamaño de contexto que usarías.",
            resources=[resource("Ficha y variantes en Hugging Face", "https://huggingface.co/google/gemma-4-E2B-it")],
        ),
        dict(
            source="Guías de Señal IA", title="Qwen2.5 0.5B Instruct · Ollama",
            url="https://ollama.com/library/qwen2.5:0.5b", category="Modelos", summary=None, published=None,
            focus=[LOCAL], local=True, license="Apache-2.0", license_scope="Modelo",
            memory="La variante de Ollama ocupa 398 MB en disco. La memoria al ejecutarla depende del motor y del contexto.",
            summary_es="Modelo ligero para generar texto y hacer pruebas locales de clasificación, extracción o reformulación.",
            practical="Clasifica tres comentarios cortos con etiquetas positiva, neutra y negativa. Comprueba si devuelve una sola etiqueta y registra el uso máximo de memoria.",
            resources=[resource("Tarjeta y licencia del modelo", "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct")],
        ),
        dict(
            source="Guías de Señal IA", title="LangGraph · Flujos con aprobación humana",
            url="https://docs.langchain.com/oss/python/langgraph/interrupts", category="Proyectos emergentes",
            summary=None, published=None, focus=[AGENTS],
            summary_es="Permite construir flujos con estado, guardar el progreso y pausar un paso para pedir aprobación humana antes de continuar.",
            integrations="Python; guardado de estado de LangGraph. Las credenciales y accesos dependen de las herramientas que conectes.",
            permissions="La prueba propuesta usa memoria en el proceso y datos ficticios. No requiere cuentas de correo, claves de un LLM ni acceso a un CRM.",
            sample="Crea dos tickets de prueba: «Cambiar mi contraseña» y «Reembolsar el pedido 123». Pausa el segundo en una aprobación y verifica que solo se reanuda con confirmación.",
            practical="Comprueba si el estado se conserva entre la pausa y la reanudación y si un rechazo evita el paso siguiente.",
            result="Verificado con LangGraph 1.0.8: la consulta se clasificó directamente y el reembolso simulado se detuvo hasta recibir una decisión. Tanto aprobar como rechazar produjeron el resultado esperado.",
            resources=[resource("Código del proyecto", "https://github.com/langchain-ai/langgraph"),
                       resource("Script de la prueba", "/examples/langgraph_tickets.py")],
        ),
        dict(
            source="Guías de Señal IA", title="LM Evaluation Harness · Repetir una evaluación",
            url="https://github.com/EleutherAI/lm-evaluation-harness", category="Investigación",
            summary=None, published=None, focus=[EVAL],
            summary_es="Ejecuta conjuntos de pruebas de modelos de lenguaje con una configuración común y guarda resultados que puedas comparar.",
            sample="Elige diez ejemplos de HellaSwag, fija la versión del modelo y del conjunto de datos, y guarda el acierto y el comando. Repite con otro modelo usando la misma muestra.",
            practical="Usa la prueba corta para comprobar que tu entorno reproduce el procedimiento. Para comparar resultados publicados, usa la partición y configuración completas.",
            result="La línea base que siempre elige la primera opción acertó 1 de las primeras 10 filas de validación. El script comprueba el procedimiento con esa muestra.",
            resources=[resource("Configuración de HellaSwag", "https://github.com/EleutherAI/lm-evaluation-harness/tree/main/lm_eval/tasks/hellaswag"),
                       resource("Datos de evaluación", "https://huggingface.co/datasets/Rowan/hellaswag"),
                       resource("Script de la línea base", "/examples/hellaswag_sample.py")],
        ),
    ]
