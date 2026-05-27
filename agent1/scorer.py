"""관련성 점수 산출 (0.0~1.0) - 키워드 매칭 및 초록 분석 기반."""

import re


# 1차 키워드: 직접 관련 주제
PRIMARY_KEYWORDS = [
    "ISO 26262",
    "functional safety",
    "autonomous driving",
    "self-driving",
    "automated driving",
    "autonomous vehicle",
    "self-driving vehicle",
    "end-to-end autonomous",
    "end-to-end driving",
    "E2E autonomous",
    "E2E driving",
    "ASIL",
]

# 2차 키워드: 세부 기술
SECONDARY_KEYWORDS = [
    "BEV",
    "bird's eye view",
    "bird eye view",
    "occupancy network",
    "surround-view",
    "surround view",
    "multi-view camera",
    "multi-camera",
    "perception",
    "trajectory planning",
    "motion planning",
    "Level 3",
    "L3 autonomous",
    "safety-critical",
    "safety critical",
    "SOTIF",
    "ISO 21448",
    "sensor fusion",
    "LiDAR",
    "camera-only",
    "automotive safety",
]

# 시너지 보너스용 확장 키워드
SAFETY_KEYWORDS = {"ISO 26262", "functional safety", "ASIL", "SOTIF", "safety-critical",
                    "safety critical", "automotive safety", "ISO 21448"}

# 가중치
TITLE_PRIMARY_WEIGHT = 0.18
TITLE_SECONDARY_WEIGHT = 0.08
ABSTRACT_PRIMARY_WEIGHT = 0.10
ABSTRACT_SECONDARY_WEIGHT = 0.04

# 시너지 보너스: 안전 키워드 + 자율주행 키워드가 함께 있을 때
DRIVING_KEYWORDS = {"autonomous driving", "automated driving", "self-driving", "autonomous vehicle",
                     "end-to-end driving", "E2E driving", "E2E autonomous"}


def _count_matches(text: str, keywords: list[str]) -> int:
    """텍스트에서 키워드 매칭 수 반환 (대소문자 무시)."""
    text_lower = text.lower()
    count = 0
    for kw in keywords:
        # 단어 경계 기반 매칭
        pattern = re.escape(kw.lower())
        if re.search(pattern, text_lower):
            count += 1
    return count


def _matched_keywords(text: str, keywords: list[str]) -> set[str]:
    """매칭된 키워드 집합 반환."""
    text_lower = text.lower()
    matched = set()
    for kw in keywords:
        pattern = re.escape(kw.lower())
        if re.search(pattern, text_lower):
            matched.add(kw)
    return matched


def calculate_relevance(title: str, abstract: str) -> float:
    """
    제목과 초록을 기반으로 관련성 점수(0.0~1.0) 산출.

    채점 기준:
    - 제목 1차 키워드: 건당 0.18 (최대 0.36)
    - 제목 2차 키워드: 건당 0.08 (최대 0.24)
    - 초록 1차 키워드: 건당 0.10 (최대 0.30)
    - 초록 2차 키워드: 건당 0.04 (최대 0.20)
    - 안전+자율주행 시너지 보너스: 0.10
    """
    score = 0.0

    title_primary = _count_matches(title, PRIMARY_KEYWORDS)
    title_secondary = _count_matches(title, SECONDARY_KEYWORDS)
    abstract_primary = _count_matches(abstract, PRIMARY_KEYWORDS)
    abstract_secondary = _count_matches(abstract, SECONDARY_KEYWORDS)

    score += min(title_primary * TITLE_PRIMARY_WEIGHT, 0.36)
    score += min(title_secondary * TITLE_SECONDARY_WEIGHT, 0.24)
    score += min(abstract_primary * ABSTRACT_PRIMARY_WEIGHT, 0.30)
    score += min(abstract_secondary * ABSTRACT_SECONDARY_WEIGHT, 0.20)

    # 시너지 보너스
    all_text = f"{title} {abstract}"
    matched_safety = _matched_keywords(all_text, list(SAFETY_KEYWORDS))
    matched_driving = _matched_keywords(all_text, list(DRIVING_KEYWORDS))
    if matched_safety and matched_driving:
        score += 0.10

    return round(min(score, 1.0), 4)
