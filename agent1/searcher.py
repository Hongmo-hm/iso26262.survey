"""arXiv 및 Semantic Scholar API 검색 모듈."""

import ssl
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import json
from typing import Iterator

# 기업 환경 인증서 체인 문제 우회
_SSL_CTX = ssl.create_default_context()
_SSL_CTX.check_hostname = False
_SSL_CTX.verify_mode = ssl.CERT_NONE


# 검색 쿼리 목록
SEARCH_QUERIES = [
    "ISO 26262 functional safety autonomous driving",
    "end-to-end autonomous driving Level 3",
    "perception planning end-to-end self-driving",
    "multi-view camera autonomous driving BEV",
    "bird eye view perception autonomous",
    "occupancy network surround-view camera",
    "functional safety ASIL autonomous vehicle",
]

ARXIV_BASE = "https://export.arxiv.org/api/query"
S2_BASE = "https://api.semanticscholar.org/graph/v1/paper/search"
S2_FIELDS = "title,abstract,authors,year,externalIds,url"
REQUEST_DELAY = 1.5  # API rate limit 준수 (초)


def _fetch_url(url: str, timeout: int = 20) -> bytes:
    """URL 요청 (간단한 재시도 포함)."""
    req = urllib.request.Request(url, headers={"User-Agent": "multica-agent/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                if attempt == 3:
                    raise
                wait = 10 * (2 ** attempt)
                print(f"  rate limit (429), {wait}s 대기 후 재시도...")
                time.sleep(wait)
                continue
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
        except Exception as e:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def search_arxiv(query: str, max_results: int = 20) -> list[dict]:
    """arXiv API 검색 - 최신 순으로 반환."""
    params = urllib.parse.urlencode({
        "search_query": f"all:{query}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    })
    url = f"{ARXIV_BASE}?{params}"
    data = _fetch_url(url)

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(data)
    papers = []
    for entry in root.findall("atom:entry", ns):
        paper_id_raw = entry.findtext("atom:id", "", ns).strip()
        # arXiv ID 추출: http://arxiv.org/abs/2301.00001v1 -> arxiv:2301.00001
        arxiv_id = paper_id_raw.split("/abs/")[-1].split("v")[0]
        paper_id = f"arxiv:{arxiv_id}"

        title = (entry.findtext("atom:title", "", ns) or "").strip().replace("\n", " ")
        abstract = (entry.findtext("atom:summary", "", ns) or "").strip().replace("\n", " ")
        published = (entry.findtext("atom:published", "", ns) or "")[:10]
        authors = [
            a.findtext("atom:name", "", ns)
            for a in entry.findall("atom:author", ns)
        ]
        url = f"https://arxiv.org/abs/{arxiv_id}"

        if title:
            papers.append({
                "id": paper_id,
                "source": "arxiv",
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "url": url,
                "published_date": published,
            })
    return papers


def search_semantic_scholar(query: str, max_results: int = 20) -> list[dict]:
    """Semantic Scholar API 검색."""
    params = urllib.parse.urlencode({
        "query": query,
        "limit": max_results,
        "fields": S2_FIELDS,
    })
    url = f"{S2_BASE}?{params}"
    try:
        data = _fetch_url(url)
        result = json.loads(data)
    except Exception:
        return []

    papers = []
    for item in result.get("data", []):
        # 고유 ID: DOI 우선, 없으면 S2 paperId
        ext_ids = item.get("externalIds") or {}
        doi = ext_ids.get("DOI", "")
        s2_id = item.get("paperId", "")
        paper_id = f"doi:{doi}" if doi else f"s2:{s2_id}"

        title = (item.get("title") or "").strip()
        abstract = (item.get("abstract") or "").strip()
        year = item.get("year") or ""
        authors = [a.get("name", "") for a in (item.get("authors") or [])]
        paper_url = item.get("url") or (f"https://www.semanticscholar.org/paper/{s2_id}" if s2_id else "")

        if title:
            papers.append({
                "id": paper_id,
                "source": "semantic_scholar",
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "url": paper_url,
                "published_date": str(year),
            })
    return papers


def collect_all_papers(max_per_query: int = 15) -> Iterator[dict]:
    """모든 쿼리로 검색하고 결과를 순차 반환."""
    for query in SEARCH_QUERIES:
        for paper in search_arxiv(query, max_per_query):
            yield paper
        time.sleep(REQUEST_DELAY)

        for paper in search_semantic_scholar(query, max_per_query):
            yield paper
        time.sleep(REQUEST_DELAY)
