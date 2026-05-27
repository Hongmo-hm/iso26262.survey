"""
생성된 보고서를 gh-pages 브랜치에 커밋하여 GitHub Pages에 배포한다.

사용법:
    from scripts.publish_report import publish
    publish(report_markdown, "agent1")  # report_type: agent1 | agent2 | iso26262
"""

import subprocess
import tempfile
from collections import defaultdict
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent

LABEL_MAP = {
    "agent1": "논문 검색 결과 (Agent#1)",
    "agent2": "분석 보고서 (Agent#2)",
    "iso26262": "ISO26262 업데이트",
}


def publish(report_content: str, report_type: str) -> None:
    """보고서를 gh-pages 브랜치에 게시한다. 실패해도 예외를 전파하지 않는다."""
    try:
        _publish(report_content, report_type)
    except Exception as e:
        print(f"[publish] 경고: gh-pages 배포 실패 — {e}")


def _publish(report_content: str, report_type: str) -> None:
    date_str = date.today().strftime("%Y-%m-%d")
    filename = f"reports/{date_str}-{report_type}.md"

    subprocess.run(
        ["git", "fetch", "origin", "gh-pages"],
        cwd=REPO_ROOT,
        capture_output=True,
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        subprocess.run(
            ["git", "worktree", "add", tmpdir, "origin/gh-pages"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
        )
        try:
            report_path = Path(tmpdir) / filename
            report_path.parent.mkdir(exist_ok=True)
            report_path.write_text(report_content, encoding="utf-8")

            _update_index(Path(tmpdir))

            subprocess.run(["git", "add", "-A"], cwd=tmpdir, check=True, capture_output=True)
            result = subprocess.run(
                ["git", "commit", "-m", f"docs: {report_type} 보고서 {date_str}"],
                cwd=tmpdir,
                capture_output=True,
                text=True,
            )
            if result.returncode != 0 and "nothing to commit" not in result.stdout + result.stderr:
                raise RuntimeError(result.stderr)

            subprocess.run(
                ["git", "push", "origin", "HEAD:gh-pages"],
                cwd=tmpdir,
                check=True,
                capture_output=True,
            )
            print(f"[publish] {filename} → gh-pages 배포 완료")
        finally:
            subprocess.run(
                ["git", "worktree", "remove", "--force", tmpdir],
                cwd=REPO_ROOT,
                capture_output=True,
            )


def _update_index(pages_root: Path) -> None:
    """reports/ 폴더를 스캔하여 index.md 갱신"""
    reports_dir = pages_root / "reports"
    reports = sorted(reports_dir.glob("*.md"), reverse=True) if reports_dir.exists() else []

    by_date: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for r in reports:
        parts = r.stem.split("-", 3)
        if len(parts) == 4:
            date_key = f"{parts[0]}-{parts[1]}-{parts[2]}"
            agent = parts[3]
            by_date[date_key].append((agent, r.name))

    lines = [
        "---",
        'title: "ISO26262 자율주행 자료수집 대시보드"',
        "layout: default",
        "---",
        "",
        "# ISO26262 자율주행 자료수집 대시보드",
        "",
        "> E2E 자율주행 Level3 (멀티뷰 카메라 기반) — 논문 자동 수집 및 분석",
        ">",
        f"> 마지막 업데이트: {date.today().strftime('%Y-%m-%d')}",
        "",
        "---",
        "",
        "## 보고서 목록",
        "",
    ]

    for date_key in sorted(by_date.keys(), reverse=True):
        lines.append(f"### {date_key}")
        for agent, fname in sorted(by_date[date_key]):
            label = LABEL_MAP.get(agent, agent)
            lines.append(f"- [{label}](reports/{fname})")
        lines.append("")

    if not by_date:
        lines.append("_아직 보고서가 없습니다._")

    (pages_root / "index.md").write_text("\n".join(lines), encoding="utf-8")
