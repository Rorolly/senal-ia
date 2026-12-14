"""Read public source pages and select passages suitable for short briefs."""
import http.client
import ipaddress
import re
import socket
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener, getproxies, proxy_bypass

USER_AGENT = "SenalIA/1.0 public news reader"
MAX_PAGE_BYTES = 1_500_000
IGNORED = {"script", "style", "svg", "nav", "footer", "aside", "form", "template", "noscript", "pre", "code"}
CAPABILITY = re.compile(
    r"\b(lets? you|allows?|helps?|offers?|supports?|runs?|generates?|creates?|draws?|"
    r"builds?|makes?|uses?|writes?|produces?|combines?|compares?|simulates?|can|"
    r"introduc\w*|announc\w*|launch\w*|release\w*|provides?|enables?|shows?|we (?:present|propose|find|evaluate))\b",
    re.I,
)
RESULT = re.compile(
    r"\b(results?|experiments?|evaluat\w*|findings?|found|outperform\w*|benchmarks?|"
    r"improv\w*|reduc\w*|compar\w*|measur\w*|demonstrat\w*)\b",
    re.I,
)
PURPOSE = re.compile(r"\b(we (?:introduce|present|propose|develop|construct|design|build|study|investigate|evaluate|show)|this (?:paper|work|study))\b", re.I)
USE = re.compile(r"\b(you can|lets? you|allows? you|enables?|can now|is designed to|is built to|is used to|supports?)\b", re.I)
STOPWORDS = set("about also and are can for from have into its more now other our same that the their then these this those through using very were what when where which will with would you your".split())
NOISE = re.compile(
    r"^(?:hi hn|hello hn|welcome|skip to|cookie|sign in|subscribe|newsletter|table of contents|"
    r"all rights reserved|log in|quick start|install |run |coming soon|copyright|read more|"
    r"for the complete documentation|updated by|published on)\b",
    re.I,
)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def public_target(url):
    parts = urlsplit(url)
    host = parts.hostname
    if (parts.scheme != "https" or not host or parts.username is not None or parts.password is not None
            or parts.port not in (None, 443) or not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host)
            or not re.search(r"[a-z]", host.rsplit(".", 1)[-1])):
        raise ValueError("Only public HTTPS source pages are accepted")
    addresses = list(dict.fromkeys(info[4][0] for info in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)))
    ips = [ipaddress.ip_address(address) for address in addresses]
    if not ips or not all(ip.is_global and not ip.is_multicast for ip in ips):
        raise ValueError("The source must resolve exclusively to public addresses")
    return host, addresses


def download_page(url):
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html, application/xhtml+xml, text/plain"}
    opener = build_opener(NoRedirect())
    for _ in range(4):
        host, addresses = public_target(url)
        if getproxies().get("https") and not proxy_bypass(host):
            try:
                response = opener.open(Request(url, headers=headers), timeout=7)
            except HTTPError as exc:
                response = exc
            connection = None
        else:
            parts = urlsplit(url)
            path = parts.path or "/"
            if parts.query:
                path += "?" + parts.query
            connection = http.client.HTTPSConnection(host, timeout=7)
            # Use a validated address while retaining the hostname for TLS.
            def connect_public(address, timeout, source_address=None):
                last = None
                for ip in addresses:
                    try:
                        return socket.create_connection((ip, address[1]), timeout, source_address)
                    except OSError as exc:
                        last = exc
                raise last
            connection._create_connection = connect_public
            try:
                connection.request("GET", path, headers=headers)
                response = connection.getresponse()
            except (OSError, http.client.HTTPException):
                connection.close()
                raise
        try:
            with response:
                status = response.getcode() if connection is None else response.status
                if status in {301, 302, 303, 307, 308} and response.headers.get("Location"):
                    url = urljoin(url, response.headers["Location"])
                    continue
                if status != 200 or response.headers.get_content_type() not in {"text/html", "application/xhtml+xml", "text/plain"}:
                    return "", ""
                data = response.read(MAX_PAGE_BYTES)
                return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace"), url
        finally:
            if connection:
                connection.close()
    return "", ""


class SourceText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.language = ""
        self.meta = []
        self.blocks = []
        self.skip = []
        self.main = 0
        self.block = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in IGNORED:
            self.skip.append(tag)
        if self.skip:
            return
        if tag == "html":
            self.language = attrs.get("lang", "")
        if tag == "meta" and (attrs.get("name") or attrs.get("property") or "").lower() in {
            "description", "og:description", "twitter:description",
        }:
            self.meta.append(attrs.get("content", ""))
        if tag in {"main", "article"}:
            self.main += 1
        if tag in {"p", "li", "blockquote", "h1", "h2", "h3"}:
            self.finish()
            self.block = (tag, bool(self.main), [])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if self.block and tag == self.block[0]:
            self.finish()
        if tag in {"main", "article"}:
            self.main = max(0, self.main - 1)

    def handle_data(self, data):
        if not self.skip and self.block:
            self.block[2].append(data)

    def finish(self):
        if self.block and len(self.blocks) < 140:
            tag, main, text = self.block
            self.blocks.append((tag, main, " ".join("".join(text).split())))
        self.block = None


def sentences(text):
    text = re.sub(r"https?://\S+|!\[[^\]]*\]\([^)]*\)", "", text or "")
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text).replace("**", "")
    return [part.strip(" —–-") for part in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", " ".join(text.split()))]


def source_excerpt(category, title, provided, page=None):
    terms = {word.lower() for word in re.findall(r"\b[\w-]{4,}\b", title)
             if word.lower() not in {"with", "from", "this", "that", "their", "into", "using", "model", "models"}}
    candidates = []
    if page:
        candidates.extend((text, 9, index) for index, text in enumerate(page.meta[:3]))
        blocks = [block for block in page.blocks if block[1]] or page.blocks
        candidates.extend((text, 10 if tag == "p" else 4, index)
                          for index, (tag, _, text) in enumerate(blocks[:55]) if tag in {"p", "li", "blockquote"})
    candidates.append((provided, 10 if not page else 5, 0))

    ranked = []
    for block, weight, index in candidates:
        for offset, sentence in enumerate(sentences(block)):
            if not (8 <= len(sentence.split()) and 45 <= len(sentence) <= 390) or NOISE.search(sentence):
                continue
            if (re.search(r"\b(?:privacy policy|terms of service|accept cookies|available in your region|all rights reserved)\b", sentence, re.I)
                or re.fullmatch(r"[\w .·|/-]+", sentence) and sentence.count("·") >= 2):
                continue
            key = set(re.findall(r"\b[\w-]{4,}\b", sentence.lower()))
            overlap = min(4, len(key & terms))
            score = weight + overlap * 2 + bool(CAPABILITY.search(sentence)) * 4 + bool(USE.search(sentence)) * 3 - min(index * .22, 8)
            ranked.append((score, index, offset, sentence))
    if not ranked:
        return ""
    order = sorted(ranked, key=lambda row: (-row[0], row[1], row[2]))
    if category == "Investigación":
        purpose = [row for row in order if PURPOSE.search(row[3])]
        results = [row for row in order if RESULT.search(row[3])]
        order = purpose[:1] + results[:2] + order
    elif category in {"Noticias", "Modelos"}:
        uses = [row for row in order if USE.search(row[3])]
        order = order[:1] + uses[:1] + order
    selected = []
    for _, _, _, sentence in order:
        words = set(re.findall(r"\b[\w-]+\b", sentence.lower())) - STOPWORDS
        if not words or any(len(words & prior) / min(len(words), len(prior)) > .64 for _, prior in selected):
            continue
        if len(sentence) + sum(len(text) + 1 for text, _ in selected) > 495:
            continue
        selected.append((sentence if sentence.endswith((".", "!", "?")) else sentence + ".", words))
        if len(selected) == 3:
            break
    excerpt = " ".join(text for text, _ in selected)
    return excerpt if len(excerpt) >= 90 else ""
