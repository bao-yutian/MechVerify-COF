"""Fetch one user-selected paper, retain locations and rank claim-relevant passages."""
import io
import ipaddress
import json
import os
import re
import socket
from collections import Counter
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .v7_scout import reconstruct_abstract, work_to_record

LIMIT = 25 * 1024 * 1024


def public_url(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password or parts.port not in (None, 443):
        raise ValueError("Expected a public HTTPS paper URL")
    for address in socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(address[4][0]).is_global:
            raise ValueError("Expected a public publisher or archive")
    return url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, public_url(newurl))


def download(url):
    req = Request(public_url(url), headers={"User-Agent": "MechVerify-COF/0.1"})
    with build_opener(Redirect()).open(req, timeout=20) as response:
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Document exceeds 25 MiB")
        return response.geturl(), raw


def passages(raw, url):
    if raw.startswith(b"%PDF-"):
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
        out = []
        try:
            for i, page in enumerate(PdfReader(io.BytesIO(raw)).pages, 1):
                for paragraph in re.split(r"\n\s*\n", page.extract_text() or ""):
                    out.extend(chunks(paragraph, url, "PDF_TEXT", page=i))
        except PyPdfError as exc:
            raise ValueError("Unreadable PDF") from exc
        return out
    from lxml import html
    if not raw.strip():
        return []
    doc = html.fromstring(raw)
    out = []
    section = ""
    for el in doc.xpath("//h1|//h2|//h3|//h4|//p"):
        if el.xpath("ancestor::nav|ancestor::aside|ancestor::footer|ancestor::header"):
            continue
        text = ' '.join(el.text_content().split())
        if el.tag != "p":
            section = text
            if re.fullmatch(r"(?:\d+[. ]*)?(?:References|Bibliography)", text, re.I):
                break
            continue
        abstract = re.search(r"\babstract\b", section, re.I)
        body = re.search(r"\b(introduction|results|discussion|conclusions?|experimental|methods|synthesis|characteri[sz]ation)\b", section, re.I)
        if abstract or body:
            out.extend(chunks(text, url, "ABSTRACT_ONLY" if abstract else "BODY_TEXT", section=section))
    return out


def chunks(text, url, level, **locator):
    words = text.split()
    return [dict(text=" ".join(words[i:i+180]), url=url, level=level, **locator)
            for i in range(0,len(words),160) if i == 0 or i+20 < len(words)]


def get_paper(source, fetch=download):
    """Try DOI/publisher, then OpenAlex OA locations for recognized DOIs."""
    if isinstance(source, Path):
        if source.stat().st_size > LIMIT:
            raise ValueError("Document exceeds 25 MiB")
        raw = source.read_bytes()
        if not raw.startswith(b"%PDF-"):
            raise ValueError("Local fallback requires a PDF")
        return passages(raw, source.name), []
    doi = re.fullmatch(r"(?:https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/\S+)", source.strip(), re.I)
    url = "https://doi.org/"+doi[1] if doi else source
    identifier = doi[1] if doi else None
    attempts, abstracts = [], []
    tried = set()
    def inspect(candidate, follow_pdf=True):
        nonlocal identifier
        if candidate in tried:
            return []
        tried.add(candidate)
        try:
            final, raw = fetch(candidate)
            rows = passages(raw, final)
            if follow_pdf and not raw.startswith(b"%PDF-") and not any(r["level"]=="BODY_TEXT" for r in rows):
                from lxml import html
                if raw.strip():
                    doc = html.fromstring(raw)
                    ids = doc.xpath('//meta[@name="citation_doi"]/@content')
                    if not identifier and ids and re.fullmatch(r"10\.\d{4,9}/\S+", ids[0], re.I):
                        identifier = ids[0]
                    for link in doc.xpath('//meta[@name="citation_pdf_url"]/@content')[:1]:
                        pdf = inspect(urljoin(final,link), follow_pdf=False)
                        if any(r["level"]=="PDF_TEXT" for r in pdf):
                            return pdf
            attempts.append(dict(url=candidate, passages=len(rows)))
            return rows
        except (OSError, URLError, ValueError, SyntaxError, RuntimeError) as exc:
            attempts.append(dict(url=candidate, error=type(exc).__name__))
            return []
    rows = inspect(url)
    if any(p["level"] != "ABSTRACT_ONLY" for p in rows):
        return rows, attempts
    abstracts.extend(rows)
    if identifier:
        api = "https://api.openalex.org/works/https://doi.org/"+identifier
        key = os.getenv("OPENALEX_API_KEY")
        try:
            _, raw = fetch(api + ("?"+urlencode({"api_key":key}) if key else ""))
            work = json.loads(raw)
            record = work_to_record(work) or {}
            for loc in dict.fromkeys([record.get("oa_pdf_url"),record.get("oa_landing_url")]):
                if loc and loc != url:
                    rows = inspect(loc)
                    if any(p["level"] != "ABSTRACT_ONLY" for p in rows):
                        return rows, attempts
                    abstracts.extend(rows)
            if not abstracts:
                abstracts.extend(chunks(reconstruct_abstract(work.get("abstract_inverted_index")) or "",
                                        url, "ABSTRACT_ONLY", section="OpenAlex abstract"))
        except (ValueError,OSError) as exc:
            attempts.append(dict(url=api,error=type(exc).__name__))
    return abstracts, attempts


def retrieve(claim, rows, k=3):
    """Lexical ranking with inverse document frequency and stable source-order ties."""
    import math
    def tokens(text):
        return set(re.findall(r"[\w]+(?:[-.][\w]+)*", text.lower())) - {
            "of","for","the","a","an","with","in","and","by","was","at","to","is"}
    terms = [tokens(r["text"]) for r in rows]
    df = Counter(t for words in terms for t in words)
    query = tokens(claim)
    scores = [sum(math.log1p(len(rows)/df[t]) for t in words & query) for words in terms]
    return [dict(rows[i],passage_id=f"p{i+1}") for i in sorted(range(len(rows)),
            key=lambda i:-scores[i])[:k] if scores[i]>0]
