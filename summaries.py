"""Local English-to-Spanish briefs. The feed remains available without the model."""
from hashlib import file_digest
from pathlib import Path
import re
import sys
from urllib.request import urlopen
from urllib.parse import urlsplit
from zipfile import ZipFile

WORK = Path(__file__).resolve().parent / "work"
MODEL = WORK / "en_es"
VENDOR = WORK / "vendor"
MODEL_URL = "https://argos-net.com/v1/translate-en_es-1_0.argosmodel"
MODEL_SHA256 = "d698d0ef87ad70d5d184b7fa6965905bf4368f09a2bb9ffb165a79bac96af0c4"
LITERAL = re.compile(r"`([^`]+)`|\b([a-zA-Z][\w]*-[a-zA-Z0-9.-]+(?:-[a-zA-Z0-9.-]+)*\d[a-zA-Z0-9.-]*|[A-Za-z]+/[A-Za-z0-9_.-]+)\b")
REPO_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+")
CAPABILITY = re.compile(
    r"\b(lets? you|allows? you|helps? you|provides?|supports?|runs?|generates?|creates?|"
    r"builds?|makes?|uses?|writes?|produces?|combines?|connects?|compares?|processes?|"
    r"imports?|exports?|is (?:a|an)|are (?:a|an))\b", re.I,
)
FEATURE_SECTION = re.compile(r"\b(features?|overview|what (?:it|you)|how it works|capabilities|in the app|use cases?)\b", re.I)
NON_FEATURE_SECTION = re.compile(
    r"\b(install(?:ation)?|quick ?start|getting started|running|setup|configuration|requirements|"
    r"usage|license|changelog|contribut\w*|acknowledg\w*|roadmap|sponsor\w*)\b", re.I,
)


def repository_slug(url):
    parts = urlsplit(url)
    slug = parts.path.strip("/")
    if parts.hostname == "github.com" and REPO_NAME.fullmatch(slug) and slug.split("/")[1] not in {".", ".."}:
        return slug
    return None


def readme_excerpt(markdown, fallback=""):
    """Select purpose and capabilities, skipping setup and publisher boilerplate."""
    markdown = re.sub(r"\A\s*---\s*\n.*?\n---\s*(?:\n|$)", "", markdown, count=1, flags=re.S)
    markdown = re.sub(r"<!--.*?-->|<svg\b.*?</svg>|<img\b[^>]*>", "", markdown, flags=re.S | re.I)
    introduction, capabilities = [], []
    section, fence, lines = "intro", None, []

    def flush():
        text = " ".join(lines)
        lines.clear()
        if text.count("](") >= 3 or text.count("·") >= 2 or text.count("|") >= 2:
            return
        text = re.sub(r"^\s*[^\w`]+", "", text)
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)|\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", "", text)
        text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"<[^>]+>|https?://\S+", "", text)
        text = " ".join(text.replace("**", "").replace("__", "").split()).strip(" -–:|")
        if len(text.split()) < 7 or re.match(
            r"^(welcome|contents\b|table of contents|badge|note:|tip:|visit |star |click |install |run |download |follow )",
            text, re.I,
        ):
            return
        if section == "intro":
            introduction.append(text)
        elif section == "features":
            capabilities.append(text)

    for value in markdown.splitlines()[:360]:
        line = value.strip()
        if re.match(r"^(?:`{3,}|~{3,})", line):
            flush()
            if fence is None:
                fence = line[0]
            elif line[0] == fence:
                fence = None
            continue
        if fence:
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            flush()
            label = heading[2]
            if FEATURE_SECTION.search(label):
                section = "features"
            elif NON_FEATURE_SECTION.search(label) or len(heading[1]) > 1:
                section = "other"
            continue
        if not line or line.startswith(("|", ">", "![", "<img", "[![")):
            flush()
            continue
        if bullet := re.match(r"^(?:[-*+] |\d+[.)]\s+)(.+)", line):
            flush()
            lines.append(bullet[1])
            continue
        lines.append(line)
    flush()

    intro = next((text for text in introduction if CAPABILITY.search(text)), "")
    if not intro:
        intro = next((text for text in introduction if len(text.split()) >= 12), fallback)
    candidates = [intro, *capabilities, *introduction] if len(intro) < 195 else [intro, *introduction, *capabilities]
    selected = []
    length = 0
    for part in candidates:
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", part):
            key = sentence.rstrip(".!?").lower()
            if not key or any(key in previous.rstrip(".!?").lower() or previous.rstrip(".!?").lower() in key
                              for previous in selected):
                continue
            if not selected and len(sentence) > 440:
                sentence = sentence[:435].rsplit(" ", 1)[0] + "…"
            if length + len(sentence) > 455:
                continue
            selected.append(sentence if sentence.endswith((".", "!", "?", "…")) else sentence + ".")
            length += len(selected[-1]) + 1
            if len(selected) >= 3:
                break
        if len(selected) >= 3:
            break
    return " ".join(selected) if length >= 100 else ""


def prepare_model():
    WORK.mkdir(exist_ok=True)
    archive = WORK / "en-es.argosmodel"
    if not archive.exists():
        temp = archive.with_suffix(".part")
        with urlopen(MODEL_URL, timeout=45) as response, temp.open("wb") as out:
            while chunk := response.read(1024 * 1024):
                out.write(chunk)
        temp.replace(archive)
    with archive.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != MODEL_SHA256:
            raise ValueError("La suma SHA-256 del modelo no coincide")
    paths = ("sentencepiece.model", "model/model.bin", "model/shared_vocabulary.txt", "README.md")
    with ZipFile(archive) as package:
        for path in paths:
            package.extract("en_es/" + path, WORK)


def compact(text, limit=275):
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"(?:^|[\n ])(?:#{1,6} |\*\*|[*-] )", " ", text)
    text = " ".join(text.split())
    text = " ".join(re.split(r"(?<=[.!?])\s+(?=[A-Z])", text, maxsplit=2)[:2])
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0]
        if text.count(chr(96)) % 2:
            text = text.rsplit(chr(96), 1)[0].rstrip()
        return text + "…"
    return text


class Translator:
    def __init__(self):
        self.engine = None
        self.tokenizer = None
        if not (MODEL / "model" / "model.bin").is_file():
            return
        if VENDOR.is_dir():
            sys.path.insert(0, str(VENDOR))
        try:
            import ctranslate2
            import sentencepiece
            self.tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(MODEL / "sentencepiece.model"))
            self.engine = ctranslate2.Translator(str(MODEL / "model"), device="cpu", inter_threads=1,
                                                 intra_threads=2, compute_type="int8")
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            print(f"Traducción local no disponible: {exc}", flush=True)

    def translate(self, texts):
        if not self.engine or not texts:
            return {}
        literals = []
        marked = []
        for text in texts:
            codes = {}

            def preserve(match):
                marker = "[A" + f"{len(codes) + 1:04d}" + "]"
                codes[marker] = match.group(1) or match.group(2)
                return marker

            marked.append(LITERAL.sub(preserve, text))
            literals.append(codes)
        tokens = self.tokenizer.encode(marked, out_type=str)
        results = self.engine.translate_batch(tokens, beam_size=2, max_decoding_length=150)
        translations = {}
        for original, result, codes in zip(texts, results, literals):
            translated = self.tokenizer.decode(result.hypotheses[0]).strip()
            if not all(marker in translated for marker in codes):
                continue
            for marker, literal in codes.items():
                translated = translated.replace(marker, literal)
            if translated:
                translations[original] = translated
        return translations


if __name__ == "__main__":
    prepare_model()
    print("Modelo de traducción preparado.")
