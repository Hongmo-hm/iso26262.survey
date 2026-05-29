"""오늘 검색된 논문 관련성 점수 계산 및 DB 저장."""
import json, sys
sys.path.insert(0, '.')
from agent1.scorer import calculate_relevance
from agent1.db import init_db, is_duplicate, save_paper, mark_passed_to_agent2

papers = [
    {
        "id": "arxiv:2604.17391",
        "source": "arxiv",
        "title": "RISC-V Functional Safety for Autonomous Automotive Systems: An Analytical Framework and Research Roadmap for ML-Assisted Certification",
        "abstract": "RISC-V emerging platform for automotive-grade embedded computing, ISO 26262 ASIL-D certifications demonstrating readiness for safety-critical deployment in autonomous driving systems. Functional safety in automotive systems certification problem. Certification economics framework, ML-assisted certification framework, RISC-V Safety Maturity Model RSMM for evaluating platform certifiability, ASIL-D autonomous emergency braking AEB ECU case study. ISO 26262, ISO 21448 SOTIF, ISO/SAE 21434 compliance.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2604.17391",
        "published_date": "2026-04-19",
    },
    {
        "id": "arxiv:2603.03574",
        "source": "arxiv",
        "title": "Safety-Centered Scenario Generation for Autonomous Vehicles",
        "abstract": "Scenario generation framework creates diverse parametrized safety-critical driving situations to validate safety features of autonomous vehicles in simulation. Models road geometry traffic participants environmental conditions perception uncertainties. Emergency braking evasive maneuvers vulnerable road user protection. Hazard Analysis and Risk Assessment HARA, traceability to ISO 26262 functional safety requirements and performance limitations. Quantitative safety metrics time-to-collision minimum distance braking steering performance. Autonomous driving safety validation.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2603.03574",
        "published_date": "2026-03-03",
    },
    {
        "id": "arxiv:2603.16050",
        "source": "arxiv",
        "title": "The Era of End-to-End Autonomy: Transitioning from Rule-Based Driving to Large Driving Models",
        "abstract": "Transition from classical sense-perceive-plan-control architectures to large driving models LDMs capable of mapping raw sensor input directly to driving actions. Analyzes Tesla Full Self-Driving FSD V12-V14, commercial robotaxi deployments, supervised end-to-end autonomous driving. E2E autonomous driving systems Level 3 automated driving. Self-driving vehicle perception planning motion planning end-to-end.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2603.16050",
        "published_date": "2026-03-20",
    },
    {
        "id": "arxiv:2602.22801",
        "source": "arxiv",
        "title": "Unleashing the Potential of Diffusion Models for End-to-End Autonomous Driving",
        "abstract": "Hyper Diffusion Planner HDP for end-to-end autonomous driving, deployed on real-vehicle platform evaluated across 6 urban driving scenarios and 200 km real-world testing. End-to-end driving with diffusion-based trajectory planning from multi-camera sensor inputs. Self-driving vehicle system deep learning motion planning trajectory planning perception. E2E driving autonomous vehicle.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2602.22801",
        "published_date": "2026-02-25",
    },
    {
        "id": "arxiv:2605.16737",
        "source": "arxiv",
        "title": "DriveSafer: End-to-End Autonomous Driving with Safety Guidance",
        "abstract": "DriveSafer failure-centric safety enforcement framework for E2E planning reduces catastrophic failures using synergistic training and inference-time safety enforcement. End-to-end autonomous driving safety. Self-driving vehicle safety-critical system. Physics-informed safety-aware losses lightweight integrated forecasting planning components. NAVSIM benchmark evaluation. E2E driving safety guidance.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2605.16737",
        "published_date": "2026-05-16",
    },
    {
        "id": "arxiv:2605.10388",
        "source": "arxiv",
        "title": "Temporal Sampling Frequency Matters: A Capacity-Aware Study of End-to-End Driving Trajectory Prediction",
        "abstract": "Investigates how temporal sampling frequency impacts end-to-end autonomous driving E2E trajectory prediction performance. Capacity-aware study of E2E driving with multi-camera surround-view inputs. Trajectory planning for self-driving vehicles from perception inputs. Autonomous driving motion planning.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2605.10388",
        "published_date": "2026-05-14",
    },
    {
        "id": "arxiv:2505.15005",
        "source": "arxiv",
        "title": "UniSTPA: A Safety Analysis Framework for End-to-End Autonomous Driving",
        "abstract": "Unified safety analysis framework UniSTPA applied to Level 3 highway Navigate on Autopilot NOA function to identify potential hazards, design safety monitoring and response mechanisms, provide guidance for safe development of end-to-end autonomous driving systems. Extends STPA scope to entire lifecycle including information gathering data preparation closed loop training verification deployment. Uncovers multi-stage hazards including scene design defects sensor fusion biases internal model flaws. Safety monitoring safety response mechanism for autonomous vehicle. Functional safety analysis for E2E autonomous driving system. End-to-end autonomous driving Level 3.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2505.15005",
        "published_date": "2025-05-21",
    },
    {
        "id": "arxiv:2603.09737",
        "source": "arxiv",
        "title": "M2-Occ: Resilient 3D Semantic Occupancy Prediction for Autonomous Driving with Incomplete Camera Inputs",
        "abstract": "M2-Occ framework for semantic occupancy prediction enabling dense 3D geometric semantic understanding for autonomous driving. Camera-based approaches surround-view observations real-world deployment. Multi-view Masked Reconstruction MMR module leverages spatial overlap among neighboring cameras. Feature Memory Module FMM learnable memory bank class-level semantic prototypes. Multi-camera surround-view 3D occupancy prediction autonomous vehicles. BEV bird eye view camera perception.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2603.09737",
        "published_date": "2026-03-12",
    },
    {
        "id": "arxiv:2602.05573",
        "source": "arxiv",
        "title": "Visual Implicit Geometry Transformer for Autonomous Driving",
        "abstract": "Visual Implicit Geometry Transformer ViGT estimates continuous 3D occupancy fields from surround-view camera rigs for autonomous driving. Calibration-free architecture. Continuous 3D occupancy field in bird-eye-view BEV. Self-supervised training leverages synchronized image-LiDAR pairs. Trained on NuScenes Waymo NuPlan ONCE Argoverse. Multi-camera surround-view occupancy network perception autonomous vehicle. Camera-only BEV prediction.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2602.05573",
        "published_date": "2026-02-05",
    },
    {
        "id": "arxiv:2601.02215",
        "source": "arxiv",
        "title": "LLM-Empowered Functional Safety and Security by Design in Automotive Systems",
        "abstract": "LLM-empowered workflow to support Software Defined Vehicle SDV software development covering security-aware system topology design event-driven decision-making code analysis. Event chains model for systematic validation of functional safety. Advanced Driver Assistance Systems ADAS-related scenarios. ISO 26262 functional safety requirements for automotive systems. ADAS automotive safety-critical system development. Functional safety automotive ASIL.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2601.02215",
        "published_date": "2026-01-04",
    },
    {
        "id": "arxiv:2604.27807",
        "source": "arxiv",
        "title": "Autonomous Systems Dependability in the Era of AI: Design Challenges in Safety, Security, Reliability and Certification",
        "abstract": "ISO 26262 industrial safety standard for automotive applications defines functional safety levels Safety Integrity Levels SIL ASIL-A ASIL-D highest. AI-enabled autonomous driving systems safety security reliability certification. ADAS functional safety autonomous vehicle systems engineering certification frameworks. Autonomous driving ASIL automotive safety.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2604.27807",
        "published_date": "2026-04-30",
    },
    {
        "id": "arxiv:2602.05157",
        "source": "arxiv",
        "title": "The Necessity of a Holistic Safety Evaluation Framework for AI-Based Automation Features",
        "abstract": "Automotive Safety Integrity Levels ASIL key components functional safety, categorizing risks severity exposure controllability ASIL levels A lowest to D highest. Holistic safety evaluation framework for AI-based automation features autonomous driving. ISO 26262 functional safety requirements ADAS automated driving systems. Automotive safety AI.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2602.05157",
        "published_date": "2026-02-07",
    },
    {
        "id": "arxiv:2605.16892",
        "source": "arxiv",
        "title": "DriveSafe: A Framework for Risk Detection and Safety Suggestions in Driving Scenarios",
        "abstract": "DriveSafe framework for risk detection and safety suggestions in driving scenarios for autonomous driving systems. Safety-critical scenarios for self-driving vehicles. Risk detection and safety guidance for automotive AI systems. End-to-end autonomous driving safety.",
        "authors": ["Anonymous"],
        "url": "https://arxiv.org/abs/2605.16892",
        "published_date": "2026-05-22",
    },
]

conn = init_db()
high_relevance = []
results = []
for p in papers:
    score = calculate_relevance(p["title"], p["abstract"])
    p["relevance_score"] = score
    if not is_duplicate(conn, p["id"]):
        save_paper(conn, p)
    results.append((score, p))
    print(f'{score:.2f} | {p["published_date"]} | {p["title"][:80]}')
    if score >= 0.7:
        high_relevance.append(p)

print(f'\nTotal: {len(papers)}, High relevance (>=0.7): {len(high_relevance)}')

# Agent#2 전달 파일 저장
with open("agent1/agent2_handoff.json", "w", encoding="utf-8") as f:
    json.dump(high_relevance, f, ensure_ascii=False, indent=2)

mark_passed_to_agent2(conn, [p["id"] for p in high_relevance])
conn.close()

print("\nHigh relevance papers:")
for p in sorted(high_relevance, key=lambda x: x["relevance_score"], reverse=True):
    print(f'  {p["relevance_score"]:.2f} | {p["id"]} | {p["title"][:80]}')
