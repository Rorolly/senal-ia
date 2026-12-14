"""Use the exact GitHub tag to link and summarize versioned release notes."""
import re
from urllib.parse import quote, unquote, urlsplit

REPO = r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+"
META = re.compile(
    r"^(?:full changelog|new contributors|(?:patch )?release v?\d|see the full list|"
    r"this (?:patch|release) fixes? (?:a few|some|various)|links?:|documentation:|"
    r"(?:build|docs|tests?|ci|chore|lint|typo):|update contributing|"
    r"[\w.-]+:\s*(?:version bump|bump version)(?:\s|$))",
    re.I,
)
NAMES = re.compile(
    r"\b(Inkling 2(?: Mini| Loop)?|Qwen[A-Za-z0-9.-]*|DeepSeek[A-Za-z0-9.-]*(?: V[0-9.]+(?: Flash)?)?|"
    r"Molmo\s*\d+|Cohere ASR v\d+|Gemma \d+|EmbeddingGemma \d+|Flash Attention|"
    r"Trainer|IterableDataset|[a-zA-Z][a-zA-Z0-9]*_[a-zA-Z0-9_]+)\b",
)


def valid_identity(repo, tag):
    return (
        isinstance(repo, str) and bool(re.fullmatch(REPO, repo)) and repo.split("/")[1] not in {".", ".."}
        and isinstance(tag, str) and 0 < len(tag) <= 250
        and not any(part in {"", ".", ".."} for part in tag.split("/"))
        and not re.search(r"[\x00-\x20\x7f\\]", tag)
    )


def tag_url(repo, tag):
    if not valid_identity(repo, tag):
        return None
    return "https://github.com/" + repo + "/releases/tag/" + quote(tag, safe="")


def github_release(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc.lower() != "github.com":
        return None
    match = re.fullmatch(r"/(" + REPO + r")/releases/tag/(.+)", parts.path)
    if not match:
        return None
    repo, encoded = match.groups()
    tag = unquote(encoded)
    return (repo, tag) if valid_identity(repo, tag) else None


def release_notes(body):
    """Choose user-visible changes before passing individual lines to translation."""
    text = re.sub(r"<!--.*?-->|<(?:img|video|picture)\b[^>]*>.*?</(?:video|picture)>|<img\b[^>]*>", "", body or "", flags=re.S | re.I)
    text = re.sub(r"(?ms)^[ \t]*(\x60{3,}|~{3,}).*?^[ \t]*\1[ \t]*$", "", text)
    sections = {"lead": []}
    section = "lead"
    for line in text.splitlines():
        line = line.strip()
        if heading := re.match(r"^#{1,6}\s+(.+)", line):
            section = heading[1]
            sections.setdefault(section, [])
            continue
        if not line or re.search(r"\b(?:new contributors|full changelog)\b", section, re.I):
            continue
        line = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", line)
        line = re.sub(r"<[^>]+>|https?://\S+", "", line)
        line = re.sub(r"\s+\(?#[0-9]+\)?.*$|\s+by\s+@\S+.*$|\s+in\s+\[#\d+\].*$", "", line)
        line = re.sub(r"^[\s*#>🚨-]+|:[a-z_]+:", "", line).replace("**", "").strip()
        if not line or META.search(line) or "see the full list" in line.lower() or line.startswith("@"):
            continue
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", line)
        first = next((part for part in sentences[:2] if 20 <= len(part) <= 225 and len(part.split()) >= 4), "")
        if first:
            sections[section].append(first.rstrip(".") + ".")
    # Cover different sections before adding more items from a long list.
    changes = []
    keys = set()
    for idx in range(4):
        for lines in sections.values():
            if len(lines) <= idx:
                continue
            line = lines[idx]
            key = set(re.findall(r"\w+", line.lower()))
            if any(len(key & previous) / min(len(key), len(previous)) > .77 for previous in keys):
                continue
            changes.append(line)
            keys.add(frozenset(key))
            if len(changes) == 4:
                return changes
    return changes


def protect_names(line):
    return re.sub(r"\x60[^\x60]+\x60|" + NAMES.pattern,
                  lambda match: match[0] if match[0].startswith(chr(96)) else chr(96) + match[0] + chr(96), line)
