"""V7 prototype: live mechanochemistry literature discovery via OpenAlex.

Metadata + abstract based discovery, NOT full-text paper reading or LLM review.
No API key required for casual queries (OpenAlex limits apply); optional
OPENALEX_API_KEY via environment for larger workloads.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def reconstruct_abstract(inverted_index: object) -> str | None:
    """Convert OpenAlex's abstract_inverted_index back to readable text."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return None
    tokens = {}
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int) and not isinstance(pos, bool) and 0 <= pos < 20000:
                tokens[pos] = word
    if not tokens:
        return None
    # Inverted indices may have holes; preserve order and never fill with invented words.
    return " ".join(tokens[i] for i in sorted(tokens))


def keywords(query: str) -> list[str]:
    stop = {"a", "an", "and", "or", "the", "of", "in", "on", "for", "to", "with",
            "what", "are", "is", "how", "do", "does", "work", "study", "recent",
            "related", "papers", "literature", "mechanochemistry"}
    return [x for x in dict.fromkeys(re.findall(r"[a-z0-9]+", query.lower()))
            if len(x) > 2 and x not in stop]


def work_to_record(work: dict) -> dict | None:
    """Map a live search hit to a transparent bibliographic record."""
    title = work.get("display_name") or work.get("title")
    if not isinstance(title, str) or not title.strip():
        return None
    doi = work.get("doi")
    if not isinstance(doi, str) or not doi.startswith("https://doi.org/"):
        doi = None
    abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
    best = work.get("best_oa_location") or {}
    primary = work.get("primary_location") or {}
    pdf_url = best.get("pdf_url") if isinstance(best, dict) else None
    oa_url = (best.get("landing_page_url") or pdf_url) if isinstance(best, dict) else None
    if not oa_url and isinstance(primary, dict) and primary.get("is_oa"):
        oa_url = primary.get("landing_page_url") or primary.get("pdf_url")
        pdf_url = pdf_url or primary.get("pdf_url")
    urls = [doi, oa_url, pdf_url, work.get("id")]
    if any(url is not None and (not isinstance(url, str) or not url.startswith("https://"))
           for url in urls):
        # Untrusted metadata URLs are not passed on to a later downloader.
        oa_url = oa_url if isinstance(oa_url, str) and oa_url.startswith("https://") else None
        pdf_url = pdf_url if isinstance(pdf_url, str) and pdf_url.startswith("https://") else None
    auth = work.get("authorships") or []
    authors = [
        a.get("author", {}).get("display_name")
        for a in auth[:5] if isinstance(a, dict) and isinstance(a.get("author"), dict)
    ]
    return {
        "openalex_id": work.get("id"),
        "title": title.strip(),
        "doi": doi,
        "year": work.get("publication_year"),
        "publication_date": work.get("publication_date"),
        "journal": (primary.get("source") or {}).get("display_name") if isinstance(primary, dict) and isinstance(primary.get("source"), dict) else None,
        "authors": [a for a in authors if a],
        "cited_by_count": int(work.get("cited_by_count") or 0),
        "is_open_access": bool((work.get("open_access") or {}).get("is_oa")),
        "oa_landing_url": oa_url,
        "oa_pdf_url": pdf_url,
        "abstract": abstract,
        "reading_level": "ABSTRACT_ONLY" if abstract else "METADATA_ONLY",
        "full_text_read": False,
    }


def rank_record(record: dict, query: str) -> dict:
    """Simple explainable *relevance* scoring, not paper-quality estimation."""
    ks = keywords(query)
    title = record.get("title", "").lower()
    abstract = (record.get("abstract") or "").lower()
    title_hits = [k for k in ks if k in title]
    abstract_hits = [k for k in ks if k in abstract and k not in title_hits]
    score = 5 * len(title_hits) + 2 * len(abstract_hits)
    if record.get("is_open_access"):
        score += 1
    # Citation counts are descriptive context; never equate popularity with correctness.
    reasons = []
    if title_hits:
        reasons.append("Title matches: " + ", ".join(title_hits))
    if abstract_hits:
        reasons.append("Abstract matches: " + ", ".join(abstract_hits))
    if record.get("is_open_access"):
        reasons.append("Open-access copy identified (full text not yet read)")
    if not reasons:
        reasons.append("Retrieved by bibliographic search; relevance needs manual review")
    return {**record, "relevance_score": score, "recommendation_reasons": reasons,
            "ranking_note": "Keyword/metadata relevance only; not a scientific quality score"}


def search_openalex(query: str, *, limit: int = 12, since_year: int | None = None,
                    api_key: str | None = None) -> dict:
    """One transparent OpenAlex API call. Exceptions are reported to caller."""
    if not query.strip():
        raise ValueError("query must not be empty")
    if not 1 <= limit <= 50:
        raise ValueError("limit must be from 1 to 50")
    params = {"search": query, "per_page": limit, "select":
              "id,doi,display_name,publication_year,publication_date,abstract_inverted_index,"
              "authorships,best_oa_location,primary_location,open_access,cited_by_count"}
    if since_year is not None:
        if not 1900 <= since_year <= 2100:
            raise ValueError("since_year out of bounds")
        params["filter"] = f"from_publication_date:{since_year}-01-01"
    if api_key:
        params["api_key"] = api_key
    # The request URL is fixed to the trusted OpenAlex API host, avoiding arbitrary URL fetches.
    endpoint = "https://api.openalex.org/works?" + urlencode(params)
    request = Request(endpoint, headers={"User-Agent": "MechVerify-COF-LiteratureScout/0.1 (academic prototype)",
                                          "Accept": "application/json"})
    try:
        with urlopen(request, timeout=25) as response:
            payload = json.load(response)
    except HTTPError as err:
        if err.code == 429:
            raise RuntimeError("OpenAlex rate limit reached. Retry later or configure a free OPENALEX_API_KEY.") from err
        raise RuntimeError(f"OpenAlex returned HTTP {err.code}. Check the API response or query.") from err
    except (URLError, TimeoutError) as err:
        raise RuntimeError("Could not reach OpenAlex; check the Colab internet connection.") from err
    records = []
    seen = set()
    for work in payload.get("results", []):
        rec = work_to_record(work)
        if rec is None:
            continue
        identity = rec["doi"] or rec["openalex_id"] or rec["title"].lower()
        if identity in seen:
            continue
        seen.add(identity)
        records.append(rank_record(rec, query))
    records.sort(key=lambda x: (-x["relevance_score"], -(x["year"] or 0), x["title"].lower()))
    return {
        "query": query, "since_year": since_year,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "OpenAlex public bibliographic metadata and abstracts",
        "warning": ("No full-text analysis or Qwen reading performed. Recommendations rank search relevance, "
                    "not reliability or scientific merit. Open-access URLs may be inaccessible."),
        "count": len(records), "papers": records
    }


def main():
    p = argparse.ArgumentParser(description="Search mechanochemistry literature; rank abstract-level matches")
    p.add_argument("--query", default="mechanochemical synthesis covalent organic frameworks")
    p.add_argument("--since", type=int, default=None, help="Earliest publication year")
    p.add_argument("--limit", type=int, default=12)
    p.add_argument("--output", default="results/v7_literature.json")
    args = p.parse_args()
    report = search_openalex(args.query, limit=args.limit, since_year=args.since,
                             api_key=os.getenv("OPENALEX_API_KEY"))
    for idx, row in enumerate(report["papers"], 1):
        print(f"\n{idx}. {row['title']} ({row['year']})")
        print("   DOI:", row["doi"] or "not available")
        print("   Reading status:", row["reading_level"])
        print("   Relevance:", "; ".join(row["recommendation_reasons"]))
        print("   OA:", row["oa_landing_url"] or "not found")
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\nSaved to Colab workspace:", args.output, "(no automatic download)")


if __name__ == "__main__":
    main()
