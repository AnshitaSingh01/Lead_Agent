import html as htmllib
import re

from bs4 import BeautifulSoup
from markdownify import markdownify

NOISE_TAGS = ["script", "style", "svg", "noscript", "iframe", "nav", "footer", "form", "img"]
EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
LINKEDIN_RE = re.compile(r"https?://(?:[a-z]+\.)?linkedin\.com/(?:in|company)/[A-Za-z0-9_%-]+")
JUNK_EMAIL = ("example.", "sentry", "yourcompany", ".png", ".jpg", ".webp", ".svg")
PRIORITY = ["about", "team", "company", "contact", "pricing"]
MAX_TOTAL_CHARS = 16_000  # lagbhag 4k tokens


def _decode(raw: str) -> str:
    """\\u003e aur &#64; jaise escapes ko normal characters banata hai."""
    raw = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), raw)
    return htmllib.unescape(raw)


def extract_emails(html: str) -> set[str]:
    found = (e.lower() for e in EMAIL_RE.findall(_decode(html)))
    return {e for e in found if not any(j in e for j in JUNK_EMAIL)}


def extract_linkedin(html: str) -> set[str]:
    return set(LINKEDIN_RE.findall(html))


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(NOISE_TAGS):
        tag.decompose()
    text = markdownify(str(soup.body or soup), strip=["a"])
    lines = (line.strip() for line in text.splitlines())
    return "\n".join(dict.fromkeys(line for line in lines if line))  # duplicate lines hatao


def _rank(url: str) -> int:
    path = url.split("://")[-1].partition("/")[2].lower()
    if not path:
        return 0  # homepage sabse pehle
    return next((i for i, k in enumerate(PRIORITY, 1) if k in path), len(PRIORITY) + 1)


def build_context(pages: dict[str, str]) -> str:
    chunks, used = [], 0
    for url in sorted(pages, key=_rank):
        limit = 6_000 if ("about" in url or "team" in url) else 3_000
        chunk = f"## PAGE: {url}\n{clean_html(pages[url])[:limit]}"
        chunk = chunk[: MAX_TOTAL_CHARS - used]
        if not chunk:
            break
        chunks.append(chunk)
        used += len(chunk)
    return "\n\n".join(chunks)