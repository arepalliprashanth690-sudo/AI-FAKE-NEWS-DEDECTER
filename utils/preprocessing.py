import re
import html
from bs4 import BeautifulSoup


URL_RE = re.compile(r"https?://\S+", re.I)
SYMBOL_RE = re.compile(r"[^\w\s]")


def clean_text(text):
    text = html.unescape(str(text or ""))
    text = BeautifulSoup(text, "html.parser").get_text(" ")
    text = text.lower()
    text = URL_RE.sub(" ", text)
    text = SYMBOL_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

