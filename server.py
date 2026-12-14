"""Señal IA. Start with python server.py."""
import argparse
import concurrent.futures
import datetime as dt
import email.utils
import gzip
from hashlib import sha256
import html
import http.client
import json
import os
from pathlib import Path
import re
import sqlite3
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import Request, build_opener, urlopen
import xml.etree.ElementTree as ET

import applied
import research
from releases import github_release, protect_names, release_notes, tag_url
from source_pages import NoRedirect, SourceText, download_page, source_excerpt
from summaries import Translator, compact, readme_excerpt, repository_slug

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("SENAL_DATA_DIR", str(ROOT / "work"))).expanduser().resolve()
DATABASE = DATA_DIR / "signal.sqlite3"
translator = None
translation_lock = threading.Lock()
PROJECT_NOTES = {
    "subsidy2032/mythra": {
        "summary_es": (
            "Mythra convierte una idea en un cortometraje o un anuncio. Escribe el guion y genera imágenes "
            "de referencia, voces, música, efectos de sonido y clips de vídeo con IA. Después, monta las "
            "escenas. Puedes reescribir el guion, pedir cambios en imágenes o vídeos, elegir o repetir "
            "tomas y volver a montar una escena en el editor."
        ),
        "practical": "Prueba una escena con una idea de dos frases. Puedes recorrer todo el flujo en modo de simulación sin claves de API.",
    },
}
GITHUB_REFRESH = dt.timedelta(hours=1)
GITHUB_RETRY = dt.timedelta(minutes=15)
SITE_NOTES = {
    "https://superglass.dev/": {
        "summary_es": (
            "Superglass es un editor de código abierto que funciona en tu equipo y te permite dibujar cómo se conectan "
            "los servicios, las bases de datos y otros componentes de un sistema. Puedes ver el mismo diagrama en 2D "
            "o 3D y simular carga para encontrar cuellos de botella. También puedes modificarlo desde la interfaz "
            "del navegador, la línea de comandos o con un agente de IA conectado por MCP."
        ),
        "summary": (
            "Superglass is an open-source diagram editor for software architecture that runs on your own computer. "
            "Draw in your browser, flip the diagram from 2D to 3D, and simulate load to find bottlenecks. "
            "AI agents and scripts edit the same diagrams through the command line, MCP or HTTP, and the app shows each change live."
        ),
        "practical": "Dibuja una tienda con un servicio de pedidos y una base de datos. Simula un aumento de pedidos y observa en qué paso se acumula trabajo.",
    },
    "https://eraofai.org/": {
        "summary_es": (
            "AI Era es una cronología interactiva para explorar la historia de la inteligencia artificial desde 1700. "
            "Puedes buscar hitos y consultar las fuentes que respaldan cada entrada. Tanto personas como agentes de IA "
            "pueden proponer nuevos eventos, que una persona revisa antes de su publicación."
        ),
        "summary": (
            "How machines learned to calculate, see, speak and act. 1700 to today. Every event cites its sources. "
            "People and AI agents propose events; a person reviews each one before it is published."
        ),
        "practical": "Busca un tema como reconocimiento de voz, revisa los hitos que aparecen y sigue sus fuentes para profundizar.",
    },
}
RELEASE_REPOS = {"Ollama": "ollama/ollama", "Transformers": "huggingface/transformers"}
RELEASE_SUMMARIES = {
    ("huggingface/transformers", "v5.27.1"): {
        "required": ("Inkling 2 Loop", "position_ids", "Fix Trainer leaking gradients"),
        "summary_es": (
            "Transformers v5.27.1 corrige dos problemas de Inkling 2: excluye de la cuantización una parte "
            "de Inkling 2 Loop y reorganiza el código del sesgo relativo y la convolución dinámica. "
            "También corrige cómo se pasan las posiciones a las máscaras de atención de seis modelos, "
            "entre ellos gpt-oss y OPT. Si entrenas con Trainer, este parche evita que se arrastren "
            "gradientes entre épocas al combinar IterableDataset con acumulación de gradientes."
        ),
        "practical": "Si usas Inkling 2 con cuantización o Trainer con IterableDataset y acumulación de gradientes, repite una prueba corta con esta versión.",
    },
}

SOURCES = {
    "OpenAI": (300, "https://openai.com/news/rss.xml", "rss"),
    "Google DeepMind": (300, "https://deepmind.google/blog/rss.xml", "rss"),
    "Hugging Face": (300, "https://huggingface.co/blog/feed.xml", "rss"),
    "arXiv": (3600, "https://export.arxiv.org/api/query", "research"),
    "GitHub": (900, "https://api.github.com/search/repositories", "repos"),
    "Ollama": (900, "https://api.github.com/repos/ollama/ollama/releases/latest", "releases"),
    "Transformers": (900, "https://api.github.com/repos/huggingface/transformers/releases/latest", "releases"),
    "Hacker News": (900, "https://hacker-news.firebaseio.com/v0/showstories.json", "hn"),
    "CISA KEV": (1800, "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json", "kev"),
    "OpenAI API": (900, "https://developers.openai.com/api/docs/deprecations", "api"),
    "Claude API": (900, "https://platform.claude.com/docs/en/about-claude/model-deprecations", "api"),
    "OpenAI cambios": (900, "https://developers.openai.com/api/docs/changelog", "changes"),
    "Claude cambios": (900, "https://platform.claude.com/docs/en/release-notes/api", "changes"),
    "Hugging Face Hub": (1800, "https://huggingface.co/api/models?sort=trendingScore&limit=18&full=true", "models"),
}
SOURCE_PAGES = {
    "arXiv": "https://arxiv.org/list/cs.AI/recent",
    "GitHub": "https://github.com/topics/artificial-intelligence",
    "Hacker News": "https://news.ycombinator.com/show",
    "Ollama": "https://github.com/ollama/ollama/releases",
    "Transformers": "https://github.com/huggingface/transformers/releases",
    "CISA KEV": "https://github.com/cisagov/kev-data",
    "Hugging Face Hub": "https://huggingface.co/models?sort=trending",
}
API_REFERENCE = {
    "OpenAI API": ("https://developers.openai.com/api/docs/pricing", "https://developers.openai.com/api/docs/guides/rate-limits"),
    "Claude API": ("https://platform.claude.com/docs/en/about-claude/pricing", "https://platform.claude.com/docs/en/api/rate-limits"),
}
CHECKS = {
    applied.CATEGORY: "Prueba la herramienta con un ejemplo pequeño y revisa el resultado antes de incorporarla a tu proyecto.",
    "Noticias": "Revisa la disponibilidad, el precio y los límites anunciados antes de planificar una integración.",
    "Modelos": "Comprueba la licencia, la memoria necesaria y el rendimiento con una tarea de tu propio proyecto.",
    "Investigación": "Compara la metodología, los conjuntos de datos y el código disponible antes de extrapolar los resultados.",
    "Seguridad": "Comprueba si usas el producto y consulta el aviso del fabricante para identificar versiones afectadas y actualizaciones.",
    "Proyectos emergentes": "Revisa la documentación, la licencia y los requisitos. Haz una prueba pequeña con un caso de uso propio.",
}
AI_TERMS = re.compile(r"\b(ai|llm|llms|agent|agents|agentic|artificial intelligence|machine learning|vllm|ollama|openai|langchain|llama|lm studio|hugging face|rag|mcp|generative)\b", re.I)
TOPICS = {
    "Agentes y automatización": (
        r"\b(agents?|agentic|workflows?|automation|automati[sz]ación|mcp)\b",
        "Prueba una tarea repetitiva con datos de ejemplo. Mide cuántas veces termina sin intervención, cuánto tarda y qué permisos necesita.",
    ),
    "IA multimodal": (
        r"\b(multimodal|vision|audio|speech|video|transcription|image generation)\b",
        "Prueba una muestra con tus formatos habituales. Compara la calidad, la latencia y las restricciones de tamaño con tu herramienta actual.",
    ),
    "IA local": (
        r"\b(ollama|gguf|on.device|local.llm|local inference|llama.cpp)\b",
        "Verifica que puedas ejecutarlo en tu equipo y mide memoria, latencia y calidad con una tarea pequeña antes de incorporarlo.",
    ),
    "Datos y evaluación": (
        r"\b(benchmarks?|datasets?|evaluations?|fine.tuning)\b",
        "Revisa la licencia y el origen de los datos. Reproduce una prueba pequeña con ejemplos propios para comprobar si el resultado se mantiene.",
    ),
}


def stamp():
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def date_value(value):
    if not value:
        return None
    try:
        value = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            value = email.utils.parsedate_to_datetime(value)
        except (ValueError, TypeError):
            return None
    return value.replace(tzinfo=value.tzinfo or dt.UTC).astimezone(dt.UTC).isoformat(timespec="seconds")


def clean(value, limit):
    text = html.unescape(re.sub(r"<[^>]+>", " ", value or ""))
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def canonical(url):
    parts = urlsplit(url or "")
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username:
        return None
    return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path.rstrip("/") or "/", parts.query, ""))


def fetch(url):
    headers = {"User-Agent": "SenalIA/1.0 news reader", "Accept-Encoding": "gzip"}
    if urlsplit(url).hostname == "api.github.com":
        headers["Accept"] = "application/vnd.github+json"
        if token := os.getenv("GITHUB_TOKEN"):
            headers["Authorization"] = "Bearer " + token
    with urlopen(Request(url, headers=headers), timeout=9) as response:
        body = response.read(14_000_001)
        if len(body) > 14_000_000:
            raise ValueError("Respuesta demasiado grande")
        return gzip.decompress(body) if body.startswith(b"\x1f\x8b") else body


def item(source, title, url, category, summary, published, **metadata):
    url = canonical(url)
    title = clean(title, 180)
    if not url or not title:
        return None
    context = " ".join([title, summary or "", *metadata.get("topics", [])]).replace("_", " ")
    theme, practical = None, CHECKS[category]
    if category not in {"Seguridad", applied.CATEGORY}:
        for label, (pattern, test) in TOPICS.items():
            if re.search(pattern, context, re.I):
                theme, practical = label, test
                break
    entry = {
        "source": source, "title": title, "url": url, "category": category,
        "summary": clean(summary, 450), "published": date_value(published),
        "practical": practical, "theme": theme, **metadata,
    }
    return enrich(entry, context)


def enrich(entry, context):
    focus = list(entry.get("focus", []))
    category = entry["category"]
    if category not in {"Seguridad", applied.CATEGORY}:
        if category in {"Noticias", "Modelos"} and re.search(r"\b(rate limits?|pricing|deprecat\w*|api migration)\b", context, re.I):
            focus.append(research.API)
        if category in {"Modelos", "Proyectos emergentes"} and re.search(r"\b(open.weights?|open.source model|gguf|ollama|local.llm|local inference)\b", context, re.I):
            focus.append(research.LOCAL)
        if re.search(TOPICS[research.AGENTS][0], context, re.I):
            focus.append(research.AGENTS)
        if category == "Investigación" or re.search(r"\b(benchmarks?|reproducib\w*|evaluation harness)\b", context, re.I):
            focus.append(research.EVAL)
    entry["focus"] = list(dict.fromkeys(focus))
    license_id = entry.get("license")
    scope = entry.get("license_scope") or ("Repositorio" if entry["source"] == "GitHub" else None)
    entry["commercial"] = bool(license_id and scope and license_id.lower() in research.COMMERCIAL)
    entry["license_scope"] = scope
    if research.AGENTS in focus and not entry.get("sample"):
        services = re.findall(r"\b(Slack|Notion|GitHub|Google Sheets|Salesforce|Discord|MCP)\b", context, re.I)
        if services:
            entry["integrations"] = "Menciones en la fuente: " + ", ".join(dict.fromkeys(services)) + ". Confirma la integración en la documentación."
        entry["sample"] = "Elige una tarea anunciada y pruébala con tres entradas ficticias. Registra cuántas completa, los errores y qué acceso pidió en cada paso."
    if research.EVAL in focus:
        resources = entry.setdefault("resources", [])
        seen = {resource["url"] for resource in resources}
        for url in re.findall(r"https://(?:github\.com|huggingface\.co/datasets)/[\w./%-]+", context):
            url = url.rstrip(".")
            if url not in seen and len(resources) < 4:
                resources.append(research.resource("Material enlazado por los autores", url))
                seen.add(url)
    if entry.get("kind") == "Tarifas y límites vigentes":
        entry["reference"] = True
    return entry


def rss_entries(source, url, kind):
    root = ET.fromstring(fetch(url))
    nodes = root.findall(".//{*}item") or root.findall(".//{*}entry")
    for node in nodes[:24]:
        title = node.findtext("{*}title") or ""
        text = node.findtext("{*}description") or node.findtext("{*}summary")
        url = next((link.get("href") or link.text for link in node.findall("{*}link")
                    if link.get("rel", "alternate") == "alternate"), None)
        published = node.findtext("{*}pubDate") or node.findtext("{*}published") or node.findtext("{*}updated")
        category = "Noticias"
        if kind == "research" or re.search(r"\b(paper|benchmark|preprint|technical report)\b", title, re.I):
            category = "Investigación"
        elif re.search(r"\b(prompt injection|vulnerabilit\w*|security|seguridad|safety|cybersecurity|bugs?|cyber)\b", title, re.I):
            category = "Seguridad"
        elif re.search(r"\b(model|models|weights|gemma|gemini|qwen|llama|gpt)[\s\W]", title + " ", re.I):
            category = "Modelos"
        yield item(source, title, url, category, text, published, summary_input=clean(text, 3200))


def repository_entries(source, url):
    cutoff = dt.datetime.now(dt.UTC).date() - dt.timedelta(days=45)
    params = urlencode({"q": f"topic:artificial-intelligence created:>={cutoff} stars:>=15 fork:false archived:false",
                        "sort": "stars", "order": "desc", "per_page": 28})
    repos = json.loads(fetch(url + "?" + params))["items"]
    save_github_metadata([(repo["full_name"], repo) for repo in repos])
    for repo in repos:
        license_id = (repo.get("license") or {}).get("spdx_id")
        yield item(source, repo["full_name"], repo["html_url"], "Proyectos emergentes",
                   repo.get("description"), repo["created_at"], stars=repo["stargazers_count"],
                   license=license_id if license_id not in {None, "NOASSERTION"} else None,
                   language=repo.get("language"), updated=date_value(repo.get("pushed_at")),
                   topics=repo.get("topics", [])[:6])


def release_entries(source, url):
    repo = RELEASE_REPOS[source]
    release = json.loads(fetch(url))
    if not release.get("draft") and not release.get("prerelease"):
        yield release_item(source, repo, release.get("tag_name"), release)


def release_item(source, repo, tag, release=None):
    url = tag_url(repo, tag)
    if not url:
        return None
    project = repo.rsplit("/", 1)[1] if source == "Hacker News" else source
    verified = bool(release and release.get("tag_name") == tag and not release.get("draft"))
    body = (release.get("body") or "") if verified else ""
    changes = release_notes(body)
    entry = item(source, f"{project} {tag}", url, "Proyectos emergentes", " ".join(changes),
                 release.get("published_at") if verified else None, release=tag, release_repo=repo,
                 release_verified=verified, release_changes_original=changes, kind="Versión",
                 practical="Revisa los cambios de esta versión y repite una prueba de la función que usas antes de adoptarla.")
    notes = RELEASE_SUMMARIES.get((repo.lower(), tag))
    if notes and all(marker in body for marker in notes["required"]):
        entry.update(summary_es=notes["summary_es"], practical=notes["practical"])
    return entry


def hn_entries(source, url):
    def load(post_id):
        try:
            return json.loads(fetch(f"https://hacker-news.firebaseio.com/v0/item/{post_id}.json"))
        except (OSError, ValueError):
            return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        posts = list(pool.map(load, json.loads(fetch(url))[:22]))
    for post in posts:
        if not post or post.get("dead") or post.get("deleted") or not AI_TERMS.search(post.get("title", "")):
            continue
        url = post.get("url") or ""
        if target := github_release(url):
            repo, tag = target
            try:
                release = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases/tags/{quote(tag, safe='')}"))
            except (OSError, ValueError):
                release = None
            yield release_item(source, repo, tag, release)
            continue
        yield item(source, post["title"].removeprefix("Show HN: "), url or
                   f"https://news.ycombinator.com/item?id={post['id']}", "Proyectos emergentes",
                   post.get("text"), dt.datetime.fromtimestamp(post["time"], dt.UTC).isoformat(),
                   summary_input=clean(post.get("text"), 1800))


def kev_entries(source, url):
    records = json.loads(fetch(url))["vulnerabilities"]
    for record in records:
        label = " ".join(record.get(key, "") for key in ("vendorProject", "product", "shortDescription"))
        if not AI_TERMS.search(label):
            continue
        cve = record["cveID"]
        yield item(source, record["vulnerabilityName"], f"https://www.cisa.gov/known-exploited-vulnerabilities-catalog?search_api_fulltext={cve}",
                   "Seguridad", record["shortDescription"], record.get("dateAdded"), advisory=cve)


def connect():
    db = sqlite3.connect(DATABASE, timeout=12)
    db.row_factory = sqlite3.Row
    return db


def initialize():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS entries (
              url TEXT PRIMARY KEY, source TEXT NOT NULL, published TEXT,
              detected TEXT NOT NULL, payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sources (
              name TEXT PRIMARY KEY, checked TEXT, success TEXT, error TEXT,
              count INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS translations (original TEXT PRIMARY KEY, spanish TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS project_briefs (
              repo TEXT PRIMARY KEY, checked TEXT NOT NULL, original TEXT, spanish TEXT
            );
            CREATE TABLE IF NOT EXISTS page_briefs (
              url TEXT PRIMARY KEY, checked TEXT NOT NULL, original TEXT, spanish TEXT,
              source_url TEXT, source_label TEXT, fingerprint TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS github_metadata (
              repo TEXT PRIMARY KEY, checked TEXT NOT NULL, fetched TEXT,
              created TEXT, pushed TEXT, stars INTEGER
            );
            CREATE TABLE IF NOT EXISTS github_latest (
              repo TEXT PRIMARY KEY, checked TEXT NOT NULL, tag TEXT, url TEXT
            );
        """)
        db.executemany("INSERT OR IGNORE INTO sources(name) VALUES (?)", [(name,) for name in SOURCES])


def github_repo(url):
    parts = urlsplit(url or "")
    if parts.netloc.lower() not in {"github.com", "www.github.com"} or parts.scheme not in {"http", "https"}:
        return None
    segments = parts.path.strip("/").split("/")
    if len(segments) < 2 or (len(segments) > 2 and segments[2] not in {"releases", "tree", "blob", "issues", "pull", "wiki"}):
        return None
    return repository_slug("https://github.com/" + "/".join(segments[:2]))


def latest_github_release(slug):
    url = f"https://github.com/{slug}/releases/latest"
    opener = build_opener(NoRedirect())
    for _ in range(4):
        try:
            with opener.open(Request(url, method="HEAD", headers={"User-Agent": "SenalIA/1.0"}), timeout=8):
                return None
        except HTTPError as exc:
            with exc:
                if exc.code == 404:
                    return None
                if exc.code not in {301, 302, 303, 307, 308} or not exc.headers.get("Location"):
                    raise
                target = urljoin(url, exc.headers["Location"])
            if exact := github_release(target):
                if exact[0].lower() == github_repo(url).lower():
                    return {"tag": exact[1], "url": tag_url(*exact)}
                raise ValueError("La versión redirigió a otro repositorio")
            if not github_repo(target):
                raise ValueError("Redirección inesperada de GitHub")
            if urlsplit(target).path.rstrip("/").endswith("/releases"):
                return None
            if not urlsplit(target).path.rstrip("/").endswith("/releases/latest"):
                raise ValueError("GitHub no devolvió una etiqueta válida")
            url = target
    raise ValueError("Demasiadas redirecciones al consultar la versión")


def refresh_latest_releases():
    with connect() as db:
        rows = db.execute("SELECT url FROM entries ORDER BY COALESCE(published, detected) DESC, url LIMIT 600").fetchall()
        checked = dict(db.execute("SELECT repo, checked FROM github_latest"))
    urls = [entry["url"] for entry in applied.repositories()] + [row["url"] for row in rows]
    now = dt.datetime.now(dt.UTC)
    pending = {}
    for url in urls:
        if slug := github_repo(url):
            key = slug.lower()
            if key not in checked or now - dt.datetime.fromisoformat(checked[key]) >= GITHUB_REFRESH:
                pending.setdefault(key, slug)

    def load(pair):
        key, slug = pair
        try:
            release = latest_github_release(slug) or {}
        except (OSError, ValueError):
            return None
        return key, stamp(), release.get("tag"), release.get("url")

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        data = [row for row in pool.map(load, list(pending.items())[:100]) if row]
    if data:
        with connect() as db:
            db.executemany("""
                INSERT INTO github_latest(repo, checked, tag, url) VALUES (?, ?, ?, ?)
                ON CONFLICT(repo) DO UPDATE SET checked=excluded.checked, tag=excluded.tag, url=excluded.url
            """, data)


def latest_release_worker():
    while True:
        try:
            refresh_latest_releases()
        except (OSError, ValueError, sqlite3.Error) as exc:
            print(f"Versiones de GitHub pendientes: {exc}", flush=True)
        time.sleep(120)


def collapse_projects(visible):
    """Use the repository as the card identity and attach one stable release."""
    projects, releases, other = {}, {}, []
    for entry in visible.values():
        slug = github_repo(entry["url"])
        if not slug or entry["category"] != "Proyectos emergentes":
            other.append(entry)
            continue
        key = slug.lower()
        if entry.get("release"):
            if entry.get("release_verified"):
                releases.setdefault(key, []).append(entry)
            continue
        # Prefer an entry for the repository over an entry linking a file within it.
        root = "https://github.com/" + slug
        if key not in projects or (entry["url"] == root and projects[key]["url"] != root):
            projects[key] = entry
        elif entry.get("summary_es") and not projects[key].get("summary_es"):
            projects[key] = entry
    for key, history in releases.items():
        if key not in projects:
            newest = max(history, key=lambda entry: entry.get("published") or "")
            slug = github_repo(newest["url"])
            title = newest["title"].removesuffix(" " + newest["release"])
            projects[key] = item(newest["source"], title, f"https://github.com/{slug}",
                                 "Proyectos emergentes", None, None, detected=newest.get("detected"))
    return other, projects, releases


def with_latest_release(card, history, snapshots):
    slug = github_repo(card["url"])
    if not slug or card["category"] not in {"Proyectos emergentes", applied.CATEGORY}:
        return card
    key = slug.lower()
    card["url"] = "https://github.com/" + slug
    versions = history.get(key, [])
    snapshot = snapshots.get(key)
    if snapshot:
        if snapshot["tag"]:
            notes = next((entry for entry in versions if entry["release"] == snapshot["tag"]), {})
            card["latest_release"] = {
                "tag": snapshot["tag"], "url": snapshot["url"],
                "published": notes.get("published"), "summary_es": notes.get("summary_es"),
            }
    elif versions:
        newest = max(versions, key=lambda entry: entry.get("published") or "")
        card["latest_release"] = {
            "tag": newest["release"], "url": newest["url"], "published": newest.get("published"),
            "summary_es": newest.get("summary_es"),
        }
    return card


def save_github_metadata(results):
    now = stamp()
    rows = []
    for name, data in results:
        if data is None:
            rows.append((name.lower(), now, None, None, None, None))
            continue
        created = date_value(data.get("created_at"))
        pushed = date_value(data.get("pushed_at"))
        stars = data.get("stargazers_count")
        if created and type(stars) is int and stars >= 0:
            rows.append((name.lower(), now, now, created, pushed, stars))
    with connect() as db:
        db.executemany("""
            INSERT INTO github_metadata(repo, checked, fetched, created, pushed, stars) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(repo) DO UPDATE SET checked=excluded.checked,
              fetched=COALESCE(excluded.fetched, github_metadata.fetched),
              created=COALESCE(excluded.created, github_metadata.created),
              pushed=CASE WHEN excluded.fetched IS NOT NULL THEN excluded.pushed ELSE github_metadata.pushed END,
              stars=COALESCE(excluded.stars, github_metadata.stars)
            WHERE excluded.checked >= github_metadata.checked
        """, rows)


def refresh_github_metadata():
    with connect() as db:
        urls = db.execute("SELECT url FROM entries ORDER BY COALESCE(published, detected) DESC, url LIMIT 600").fetchall()
        cached = {row["repo"]: row for row in db.execute("SELECT repo, checked, fetched FROM github_metadata")}
    curated = applied.repositories() + research.guides()
    candidates = dict.fromkeys([entry["url"] for entry in curated] + [row["url"] for row in urls])
    now = dt.datetime.now(dt.UTC)
    names = {}
    for url in candidates:
        if slug := github_repo(url):
            previous = cached.get(slug.lower())
            if not previous or now - dt.datetime.fromisoformat(previous["checked"]) >= (GITHUB_REFRESH if previous["fetched"] else GITHUB_RETRY):
                names.setdefault(slug.lower(), slug)
    pending = list(names.values())[:40]
    while pending:
        batch = []
        while pending and len(batch) < 8:
            candidate = pending[0]
            query = " ".join("repo:" + name for name in [*batch, candidate])
            if batch and len(query) > 255:
                break
            batch.append(pending.pop(0))
        query = " ".join("repo:" + name for name in batch)
        results = []
        try:
            endpoint = "https://api.github.com/search/repositories?" + urlencode({"q": query, "per_page": len(batch)})
            found = {row["full_name"].lower(): row for row in json.loads(fetch(endpoint))["items"]}
        except HTTPError as exc:
            if exc.code != 422:
                raise
            found = {}
        for name in batch:
            data = found.get(name.lower())
            if not data:
                # The exact repository endpoint follows renames and also handles repositories excluded from search.
                api_path = "/".join(quote(part, safe="") for part in name.split("/"))
                try:
                    data = json.loads(fetch("https://api.github.com/repos/" + api_path))
                except HTTPError as exc:
                    if exc.code not in {404, 410}:
                        save_github_metadata(results)
                        raise
            results.append((name, data))
        save_github_metadata(results)


def github_metadata_worker():
    while True:
        try:
            refresh_github_metadata()
        except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
            print(f"Metadatos de GitHub pendientes: {exc}", flush=True)
        time.sleep(120)


def attach_github_metadata(entry, cached):
    slug = github_repo(entry["url"])
    if slug:
        record = cached.get(slug.lower())
        discovered = entry["source"] == "GitHub" and not entry.get("release")
        if record and record["fetched"]:
            stats = {key: record[key] for key in ("created", "pushed", "stars", "fetched")}
        else:
            stats = {"created": entry["published"] if discovered else None,
                     "pushed": entry.get("updated") if discovered else None,
                     "stars": entry.get("stars") if discovered else None}
        entry["github"] = {"repo": slug, **stats}
        if stats["stars"] is not None:
            entry["stars"] = stats["stars"]
    return entry


def cached_translations(texts, prefix):
    unique = list(dict.fromkeys(texts))
    if not unique:
        return {}
    keys = [prefix + text for text in unique]
    markers = ",".join("?" for _ in unique)
    with connect() as db:
        translations = {key[len(prefix):]: spanish for key, spanish in
                        db.execute(f"SELECT original, spanish FROM translations WHERE original IN ({markers})", keys)}
    missing = [text for text in unique if text not in translations]
    if missing and translator:
        try:
            with translation_lock:
                new = translator.translate(missing)
            if new:
                with connect() as db:
                    db.executemany("INSERT OR IGNORE INTO translations VALUES (?, ?)",
                                   [(prefix + text, spanish) for text, spanish in new.items()])
                translations.update(new)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"Traducción pendiente: {exc}", flush=True)
    return translations


def translate_entries(entries):
    pending, versioned = {}, {}
    for index, entry in enumerate(entries):
        if entry.get("summary_es"):
            continue
        if entry.get("release"):
            versioned[index] = [protect_names(line) for line in entry.get("release_changes_original", [])]
            continue
        fallback = "" if entry["category"] == "Proyectos emergentes" else entry["title"]
        text = compact(entry["summary"] or fallback)
        if text:
            pending[index] = text
    translations = cached_translations(pending.values(), "2:")
    for index, text in pending.items():
        if translations.get(text):
            entries[index]["summary_es"] = translations[text]
            entries[index]["translated"] = True
    changes = cached_translations((line for lines in versioned.values() for line in lines), "release:1:")
    for index, lines in versioned.items():
        spanish = [
            " ".join(changes[line].replace("⁇", "").split()) for line in lines
            if changes.get(line) and changes[line].strip().casefold() != line.replace(chr(96), "").strip().casefold()
        ]
        if spanish:
            entries[index]["summary_es"] = " ".join(spanish[:3])
            entries[index]["translated"] = True


def project_update(project, existing):
    slug, description = project
    repo = slug.lower()
    checked = stamp()
    for filename in ("README.md", "readme.md", "README.rst"):
        try:
            body = fetch(f"https://raw.githubusercontent.com/{slug}/HEAD/{filename}").decode(errors="replace")
            original = readme_excerpt(body, description)
            if original:
                return repo, checked, original
        except (OSError, ValueError):
            continue
    return repo, checked, existing


def refresh_project_briefs():
    with connect() as db:
        stored = db.execute("SELECT payload FROM entries ORDER BY COALESCE(published, detected) DESC, url LIMIT 600").fetchall()
        cache = {row["repo"]: row for row in db.execute("SELECT * FROM project_briefs")}
    projects = {}
    for row in stored:
        entry = json.loads(row["payload"])
        if entry["category"] == "Proyectos emergentes" and (slug := repository_slug(entry["url"])):
            projects.setdefault(slug.lower(), (slug, entry["summary"]))
    now = dt.datetime.now(dt.UTC)
    selected = []
    translation_retry = []
    for repo, project in projects.items():
        previous = cache.get(repo)
        if previous:
            age = now - dt.datetime.fromisoformat(previous["checked"])
            if age < dt.timedelta(hours=24 if previous["original"] else 1):
                if previous["original"] and not previous["spanish"] and repo not in PROJECT_NOTES:
                    translation_retry.append((repo, previous["checked"], previous["original"]))
                continue
        selected.append((project, previous["original"] if previous else None))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        updates = list(pool.map(lambda args: project_update(*args), selected))
    updates += translation_retry
    texts = list(dict.fromkeys(original for repo, _, original in updates if original and repo not in PROJECT_NOTES
                               and (repo not in cache or original != cache[repo]["original"] or not cache[repo]["spanish"])))
    translated = {}
    if texts and translator:
        with translation_lock:
            translated = translator.translate(texts)
        translated = {
            original: " ".join(spanish.replace("⁇", "").replace("teclas de API", "claves de API").split())
            for original, spanish in translated.items()
        }
    with connect() as db:
        db.executemany("""
            INSERT INTO project_briefs(repo, checked, original, spanish) VALUES (?, ?, ?, ?)
            ON CONFLICT(repo) DO UPDATE SET checked=excluded.checked, original=excluded.original,
              spanish=COALESCE(excluded.spanish, CASE WHEN project_briefs.original=excluded.original
                               THEN project_briefs.spanish END)
        """, [(repo, checked, original, translated.get(original)) for repo, checked, original in updates])


def project_brief_worker():
    while True:
        try:
            refresh_project_briefs()
        except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
            print(f"Resúmenes de repositorios pendientes: {exc}", flush=True)
        time.sleep(300)


def describe_project(entry, cache):
    slug = repository_slug(entry["url"])
    if entry["category"] != "Proyectos emergentes" or not slug:
        return entry
    repo = slug.lower()
    cached = cache.get(repo)
    notes = PROJECT_NOTES.get(repo)
    if not notes and not (cached and cached["spanish"]):
        return entry
    if cached and cached["original"]:
        entry["summary"] = cached["original"]
    entry["summary_source"] = f"https://github.com/{slug}#readme"
    entry["summary_source_label"] = "README del proyecto"
    if notes:
        entry.update(notes, translated=False)
    else:
        entry.update(summary_es=cached["spanish"], translated=True)
    return entry


def page_excerpt(entry):
    url = entry["url"]
    category = entry["category"]
    provided = entry.get("summary_input") or entry["summary"]
    label = None
    page = None
    if entry["source"] == "arXiv":
        label = "resumen del estudio"
    elif entry["source"] == "CISA KEV":
        label = "aviso de CISA"
    elif entry["source"] == "Hugging Face Hub":
        slug = urlsplit(url).path.strip("/")
        if re.fullmatch(r"[\w.-]+/[\w.-]+", slug) and all(part not in {".", ".."} for part in slug.split("/")):
            try:
                body = fetch(f"https://huggingface.co/{slug}/raw/main/README.md").decode(errors="replace")
                original = readme_excerpt(body, provided)
                if original:
                    return original, url, "ficha del modelo", False
            except (OSError, ValueError):
                pass
        return "", None, None, False
    elif urlsplit(url).hostname not in {"news.ycombinator.com", "hacker-news.firebaseio.com"}:
        try:
            body, actual = download_page(url)
            if body:
                page = SourceText()
                page.feed(body)
                page.close()
                page.finish()
                if excerpt := source_excerpt(category, entry["title"], "", page):
                    label = "página del proyecto" if category == "Proyectos emergentes" else "artículo original"
                    return excerpt, actual, label, page.language.lower().startswith("es")
        except (OSError, ValueError, LookupError, http.client.HTTPException):
            pass
    excerpt = source_excerpt(category, entry["title"], provided)
    return excerpt, url if label else None, label or "descripción de la fuente", False


def refresh_page_briefs():
    with connect() as db:
        stored = db.execute("SELECT payload FROM entries ORDER BY COALESCE(published, detected) DESC, url LIMIT 600").fetchall()
        cached = {row["url"]: row for row in db.execute("SELECT * FROM page_briefs")}
    pending = []
    fingerprints = {}
    now = dt.datetime.now(dt.UTC)
    for row in stored:
        entry = json.loads(row["payload"])
        url = entry["url"]
        if entry.get("release") or github_release(url) or url in SITE_NOTES or (entry["category"] == "Proyectos emergentes" and repository_slug(url)):
            continue
        if entry.get("summary_es") and not entry.get("translated") and entry["source"] != "Hugging Face Hub":
            continue
        content = entry.get("summary_input") or entry["summary"]
        fingerprint = sha256(("2:" + entry["title"] + "\n" + content).encode()).hexdigest()
        previous = cached.get(url)
        if (previous and previous["fingerprint"] == fingerprint
                and now - dt.datetime.fromisoformat(previous["checked"]) < dt.timedelta(hours=24 if previous["spanish"] else 1)):
            continue
        pending.append(entry)
        fingerprints[url] = fingerprint
        if len(pending) >= 200:
            break
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        pending.sort(key=lambda entry: entry["source"] not in {"arXiv", "CISA KEV"})
        for start in range(0, len(pending), 20):
            batch = pending[start:start + 20]
            save_page_briefs(batch, pool.map(page_excerpt, batch), fingerprints)


def save_page_briefs(batch, results, fingerprints):
    excerpts = list(results)
    texts = list(dict.fromkeys(original for original, _, _, is_spanish in excerpts if original and not is_spanish))
    translated = {}
    if texts and translator:
        with translation_lock:
            translated = translator.translate(texts)
    records = []
    now = stamp()
    for entry, (original, source_url, source_label, is_spanish) in zip(batch, excerpts):
        spanish = original if is_spanish else translated.get(original)
        if spanish:
            spanish = " ".join(spanish.replace("⁇", "").replace("teclas de API", "claves de API").split())
        url = entry["url"]
        records.append((url, now, original if spanish else None, spanish, source_url, source_label, fingerprints[url]))
    if records:
        with connect() as db:
            db.executemany("""
                INSERT INTO page_briefs(url, checked, original, spanish, source_url, source_label, fingerprint)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET checked=excluded.checked, fingerprint=excluded.fingerprint,
                  original=COALESCE(excluded.original, page_briefs.original),
                  spanish=COALESCE(excluded.spanish, page_briefs.spanish),
                  source_url=CASE WHEN excluded.spanish IS NOT NULL THEN excluded.source_url ELSE page_briefs.source_url END,
                  source_label=CASE WHEN excluded.spanish IS NOT NULL THEN excluded.source_label ELSE page_briefs.source_label END
            """, records)


def page_brief_worker():
    while True:
        try:
            refresh_page_briefs()
        except (OSError, ValueError, RuntimeError, http.client.HTTPException, sqlite3.Error) as exc:
            print(f"Resúmenes de páginas pendientes: {exc}", flush=True)
        time.sleep(75)


def describe_entry(entry, repo_briefs, page_briefs):
    entry.pop("summary_input", None)
    entry.pop("discussion", None)
    tagged = github_release(entry["url"])
    if entry.get("release") or tagged:
        repo = entry.get("release_repo") or RELEASE_REPOS.get(entry["source"]) or (tagged[0] if tagged else None)
        tag = entry.get("release") or tagged[1]
        if repo and (exact_url := tag_url(repo, tag)):
            entry.update(url=exact_url, release=tag, summary_source=exact_url, summary_source_label="notas de la versión")
        if not entry.get("release_verified"):
            entry.update(summary_es=None, summary="", translated=False)
        entry.pop("release_changes_original", None)
        return entry
    notes = SITE_NOTES.get(entry["url"])
    if notes:
        entry.update(notes, translated=False, summary_source=entry["url"], summary_source_label="página del proyecto")
        return entry
    entry = describe_project(entry, repo_briefs)
    detail = page_briefs.get(entry["url"])
    if detail and detail["spanish"]:
        entry.update(summary_es=detail["spanish"], summary=detail["original"],
                     summary_source=detail["source_url"], summary_source_label=detail["source_label"])
    return entry


def extra_entries(name, url, kind):
    if kind == "models":
        results = research.model_entries(json.loads(fetch(url)))
    elif kind == "api":
        price, rate = API_REFERENCE[name]
        results = [research.api_reference(name, price, rate), *research.retirement_rows(name, url, fetch(url + ".md").decode())]
    else:
        provider = "OpenAI API" if name.startswith("OpenAI") else "Claude API"
        results = research.changelog_entries(provider, url, fetch(url + ".md").decode())
    return [item(**record) for record in results]


def ingest(name):
    _, url, kind = SOURCES[name]
    try:
        if kind == "research":
            query = urlencode({"search_query": "cat:cs.AI OR cat:cs.LG", "sortBy": "submittedDate",
                               "sortOrder": "descending", "max_results": 24})
            result = list(rss_entries(name, url + "?" + query, kind))
        elif kind == "rss":
            result = list(rss_entries(name, url, kind))
        elif kind in {"api", "changes", "models"}:
            result = extra_entries(name, url, kind)
        else:
            readers = {"repos": repository_entries, "releases": release_entries, "hn": hn_entries, "kev": kev_entries}
            result = list(readers[kind](name, url))
        entries = [entry for entry in result if entry]
        translate_entries(entries)
        now = stamp()
        with connect() as db:
            db.executemany("""
                INSERT INTO entries(url, source, published, detected, payload) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET source=excluded.source, published=excluded.published,
                  payload=excluded.payload WHERE entries.source=excluded.source OR excluded.source IN ('GitHub', 'Ollama', 'Transformers')
            """, [(entry["url"], name, entry["published"], now, json.dumps(entry, ensure_ascii=False)) for entry in entries])
            db.execute("UPDATE sources SET checked=?, success=?, error=NULL, count=? WHERE name=?",
                       (now, now, len(entries), name))
        print(f"{name}: {len(entries)} entradas", flush=True)
    except (OSError, ValueError, ET.ParseError, KeyError, TypeError) as exc:
        with connect() as db:
            db.execute("UPDATE sources SET checked=?, error=? WHERE name=?",
                       (stamp(), type(exc).__name__, name))
        print(f"{name}: {type(exc).__name__}", flush=True)


def scheduler():
    due = dict.fromkeys(SOURCES, 0)
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool:
        pending = {}
        while True:
            for name, (interval, _, _) in SOURCES.items():
                if time.monotonic() >= due[name] and (name not in pending or pending[name].done()):
                    if name in pending:
                        pending[name].result()
                    due[name] = time.monotonic() + interval
                    pending[name] = pool.submit(ingest, name)
            time.sleep(5)


def feed():
    with connect() as db:
        entries = db.execute("""
            SELECT * FROM entries ORDER BY COALESCE(published, detected) DESC, url LIMIT 600
        """).fetchall()
        states = {state["name"]: dict(state) for state in db.execute("SELECT * FROM sources")}
        project_briefs = {row["repo"]: row for row in db.execute("SELECT * FROM project_briefs")}
        page_briefs = {row["url"]: row for row in db.execute("SELECT * FROM page_briefs")}
        github_metadata = {row["repo"]: row for row in db.execute("SELECT * FROM github_metadata")}
        latest = {row["repo"]: row for row in db.execute("SELECT * FROM github_latest")}
    guides = [dict(item(**guide), reference=True) for guide in research.guides()]
    visible = {}
    for row in entries:
        entry = describe_entry(dict(json.loads(row["payload"]), detected=row["detected"]), project_briefs, page_briefs)
        url = entry["url"]
        if url not in visible or (entry.get("release_verified") and not visible[url].get("release_verified")):
            visible[url] = entry
    other, projects, release_history = collapse_projects(visible)
    catalogue = []
    for resource in applied.repositories():
        slug = github_repo(resource["url"])
        existing = projects.pop(slug.lower(), {}) if slug else {}
        card = item("Selección de Señal IA", category=applied.CATEGORY, summary=None,
                    published=None, reference=True, license_scope="Repositorio", **resource)
        catalogue.append({**existing, **card, "emerging": bool(existing)})
    catalogue.sort(key=lambda card: "skills" not in card["tool_types"])
    return {
        "items": [attach_github_metadata(with_latest_release(entry, release_history, latest), github_metadata)
                  for entry in guides + other + list(projects.values()) + catalogue],
        "sources": [dict(states[name], interval=interval // 60, url=SOURCE_PAGES.get(name, url))
                    for name, (interval, url, _) in SOURCES.items()],
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "static"), **kwargs)

    def do_GET(self):
        if urlsplit(self.path).path == "/api/feed":
            body = json.dumps(feed(), ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


def start_collectors():
    global translator
    initialize()
    translator = Translator()
    threading.Thread(target=scheduler, daemon=True).start()
    threading.Thread(target=project_brief_worker, daemon=True).start()
    threading.Thread(target=page_brief_worker, daemon=True).start()
    threading.Thread(target=github_metadata_worker, daemon=True).start()
    threading.Thread(target=latest_release_worker, daemon=True).start()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "3000")))
    options = parser.parse_args()
    start_collectors()
    server = ThreadingHTTPServer(("0.0.0.0", options.port), Handler)
    print(f"Señal IA escucha en el puerto {options.port}", flush=True)
    server.serve_forever()
