"""
Agent#2: 수집 자료 상세 분석 및 한국어 보고서 생성 시스템

Agent#1이 선별한 논문 목록을 읽고, 각 논문에 대해 3단계 내부 토론을 수행하여
한국어 분석 보고서를 생성한다.
"""

import os
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import anthropic

sys.path.insert(0, str(Path(__file__).parent.parent))
from scripts.publish_report import publish

MODEL = "claude-opus-4-7"
RELEVANCE_THRESHOLD = 0.75

# Multica 이슈 ID (Agent#1 결과가 게시된 이슈)
TARGET_ISSUE_ID = "HON-21"


@dataclass
class Paper:
    """논문 정보"""
    number: int
    title: str
    source: str
    authors: str
    relevance_score: float
    abstract: str
    why_selected: str


def run_multica(args: list[str]) -> str:
    """multica CLI 실행 후 stdout 반환"""
    result = subprocess.run(
        ["multica"] + args,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        raise RuntimeError(f"multica 오류: {result.stderr}")
    return result.stdout


def fetch_latest_agent1_comment(issue_id: str) -> str:
    """
    이슈에서 Agent#1이 가장 최근에 게시한 선별 목록 댓글 본문을 반환한다.
    '선별 목록' 또는 '자료 선별' 키워드로 식별.
    """
    output = run_multica(["issue", "comment", "list", issue_id, "--recent", "20", "--output", "json"])
    threads = json.loads(output)

    for thread in threads:
        content = thread.get("content", "")
        if ("선별 목록" in content or "자료 선별" in content) and "관련성 점수" in content:
            return content

    raise ValueError("Agent#1 선별 목록 댓글을 찾을 수 없습니다.")


def parse_papers(comment_text: str) -> list[Paper]:
    """
    Agent#1 댓글 본문에서 논문 목록을 파싱한다.
    실제 형식: ### N. [제목] / - **출처:** / - **저자:** / - **관련성 점수:** **0.85** / - **핵심 내용:**
    관련성 점수가 RELEVANCE_THRESHOLD 이상인 논문만 반환.
    """
    papers: list[Paper] = []

    # 각 논문 블록 분리: "### N." 패턴
    blocks = re.split(r"(?=###\s+\d+\.)", comment_text)

    for block in blocks:
        if not block.strip():
            continue

        header_match = re.match(r"###\s+(\d+)\.\s+(.+)", block)
        if not header_match:
            continue

        number = int(header_match.group(1))
        title = header_match.group(2).strip()

        def extract(pattern: str, default: str = "") -> str:
            m = re.search(pattern, block, re.IGNORECASE | re.DOTALL)
            return m.group(1).strip() if m else default

        source = extract(r"\*\*출처:\*\*\s*(.+?)(?:\n|$)")
        if not source:
            source = extract(r"출처[:\s]+(.+?)(?:\n|$)")

        authors = extract(r"\*\*저자:\*\*\s*(.+?)(?:\n|$)")
        if not authors:
            authors = extract(r"저자[:\s]+(.+?)(?:\n|$)")

        # 점수는 **0.85** 또는 0.85 형태 모두 처리 (:** ** 구분자 포함)
        score_str = extract(r"관련성\s*점수[^0-9]*([0-9]+\.[0-9]+)")
        try:
            score = float(score_str)
        except ValueError:
            score = 0.0

        abstract = extract(r"\*\*핵심\s*내용:\*\*\s*(.+?)(?=\n-\s|\n###|\Z)")
        if not abstract:
            abstract = extract(r"핵심\s*내용[:\s]+(.+?)(?=\n-\s|\n###|\Z)")

        if score >= RELEVANCE_THRESHOLD:
            papers.append(Paper(
                number=number,
                title=title,
                source=source,
                authors=authors,
                relevance_score=score,
                abstract=abstract,
                why_selected="",
            ))

    return papers


def analyze_paper(client: anthropic.Anthropic, paper: Paper) -> str:
    """
    단일 논문에 대해 3단계 내부 토론을 수행하고 한국어 분석 보고서를 반환한다.

    Stage 1 (분석): 핵심 기여점 및 방법론 요약
    Stage 2 (비판): 약점·한계 지적
    Stage 3 (종합): 최종 평가 및 적용 가능성
    """
    paper_context = f"""
논문 제목: {paper.title}
출처: {paper.source}
저자: {paper.authors}
관련성 점수: {paper.relevance_score}
초록/요약: {paper.abstract if paper.abstract else '(초록 없음 — 제목과 출처 기반으로 분석)'}
선별 이유: {paper.why_selected if paper.why_selected else '(ISO 26262 관련 논문)'}
"""

    # Stage 1: 분석
    stage1_prompt = f"""다음 논문을 ISO 26262 기능 안전성 프로젝트 관점에서 분석하라.

{paper_context}

**핵심 기여 3가지**를 간결하게 서술하고,
**방법론**을 bullet point 3~5개로 요약하라.
한국어로 작성. 영어 기술 용어는 그대로 사용 가능.
"""

    stage1_response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": stage1_prompt}],
    )
    stage1_text = next(
        (b.text for b in stage1_response.content if hasattr(b, "text")), ""
    )

    # Stage 2: 비판
    stage2_prompt = f"""다음 논문 분석 결과를 비판적으로 검토하라.

논문 정보:
{paper_context}

분석 결과:
{stage1_text}

**약점 및 한계 3가지**를 구체적으로 지적하라.
ISO 26262 실무 적용 시 주의해야 할 점도 포함.
한국어로 작성.
"""

    stage2_response = client.messages.create(
        model=MODEL,
        max_tokens=512,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": stage2_prompt}],
    )
    stage2_text = next(
        (b.text for b in stage2_response.content if hasattr(b, "text")), ""
    )

    # Stage 3: 종합
    stage3_prompt = f"""다음 논문의 분석 및 비판을 종합하여 최종 평가를 내려라.

논문 정보:
{paper_context}

분석:
{stage1_text}

비판:
{stage2_text}

**프로젝트 적용 가능성**을 1~5점 별점(★)으로 평가하고,
2~3문장으로 적용 가치를 설명하라.
형식: ★★★☆☆ (N/5)\n[설명]
한국어로 작성.
"""

    stage3_response = client.messages.create(
        model=MODEL,
        max_tokens=512,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": stage3_prompt}],
    )
    stage3_text = next(
        (b.text for b in stage3_response.content if hasattr(b, "text")), ""
    )

    # 최종 보고서 조합
    report = _build_report_block(paper, stage1_text, stage2_text, stage3_text)
    return report


def _build_report_block(
    paper: Paper,
    stage1: str,
    stage2: str,
    stage3: str,
) -> str:
    """분석 결과를 표준 보고서 형식으로 조합"""
    # 핵심 기여 파싱 시도 (Stage1 결과에서 번호 목록 추출)
    contributions = _extract_numbered_list(stage1, max_items=3)
    methodology = _extract_bullet_list(stage1)
    weaknesses = _extract_numbered_list(stage2, max_items=3)

    contributions_str = "\n".join(
        f"{i+1}. {c}" for i, c in enumerate(contributions)
    ) if contributions else stage1.strip()

    methodology_str = "\n".join(
        f"- {m}" for m in methodology
    ) if methodology else "(방법론 요약 없음)"

    weaknesses_str = "\n".join(
        f"- {w}" for w in weaknesses
    ) if weaknesses else stage2.strip()

    return f"""## 논문 {paper.number}
**제목:** {paper.title}
**출처:** {paper.source}
**저자:** {paper.authors}
**관련성 점수:** {paper.relevance_score}

### 핵심 기여 (3줄)
{contributions_str}

### 방법론 요약
{methodology_str}

### [분석] 강점
{stage1.strip()}

### [비판] 약점·한계
{weaknesses_str}

### [종합] 프로젝트 적용 가능성
{stage3.strip()}
"""


def _extract_numbered_list(text: str, max_items: int = 3) -> list[str]:
    """텍스트에서 번호 목록 항목 추출"""
    items = re.findall(r"^\s*\d+[.)]\s*(.+)$", text, re.MULTILINE)
    return items[:max_items]


def _extract_bullet_list(text: str) -> list[str]:
    """텍스트에서 bullet 목록 항목 추출"""
    return re.findall(r"^\s*[-*]\s*(.+)$", text, re.MULTILINE)


def build_report(papers: list[Paper], analyses: list[str]) -> str:
    """전체 일일 분석 보고서 조합"""
    date_str = _today_str()
    header = f"# Agent#2 분석 보고서 — {date_str}\n\n"
    header += f"분석 대상: {len(papers)}편 (관련성 점수 ≥ {RELEVANCE_THRESHOLD})\n\n"
    header += "---\n\n"
    return header + "\n---\n\n".join(analyses)


def _today_str() -> str:
    from datetime import date
    return date.today().strftime("%Y-%m-%d")


def post_report(issue_id: str, report: str, parent_comment_id: Optional[str] = None) -> None:
    """보고서를 Multica 이슈 댓글로 게시"""
    report_path = os.path.join(os.path.dirname(__file__), "_report_tmp.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    args = ["issue", "comment", "add", issue_id, "--content-file", report_path]
    if parent_comment_id:
        args += ["--parent", parent_comment_id]

    run_multica(args)
    os.remove(report_path)
    print(f"보고서 게시 완료: {issue_id}")


def main(issue_id: str = TARGET_ISSUE_ID) -> None:
    """Agent#2 메인 실행 함수"""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("오류: ANTHROPIC_API_KEY 환경 변수가 설정되지 않았습니다.", file=sys.stderr)
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    print(f"Agent#1 선별 목록 가져오는 중... (이슈: {issue_id})")
    comment_text = fetch_latest_agent1_comment(issue_id)

    papers = parse_papers(comment_text)
    if not papers:
        print("분석 대상 논문 없음 (관련성 점수 기준 미달 또는 파싱 실패)")
        return

    print(f"분석 대상 논문: {len(papers)}편")

    analyses: list[str] = []
    for paper in papers:
        print(f"  [{paper.number}] {paper.title[:50]}... 분석 중")
        report_block = analyze_paper(client, paper)
        analyses.append(report_block)

    final_report = build_report(papers, analyses)
    post_report(issue_id, final_report)
    publish(final_report, "agent2")
    print("완료.")


if __name__ == "__main__":
    issue = sys.argv[1] if len(sys.argv) > 1 else TARGET_ISSUE_ID
    main(issue)
