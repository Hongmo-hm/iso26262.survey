"""ISO26262 연구 자료 데이터베이스 모듈.

SQLite 기반으로 논문/자료 수집, 중복 확인, CRUD 기능을 제공한다.
"""
import sqlite3
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional


DB_PATH = Path(__file__).parent / "research_materials.db"


@dataclass
class Material:
    """수집된 연구 자료를 나타내는 데이터 클래스."""
    title: str
    url_doi: str
    relevance_score: float = 0.0
    summary: str = ""
    status: str = "collected"  # collected | processing | processed | archived
    collected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    id: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


def _connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """DB 스키마를 생성한다. 이미 존재하면 아무것도 하지 않는다."""
    with _connect(db_path) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS materials (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                title           TEXT    NOT NULL,
                url_doi         TEXT    NOT NULL,
                collected_at    TEXT    NOT NULL,
                relevance_score REAL    NOT NULL DEFAULT 0.0,
                summary         TEXT    NOT NULL DEFAULT '',
                status          TEXT    NOT NULL DEFAULT 'collected',
                url_doi_hash    TEXT    NOT NULL,
                title_hash      TEXT    NOT NULL,
                created_at      TEXT    NOT NULL,
                updated_at      TEXT    NOT NULL
            );

            CREATE UNIQUE INDEX IF NOT EXISTS uq_url_doi_hash
                ON materials(url_doi_hash);

            CREATE INDEX IF NOT EXISTS idx_title_hash
                ON materials(title_hash);

            CREATE INDEX IF NOT EXISTS idx_status
                ON materials(status);

            CREATE INDEX IF NOT EXISTS idx_relevance
                ON materials(relevance_score DESC);
        """)


def _hash(text: str) -> str:
    return hashlib.sha256(text.strip().lower().encode()).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def add(material: Material, db_path: Path = DB_PATH) -> int:
    """자료를 추가한다. 중복(URL/DOI 기준)이면 ValueError를 발생시킨다.

    Returns:
        삽입된 행의 id
    """
    now = _now()
    url_hash = _hash(material.url_doi)
    title_hash = _hash(material.title)
    try:
        with _connect(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO materials
                    (title, url_doi, collected_at, relevance_score, summary,
                     status, url_doi_hash, title_hash, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    material.title,
                    material.url_doi,
                    material.collected_at,
                    material.relevance_score,
                    material.summary,
                    material.status,
                    url_hash,
                    title_hash,
                    now,
                    now,
                ),
            )
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"중복 자료: url_doi='{material.url_doi}'")


def get(material_id: int, db_path: Path = DB_PATH) -> Optional[dict]:
    """id로 단일 자료를 조회한다."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM materials WHERE id = ?", (material_id,)
        ).fetchone()
    return dict(row) if row else None


def list_all(
    status: Optional[str] = None,
    min_relevance: float = 0.0,
    limit: int = 100,
    offset: int = 0,
    db_path: Path = DB_PATH,
) -> list[dict]:
    """자료 목록을 조회한다. status와 최소 관련성 점수로 필터링 가능."""
    query = "SELECT * FROM materials WHERE relevance_score >= ?"
    params: list = [min_relevance]
    if status:
        query += " AND status = ?"
        params.append(status)
    query += " ORDER BY relevance_score DESC, collected_at DESC LIMIT ? OFFSET ?"
    params += [limit, offset]
    with _connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def update(
    material_id: int,
    *,
    title: Optional[str] = None,
    relevance_score: Optional[float] = None,
    summary: Optional[str] = None,
    status: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> bool:
    """지정된 필드만 업데이트한다. 변경된 행이 없으면 False를 반환한다."""
    parts: list[str] = ["updated_at = ?"]
    params: list = [_now()]
    if title is not None:
        parts += ["title = ?", "title_hash = ?"]
        params += [title, _hash(title)]
    if relevance_score is not None:
        parts.append("relevance_score = ?")
        params.append(relevance_score)
    if summary is not None:
        parts.append("summary = ?")
        params.append(summary)
    if status is not None:
        parts.append("status = ?")
        params.append(status)
    params.append(material_id)
    with _connect(db_path) as conn:
        cursor = conn.execute(
            f"UPDATE materials SET {', '.join(parts)} WHERE id = ?", params
        )
    return cursor.rowcount > 0


def delete(material_id: int, db_path: Path = DB_PATH) -> bool:
    """자료를 삭제한다. 삭제된 행이 없으면 False를 반환한다."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM materials WHERE id = ?", (material_id,))
    return cursor.rowcount > 0


def is_duplicate(url_doi: str, db_path: Path = DB_PATH) -> bool:
    """URL/DOI 기준으로 중복 여부를 확인한다."""
    url_hash = _hash(url_doi)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT id FROM materials WHERE url_doi_hash = ?", (url_hash,)
        ).fetchone()
    return row is not None


def find_similar_titles(title: str, db_path: Path = DB_PATH) -> list[dict]:
    """동일한 제목 해시를 가진 자료를 반환한다 (제목 중복 검사)."""
    title_hash = _hash(title)
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM materials WHERE title_hash = ?", (title_hash,)
        ).fetchall()
    return [dict(r) for r in rows]


def stats(db_path: Path = DB_PATH) -> dict:
    """상태별 자료 수와 전체 통계를 반환한다."""
    with _connect(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) FROM materials").fetchone()[0]
        by_status = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM materials GROUP BY status"
        ).fetchall()
        avg_relevance = conn.execute(
            "SELECT AVG(relevance_score) FROM materials"
        ).fetchone()[0]
    return {
        "total": total,
        "by_status": {r["status"]: r["cnt"] for r in by_status},
        "avg_relevance_score": round(avg_relevance or 0.0, 4),
    }
