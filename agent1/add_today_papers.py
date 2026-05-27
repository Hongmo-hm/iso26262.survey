"""2026-05-27 신규 수집 논문을 DB에 추가하는 스크립트."""

import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).parent.parent))
from agent1.db import init_db, is_duplicate, save_paper

TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")

NEW_PAPERS = [
    {
        "id": "arxiv:2603.08521",
        "source": "arxiv",
        "title": "OccTrack360: 4D Panoptic Occupancy Tracking from Surround-View Fisheye Cameras",
        "abstract": (
            "OccTrack360 is a new benchmark for 4D panoptic occupancy tracking from "
            "surround-view fisheye cameras. Addresses the lack of benchmarks supporting "
            "surround-view fisheye sensing, long temporal sequences, and instance-level "
            "voxel tracking. Proposes FoSOcc with Center Focusing Module (CFM) and "
            "Spherical Lift Module (SLM) for fisheye occupancy tracking."
        ),
        "authors": ["YouthZest-Lin et al."],
        "url": "https://arxiv.org/abs/2603.08521",
        "published_date": "2026-03",
        "relevance_score": 0.80,
    },
    {
        "id": "arxiv:2604.27807",
        "source": "arxiv",
        "title": (
            "Autonomous Systems Dependability in the era of AI: Design Challenges in "
            "Safety, Security, Reliability and Certification"
        ),
        "abstract": (
            "Addresses design of embedded safety-critical systems in automotive and "
            "autonomous platforms, focusing on challenges from AI/ML integration. "
            "Traditional methods for reliability, safety, and security management fall "
            "short with AI's non-determinism. Holistic approach spanning multiple "
            "abstraction layers required. DATE 2026 conference."
        ),
        "authors": [
            "Behnaz Ranjbar", "Kirankumar Raveendiran", "Sudeep Pasricha",
            "Samarjit Chakraborty", "Cecilia Carbonelli", "Akash Kumar",
        ],
        "url": "https://arxiv.org/abs/2604.27807",
        "published_date": "2026-04",
        "relevance_score": 0.80,
    },
    {
        "id": "arxiv:2604.09059",
        "source": "arxiv",
        "title": "Learning Vision-Language-Action World Models for Autonomous Driving",
        "abstract": (
            "VLA-World unifies predictive imagination with reflective reasoning for "
            "autonomous driving. Uses action-derived feasible trajectory to guide "
            "next-frame image generation, capturing spatial-temporal cues of "
            "environment evolution. From Shanghai Jiao Tong University and Huawei."
        ),
        "authors": ["Researchers from SJTU and Huawei"],
        "url": "https://arxiv.org/abs/2604.09059",
        "published_date": "2026-04-10",
        "relevance_score": 0.78,
    },
    {
        "id": "arxiv:2603.27287",
        "source": "arxiv",
        "title": "Uni-World VLA: Interleaved World Modeling and Planning for Autonomous Driving",
        "abstract": (
            "Unified VLA model that interleaves future frame prediction and trajectory "
            "planning step by step. Alternates between predicting future frames and ego "
            "actions, enabling planning decisions continuously conditioned on imagined "
            "observations. Incorporates monocular depth for geometric cues. Fudan "
            "University, Li Auto, University of Surrey."
        ),
        "authors": ["Fudan University, Shanghai Innovation Institute, Li Auto, University of Surrey"],
        "url": "https://arxiv.org/abs/2603.27287",
        "published_date": "2026-03-28",
        "relevance_score": 0.77,
    },
    {
        "id": "arxiv:2604.02714",
        "source": "arxiv",
        "title": "ExploreVLA: Dense World Modeling and Exploration for End-to-End Autonomous Driving",
        "abstract": (
            "Addresses lack of exploration and sparse supervision in VLA-based autonomous "
            "driving. Augments trajectory prediction with future RGB and depth image "
            "generation as dense world modeling objectives. World model uncertainty "
            "measures novelty for intrinsic exploration reward. 93.7 PDMS on NAVSIM v1 "
            "with single-view camera. Bosch Research North America + UW-Madison."
        ),
        "authors": ["Bosch Research North America, University of Wisconsin-Madison"],
        "url": "https://arxiv.org/abs/2604.02714",
        "published_date": "2026-04-03",
        "relevance_score": 0.77,
    },
    {
        "id": "arxiv:2601.22927",
        "source": "arxiv",
        "title": "Toward Fully Autonomous Driving: AI, Challenges, Opportunities, and Needs",
        "abstract": (
            "Reviews state of automated driving, AI capabilities outperforming classical "
            "approaches, and challenges of safety and transferability. Analyzes the "
            "transition to fully autonomous driving in the open world context. "
            "Identifies needs and research questions. IEEE Access, January 2026. "
            "Ulm University."
        ),
        "authors": ["Lars Ullrich", "Michael Buchholz", "Klaus Dietmayer", "Knut Graichen"],
        "url": "https://arxiv.org/abs/2601.22927",
        "published_date": "2026-01-30",
        "relevance_score": 0.75,
    },
    {
        "id": "arxiv:2605.07649",
        "source": "arxiv",
        "title": (
            "Operating Within the Operational Design Domain: Zero-Shot Perception "
            "with Vision-Language Models"
        ),
        "abstract": (
            "VLMs as zero-shot ODD sensors for autonomous driving. ODD defines specific "
            "conditions for ADS operation; dependable ODD perception is essential for "
            "safe implementation and regulatory auditing. VLMs integrate visual "
            "recognition and language reasoning without task-specific training data."
        ),
        "authors": ["Authors from May 2026"],
        "url": "https://arxiv.org/abs/2605.07649",
        "published_date": "2026-05-08",
        "relevance_score": 0.73,
    },
    {
        "id": "arxiv:2605.07370",
        "source": "arxiv",
        "title": (
            "MORPH-U: Multi-Objective Resilient Motion Planning for V2X-Enabled "
            "Autonomous Driving in High-Uncertainty Environments via Simulation"
        ),
        "abstract": (
            "CARLA-based closed-loop stack fusing LiDAR/radar/camera with V2X "
            "(CAM/DENM) into Local Dynamic Map. Triggers Hybrid-A* replanning on "
            "validated hazards. Multi-objective formulation over tracking error, safety "
            "margin (TTC), responsiveness, smoothness with Pareto-frontier analysis."
        ),
        "authors": ["Shih-Yu Lai"],
        "url": "https://arxiv.org/abs/2605.07370",
        "published_date": "2026-05-08",
        "relevance_score": 0.72,
    },
]


def main() -> None:
    conn = init_db()
    added = 0
    skipped = 0
    for paper in NEW_PAPERS:
        if is_duplicate(conn, paper["id"]):
            skipped += 1
            print(f"[SKIP] {paper['title'][:60]}")
        else:
            save_paper(conn, paper)
            added += 1
            print(f"[ADD]  [{paper['relevance_score']:.2f}] {paper['title'][:60]}")
    conn.close()
    print(f"\n추가: {added}건, 중복: {skipped}건")


if __name__ == "__main__":
    main()
