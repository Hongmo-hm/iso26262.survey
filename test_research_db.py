"""research_db 모듈 동작 검증 스크립트."""
import tempfile
import shutil
from pathlib import Path
import research_db as db


def run_tests():
    tmp = Path(tempfile.mkdtemp())
    test_db = tmp / "test.db"
    try:

        # 1. 스키마 초기화
        db.init_db(test_db)
        print("[OK] init_db: 스키마 생성")

        # 2. 자료 추가
        m1 = db.Material(
            title="Functional Safety ISO 26262 Overview",
            url_doi="https://doi.org/10.1234/iso26262.overview",
            relevance_score=0.95,
            summary="ISO 26262 표준의 전반적인 소개 및 ASIL 분류 체계 설명",
        )
        id1 = db.add(m1, test_db)
        assert isinstance(id1, int) and id1 > 0
        print(f"[OK] add: id={id1}")

        # 3. 두 번째 자료 추가
        m2 = db.Material(
            title="AUTOSAR Adaptive Platform Safety",
            url_doi="https://doi.org/10.5678/autosar.safety",
            relevance_score=0.82,
            summary="AUTOSAR Adaptive 플랫폼의 기능 안전 메커니즘 분석",
        )
        id2 = db.add(m2, test_db)
        print(f"[OK] add 두 번째: id={id2}")

        # 4. 중복 추가 시 ValueError
        try:
            db.add(m1, test_db)
            assert False, "중복 허용됨 — 버그"
        except ValueError as e:
            print(f"[OK] 중복 방지: {e}")

        # 5. is_duplicate 확인
        assert db.is_duplicate(m1.url_doi, test_db) is True
        assert db.is_duplicate("https://doi.org/99.9999/new", test_db) is False
        print("[OK] is_duplicate")

        # 6. get
        row = db.get(id1, test_db)
        assert row is not None
        assert row["title"] == m1.title
        assert row["relevance_score"] == 0.95
        print(f"[OK] get: title='{row['title']}'")

        # 7. list_all
        rows = db.list_all(db_path=test_db)
        assert len(rows) == 2
        assert rows[0]["relevance_score"] >= rows[1]["relevance_score"]  # 정렬 확인
        print(f"[OK] list_all: {len(rows)}개, relevance 내림차순 정렬")

        # 8. list_all 필터
        rows_high = db.list_all(min_relevance=0.9, db_path=test_db)
        assert len(rows_high) == 1
        print(f"[OK] list_all 필터(min_relevance=0.9): {len(rows_high)}개")

        # 9. update
        ok = db.update(id1, status="processed", relevance_score=0.97, db_path=test_db)
        assert ok
        updated = db.get(id1, test_db)
        assert updated["status"] == "processed"
        assert updated["relevance_score"] == 0.97
        print("[OK] update: status와 relevance_score 변경")

        # 10. find_similar_titles (동일 제목 중복 탐지)
        m3 = db.Material(
            title="  Functional Safety ISO 26262 Overview  ",  # 앞뒤 공백, 대소문자 동일
            url_doi="https://doi.org/99.0000/different-url",
            relevance_score=0.5,
        )
        similars = db.find_similar_titles(m3.title, test_db)
        assert len(similars) == 1
        print(f"[OK] find_similar_titles: '{similars[0]['title']}' 탐지")

        # 11. stats
        s = db.stats(test_db)
        assert s["total"] == 2
        print(f"[OK] stats: {s}")

        # 12. delete
        assert db.delete(id2, test_db)
        assert db.get(id2, test_db) is None
        assert db.stats(test_db)["total"] == 1
        print("[OK] delete")

        print("\n모든 테스트 통과.")
    finally:
        # Windows WAL 파일 잠금 해제 후 정리 (오류 무시)
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    run_tests()
