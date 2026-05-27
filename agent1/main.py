"""
일일 자율주행 자료 검색 및 관련성 평가 시스템 - Agent#1 진입점.

실행:
    python agent1/main.py [--dry-run]

옵션:
    --dry-run   실제 multica 코멘트 게시 없이 결과만 출력
"""

import sys
import json
import subprocess
from datetime import datetime
from pathlib import Path

# 로컬 모듈 경로 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent1.db import init_db, is_duplicate, save_paper, mark_passed_to_agent2, get_today_stats
from agent1.searcher import collect_all_papers
from agent1.scorer import calculate_relevance
from scripts.publish_report import publish

ISSUE_ID = "b9af0c1a-89a2-43cc-9fff-23a24e10e4c5"
RELEVANCE_THRESHOLD = 0.7
AGENT2_OUTPUT_FILE = Path(__file__).parent / "agent2_handoff.json"


def run(dry_run: bool = False) -> None:
    """일일 수집 실행."""
    print(f"[{datetime.utcnow().isoformat()}] Agent#1 시작")
    conn = init_db()

    new_count = 0
    dup_count = 0
    high_relevance: list[dict] = []

    for paper in collect_all_papers():
        if is_duplicate(conn, paper["id"]):
            dup_count += 1
            continue

        score = calculate_relevance(paper["title"], paper.get("abstract", ""))
        paper["relevance_score"] = score
        save_paper(conn, paper)
        new_count += 1

        if score >= RELEVANCE_THRESHOLD:
            high_relevance.append(paper)
            print(f"  [{score:.2f}] {paper['title'][:80]}")

    # Agent#2 전달 파일 저장
    if high_relevance:
        AGENT2_OUTPUT_FILE.write_text(
            json.dumps(high_relevance, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        mark_passed_to_agent2(conn, [p["id"] for p in high_relevance])

    stats = get_today_stats(conn)
    conn.close()

    summary = _build_summary(new_count, dup_count, stats, high_relevance)
    print("\n--- 수집 요약 ---")
    print(summary)

    if not dry_run:
        _post_comment(summary)
        print("[완료] 이슈 코멘트 게시됨")
        publish(summary, "agent1")


def _build_summary(new_count: int, dup_count: int, stats: dict, high_relevance: list[dict]) -> str:
    """일일 수집 요약 텍스트 생성."""
    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    lines = [
        f"## Agent#1 일일 수집 요약 — {date_str}",
        "",
        f"- 신규 수집: **{new_count}건**",
        f"- 중복 제거: {dup_count}건",
        f"- 관련성 0.7 이상 (Agent#2 전달): **{len(high_relevance)}건**",
        f"- 평균 관련성 점수: {stats['avg_score']}",
        "",
    ]

    if high_relevance:
        lines.append("### 주요 자료 (관련성 ≥ 0.7)")
        for p in sorted(high_relevance, key=lambda x: x["relevance_score"], reverse=True)[:10]:
            authors_str = ", ".join(p.get("authors", [])[:2])
            if len(p.get("authors", [])) > 2:
                authors_str += " 외"
            lines.append(
                f"- [{p['title'][:90]}]({p['url']}) "
                f"— 점수: {p['relevance_score']:.2f} | {p.get('published_date', '')} | {authors_str}"
            )
    else:
        lines.append("_관련성 기준을 충족하는 신규 자료 없음_")

    return "\n".join(lines)


def _post_comment(content: str) -> None:
    """multica CLI로 이슈 코멘트 게시."""
    subprocess.run(
        ["multica", "issue", "comment", "add", ISSUE_ID, "--content", content],
        check=True,
    )


if __name__ == "__main__":
    dry_run = "--dry-run" in sys.argv
    run(dry_run=dry_run)
