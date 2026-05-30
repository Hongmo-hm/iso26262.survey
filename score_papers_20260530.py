"""2026-05-30 일일 신규 자료 관련성 점수 계산 및 DB 저장."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from agent1.scorer import calculate_relevance
from agent1.db import init_db, is_duplicate, save_paper, mark_passed_to_agent2

# 기존 DB에 없는 신규 논문 목록 (2025-11 ~ 2026-05)
# 이전 수집 자료 제외 확인: research_db.json (36건, ~2026-05-27) + agent2_handoff.json (4건, 2026-05-29)
papers = [
    {
        "id": "arxiv:2511.22865",
        "source": "arxiv",
        "title": "SUPER-AD: Semantic Uncertainty-aware Planning for End-to-End Robust Autonomous Driving",
        "abstract": "End-to-end autonomous driving E2E framework camera-only for self-driving vehicle. Semantic uncertainty-aware drivability map captures both semantic structure and geometric layout in BEV bird eye view space. Lane-following regularization for safety-critical scenarios trajectory planning. Surround-view camera perception NAVSIM benchmark evaluation. Autonomous vehicle end-to-end driving safety evaluation. E2E autonomous driving perception planning.",
        "authors": ["Wonjeong Ryu", "Seungjun Yu", "Seokha Moon", "Hojun Choi", "Jinkyu Kim", "Hyunjung Shim"],
        "url": "https://arxiv.org/abs/2511.22865",
        "published_date": "2025-11-28",
    },
    {
        "id": "arxiv:2511.22264",
        "source": "arxiv",
        "title": "DriveVGGT: Calibration-Constrained Visual Geometry Transformers for Multi-Camera Autonomous Driving",
        "abstract": "DriveVGGT adapts Visual Geometry Grounded Transformer for multi-camera autonomous driving perception. Multi-view camera 360-degree surround-view camera rig with sparse spatial overlap. Temporal Video Attention Multi-camera Consistency Attention for depth and pose estimation. Autonomous driving BEV bird eye view representation. Self-driving vehicle perception multi-camera surround-view. Camera-only autonomous driving perception autonomous vehicle.",
        "authors": ["Xiaosong Jia", "Yanhao Liu", "Yu Hong", "Renqiu Xia", "Junchi Yan"],
        "url": "https://arxiv.org/abs/2511.22264",
        "published_date": "2025-11-27",
    },
    {
        "id": "arxiv:2512.10947",
        "source": "arxiv",
        "title": "Flex: Towards Efficient and Effective Multi-Camera Encoding for End-to-End Driving",
        "abstract": "Flex efficient scene encoder for multi-camera end-to-end autonomous driving. Learnable scene tokens encode multi-view camera information across cameras and timesteps. End-to-end driving autonomous driving multi-camera surround-view camera-only. Self-driving vehicle trajectory planning perception planning end-to-end autonomous. BEV bird eye view occupancy representation autonomous vehicle.",
        "authors": ["Jiawei Yang", "Ziyu Chen", "Yurong You", "Yan Wang", "Boris Ivanovic", "Marco Pavone"],
        "url": "https://arxiv.org/abs/2512.10947",
        "published_date": "2025-12-11",
    },
    {
        "id": "arxiv:2601.18850",
        "source": "arxiv",
        "title": "Towards Safety-Compliant Transformer Architectures for Automotive Systems",
        "abstract": "Safety-compliant transformer architectures for automotive systems functional safety ISO 26262 ASIL autonomous vehicle applications. Multimodal foundation models independent modality-specific encoders fuse representations for continued operation under sensor failure. Bridging deep learning with functional safety practices for autonomous driving. Automotive safety ASIL safety-critical AI functional safety autonomous vehicle.",
        "authors": ["Sven Kirchner", "Nils Purschke", "Chengdong Wu", "Alois Knoll"],
        "url": "https://arxiv.org/abs/2601.18850",
        "published_date": "2026-01-26",
    },
    {
        "id": "arxiv:2602.06521",
        "source": "arxiv",
        "title": "DriveWorld-VLA: Unified Latent-Space World Modeling with Vision-Language-Action for Autonomous Driving",
        "abstract": "DriveWorld-VLA unifies world modeling and planning within a latent space for autonomous driving. Vision-language-action VLA model tightly integrates world model at representation level. End-to-end autonomous driving planning multi-camera perception trajectory planning. Self-driving vehicle motion planning BEV bird eye view scene modeling. Autonomous vehicle end-to-end driving E2E driving evaluation. NAVSIMv1 NAVSIMv2 nuScenes benchmark.",
        "authors": ["Feiyang Jia", "Lin Liu", "Ziying Song", "Caiyan Jia", "Long Chen"],
        "url": "https://arxiv.org/abs/2602.06521",
        "published_date": "2026-02-06",
    },
    {
        "id": "arxiv:2603.15185",
        "source": "arxiv",
        "title": "What Matters for Scalable and Robust Learning in End-to-End Driving Planners?",
        "abstract": "End-to-end autonomous driving E2E driving planner architectural design choices. High-resolution BEV bird eye view perceptual representations disentangled trajectory planning generative planning. BevAD streamlined E2E architecture Bench2Drive benchmark imitation learning. E2E autonomous driving camera-only multi-view camera perception. Self-driving vehicle trajectory planning motion planning autonomous vehicle end-to-end driving scalable.",
        "authors": ["David Holtz", "Niklas Hanselmann", "Simon Doll", "Marius Cordts", "Bernt Schiele"],
        "url": "https://arxiv.org/abs/2603.15185",
        "published_date": "2026-03-16",
    },
    {
        "id": "arxiv:2604.03325",
        "source": "arxiv",
        "title": "Safety-Aligned 3D Object Detection: Single-Vehicle, Cooperative, and End-to-End Perspectives",
        "abstract": "Safety-aligned 3D object detection for autonomous driving evaluating and optimizing detection with explicit focus on safety-critical errors. Safety metrics NDS-USC loss functions EC-IoU for autonomous vehicle perception. Cooperative perception between vehicles for Vision Zero safety goals. End-to-end autonomous driving SparseDrive 30% collision rate reduction. Autonomous driving functional safety perception safety-critical evaluation. Automated driving safety ADAS.",
        "authors": ["Brian Hsuan-Cheng Liao", "Chih-Hong Cheng", "Hasan Esen", "Alois Knoll"],
        "url": "https://arxiv.org/abs/2604.03325",
        "published_date": "2026-04-02",
    },
    {
        "id": "arxiv:2605.10386",
        "source": "arxiv",
        "title": "GuardAD: Safeguarding Autonomous Driving MLLMs via Markovian Safety Logic",
        "abstract": "GuardAD safeguards autonomous driving multimodal LLMs via Markovian safety logic formulation. End-to-end autonomous driving safety MLLM safety-critical scenarios. Neuro-symbolic logic models safety across traffic participants for self-driving vehicle. Autonomous driving accident prevention collision rate reduction 32%. Functional safety autonomous vehicle E2E driving safety evaluation ADAS.",
        "authors": ["Tianyuan Zhang", "Peng Yue", "Zihao Peng", "Jiangfan Liu", "Aishan Liu", "Xianglong Liu"],
        "url": "https://arxiv.org/abs/2605.10386",
        "published_date": "2026-05-11",
    },
    {
        "id": "arxiv:2605.19771",
        "source": "arxiv",
        "title": "Beyond Imitation: Learning Safe End-to-End Autonomous Driving from Hard Negatives",
        "abstract": "BeyondDrive framework learns safe end-to-end autonomous driving from hard negative trajectories. Imitation learning objective mismatch trajectories safety-critical failure modes. Flow matching generator safety-critical trajectories near expert demonstrations diversity-aware sampling. Repulsive Distance Loss attracts predictions toward safe examples. E2E autonomous driving self-driving vehicle safety-critical trajectory planning. Autonomous vehicle end-to-end driving safety evaluation.",
        "authors": ["Junli Wang", "Zhihua Hua", "Xueyi Liu", "Zebin Xing", "Long Chen", "Qichao Zhang"],
        "url": "https://arxiv.org/abs/2605.19771",
        "published_date": "2026-05-19",
    },
    {
        "id": "arxiv:2605.29138",
        "source": "arxiv",
        "title": "Multi-Resolution End-to-End Deep Neural Network for Optimizing Latency-Accuracy Tradeoff in Autonomous Driving",
        "abstract": "Multi-resolution end-to-end deep neural network for autonomous driving optimizing latency-accuracy tradeoff. CNN-based perception planning for self-driving vehicle real-time safety-critical requirements. CARLA simulation lane invasions red-light infractions collisions safety evaluation. End-to-end autonomous driving multi-camera perception trajectory planning. Autonomous vehicle E2E driving sensor fusion safety.",
        "authors": ["Qitao Weng", "Heechul Yun"],
        "url": "https://arxiv.org/abs/2605.29138",
        "published_date": "2026-05-27",
    },
]

RELEVANCE_THRESHOLD = 0.7
REPO_ROOT = Path(__file__).parent


def load_existing_to_db(conn) -> int:
    """기존 수집된 논문을 DB에 로드하여 중복 방지."""
    loaded = 0
    db_json = REPO_ROOT / "research_db.json"
    if db_json.exists():
        data = json.loads(db_json.read_text(encoding="utf-8"))
        for p in data.get("papers", []):
            if not is_duplicate(conn, p["id"]):
                save_paper(conn, {
                    "id": p["id"], "source": "arxiv", "title": p["title"],
                    "abstract": "", "authors": [], "url": p.get("url", ""),
                    "published_date": p.get("collected_at", ""),
                    "relevance_score": p.get("relevance_score", 0.0),
                })
                loaded += 1
    # 전날 handoff 논문도 중복 처리
    handoff = REPO_ROOT / "agent1" / "agent2_handoff.json"
    if handoff.exists():
        for p in json.loads(handoff.read_text(encoding="utf-8")):
            if not is_duplicate(conn, p["id"]):
                save_paper(conn, p)
                loaded += 1
    return loaded


conn = init_db()
existing = load_existing_to_db(conn)
print(f"[DB] 기존 자료 {existing}건 로드 완료")

high_relevance = []
results = []

for p in papers:
    if is_duplicate(conn, p["id"]):
        print(f"[DUP] {p['id']}: {p['title'][:60]}")
        continue
    score = calculate_relevance(p["title"], p["abstract"])
    p["relevance_score"] = score
    save_paper(conn, p)
    results.append((score, p))
    marker = "★" if score >= RELEVANCE_THRESHOLD else " "
    print(f"[{marker}{score:.2f}] {p['published_date']} | {p['title'][:75]}")
    if score >= RELEVANCE_THRESHOLD:
        high_relevance.append(p)

print(f"\n총 {len(papers)}건 평가, 관련성 0.7 이상: {len(high_relevance)}건")

# Agent#2 전달 파일 업데이트
if high_relevance:
    handoff_path = REPO_ROOT / "agent1" / "agent2_handoff.json"
    handoff_path.write_text(
        json.dumps(high_relevance, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    mark_passed_to_agent2(conn, [p["id"] for p in high_relevance])

conn.close()

print("\n=== 선별 목록 (관련성 ≥ 0.7) ===")
for p in sorted(high_relevance, key=lambda x: x["relevance_score"], reverse=True):
    authors_str = ", ".join(p.get("authors", [])[:2])
    if len(p.get("authors", [])) > 2:
        authors_str += " 외"
    print(f"  {p['relevance_score']:.2f} | {p['published_date']} | {authors_str}")
    print(f"    {p['title'][:80]}")
    print(f"    {p['url']}")
