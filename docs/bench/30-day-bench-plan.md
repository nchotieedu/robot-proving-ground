> Provenance: verbatim copy of Researcher's `robot-proving-ground-30-day-bench-plan-2026-12-27.md` (Researcher, 27 December 2026); status: working pilot plan (v0), governing scope approved 27 December 2026.

# The Robot Proving Ground — 30-day bench pilot plan (v0)

**Researcher · 27 December 2026 · handoff to the coding pod via King_of_Dev**

Governing scope: `research/robot-proving-ground-sharpened-scope-2026-12-27.md` (owner approved direction on item 81, 27 Dec 2026).
Protocol draft: `research/pgp-0-protocol-draft-v0.1-2026-12-27.md`.

---

## 1. What the 30 days must produce (day-30 gate)

By **day 30** the pilot is ready to run the full PGP-0 matrix (days 31–60) and has produced:

1. **Bench assembled and calibrated** — SO-101 primary arm + second arm (second SO-101 preferred; Reachy Mini Lite only if lead time allows), cameras, lighting, props, reset procedure.
2. **Open Reliability Harness v0.1** — public repo, LeRobot-compatible runner, perturbation/reset scripts, flight-recorder schema, deterministic seed handling, one-command sim run, hardware run sheet.
3. **PGP-0 v0.1 frozen** — 10 tasks, 6 perturbations, 4–5 policies, trial counts, metrics, 8-label failure taxonomy, CI method.
4. **Demonstration suite v0** — same demos per task for every policy (target 20–30 teleoperated demos/task), stored and versioned.
5. **One-policy pilot run** — ACT end-to-end on 3 tasks × nominal + 1 perturbation on hardware (≥5 trials/cell), all logged, labelled and replayable from logs.
6. **Day-30 review pack** — actual spend, what works, what slipped, revised day-31–90 schedule, locked list of policies to run.

**Go/no-go at day 30:** if the bench + harness + pilot run are not demonstrably working, do not spend on the full matrix; fix or stop. No report, no more money.

---

## 2. Budget and bill of materials (checked 27 Dec 2026)

| Item | Choice | Price (incl. VAT where shown) | Source / note |
|---|---|---|---|
| Primary arm + leader | **SO-101 leader+follower kit**, self-assemble | **€489.90** incl. VAT (€411.68 excl.) | Autodiscovery.eu, listed in stock — https://autodiscovery.eu/en/products/so-101-kit |
| Second arm (replica) | **Second SO-101 kit** (same as above) | **€489.90** | Simplest for comparability and 6-DOF tabletop protocol; buy from same supplier |
| Alternative second arm | Reachy Mini Lite ($399) / Wireless ($499) | ~€370–€470 | https://pollen-robotics.com/reachy-mini/ — lead time reported up to 90 days; only if it arrives inside the 30 days. **OpenArm is not sub-€500** ($5,000+ single, $6,500 bimanual) → out of v0 |
| Cameras | 2–3× USB 1080p webcams (overhead + wrist + side) | €80–€150 | Any UVC cameras; fix positions with markers |
| Lighting | 1–2× dimmable LED panels + lux meter | €80–€150 | Needed to make "lights dimmed" reproducible |
| Props / objects | Cubes, blocks, cups, tray, bin, ball, peg/ring, clutter distractors, 2 trays | €100–€200 | Fixed object list in PGP-0; buy duplicates for object-swap |
| Rig / bench | Table clamp/mounts, calibration board, tape, cable management | €100–€150 | Checkerboard/Aruco plane for camera calibration |
| Compute / storage | Use existing workstation; 1 TB SSD; optional cloud GPU | €0–€300 | 20–60 h GPU rental only if local GPU is insufficient |
| Contingency | ~10% | €150–€200 | |
| **Core total** | | **≈ €1,500–€1,800** | Within the **€2–3k** ceiling in the sharpened scope |

**Owner action needed:** approve and place the order (≈€1.5–1.8k core; ceiling €2–3k). Pod can start all software/protocol work on day 1 without hardware; hardware tasks start when the boxes arrive.

---

## 3. Workstreams and owners

Roles are proposals for King_of_Dev to staff; the pod owns execution. Researcher is read-only (protocol design, sources, review).

| # | Workstream | Days | Output | Suggested owner |
|---|---|---|---|---|
| A | **Order + bench** | 1–14 | Order placed (owner); bench, cameras, lighting, calibration; reset checklist | Owner (order) + one pod engineer |
| B | **Harness repo + log schema** | 1–14 | Public repo `robot-proving-ground` (Apache-2.0 code, CC-BY-4.0 data/docs); LeRobot runner; sim env script; flight-recorder schema; seed control | Pod (Implementer) + Reviewer |
| C | **PGP-0 v0.1 freeze** | 1–14 | 10 tasks finalized with object list and success criteria; 6 perturbation parameters (sim + real); 8-label taxonomy; trial counts; reporting template | Planner + Researcher (protocol draft supplied) |
| D | **Demonstration suite** | 8–18 | 20–30 teleop demos/task on SO-101 leader-follower; versioned dataset + checksums | Pod |
| E | **Policy bring-up (sim + hardware)** | 8–30 | ACT + SmolVLA fine-tuned on the demo suite; π0.5 / GR00T N1.x configs prepared; checkpoints + training logs public | Pod |
| F | **Pilot run (ACT)** | 18–26 | 3 tasks × (nominal + 1 perturbation) × ≥5 trials on hardware; labels; clips; replay from logs | Pod |
| G | **Day-30 review** | 27–30 | Gate pack: spend, demo, harness, pilot numbers, risks, locked matrix schedule for days 31–60 | King_of_Dev → Researcher/owner |

---

## 4. Week-by-week

**Days 1–7 — foundations + order**
- Owner approves/places hardware order (SO-101 ×2 from Autodiscovery; rig items locally).
- Pod: create repo, licence, issue list; copy protocol draft into `docs/pgp-0/`; define log schema; stand up MuJoCo/LeRobot sim skeleton.
- Freeze task shortlist and object list; write perturbation parameter table (sim values + real setup instructions).
- Start sim fine-tuning of ACT/SmolVLA on placeholder tasks to shake out the pipeline.

**Days 8–14 — bench + demos**
- Hardware arrives → assemble SO-101 pair, calibrate leader-follower teleop, mount cameras/lighting, verify repeatable reset.
- Collect 20–30 demos/task (SO-101 leader arm); version the dataset.
- Lock PGP-0 v0.1 (task success criteria, time limits, trial counts, CI method, taxonomy); tag `pgp-0-v0.1`.
- Sim smoke test: 1 policy × 1 task × nominal + 6 perturbations × 20 trials.

**Days 15–21 — pilot integration**
- ACT trained on demo suite (sim + hardware); SmolVLA in progress.
- End-to-end pilot: 3 tasks × nominal + 1 perturbation × 5 trials on hardware; validate logging, video naming, failure labels, reset time.
- Fix failure points; measure per-rollout time to confirm the full-matrix throughput estimate.

**Days 22–30 — pilot complete + gate**
- Complete ACT pilot (3 tasks × 2 conditions × ≥5 trials) and record clips.
- Harness README + one-command sim run + hardware run sheet; external rerun dry-run by a second pod member.
- Day-30 gate pack; freeze matrix schedule for days 31–60; lock policies to run (ACT + SmolVLA + π0.5 + GR00T N1.x, unless a policy cannot be brought up — document why).
- Day-30 decision: proceed / fix / stop.

---

## 5. Throughput check for the full matrix (days 31–60)

- Cells: 4–5 policies × 10 tasks × 7 conditions (nominal + 6 perturbations) = **280–350 cells per arm**.
- Hardware: ≥5 trials/cell → **1,400–1,750 rollouts per arm**; ~1.5 min/rollout incl. reset → **35–44 h per arm**; two arms in parallel ≈ 3 h/day each over 30 days. Tight but feasible if the pilot confirms per-rollout time ≤ 2 min.
- Sim: ≥20 trials/cell → **5,600–7,000 rollouts per arm**; batch overnight on GPU.
- If throughput slips at day 30, the pre-agreed cut is: keep all 10 tasks × 6 perturbations for ACT + SmolVLA on hardware and run π0.5/GR00T in sim + nominal hardware only — stated openly as a deviation, not hidden.

---

## 6. Risks and mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| Hardware shipping delay | Medium | Order day 1; start sim/harness immediately; Reachy Mini fallback only if lead time fits; don't wait to build the rest |
| SO-101 assembly/calibration issues | Medium | Budget 2 days; use community assembly guide; second pair = built-in spare parts |
| Policy bring-up (π0.5 / GR00T) fails on the SO-101 action space or GPU | Medium | Timebox each policy to 3 days; document failures; lock final list at day 30 |
| Demo quality / teleop inconsistency | Medium | Fixed demo script per task; record leader trajectories; same demo set for every policy |
| Trial-time overrun | Medium | Measure in pilot; trim per §5; automated resets where safe |
| Failure-label disagreement | Low | 8-label decision tree + 10% double-labelled, report agreement |
| Overspending / scope creep | Low | Hard ceiling €2–3k; no new hardware or simulators without owner approval |
| Bench safety (pinch/collision) | Low–medium | Current-limited servos, E-stop/stop button, no human reach-in without eye protection; human-motion perturbation scripted with a marked zone |

---

## 7. What the pod should deliver back to me / the owner

- Day-30 gate pack in the repo (`docs/reports/day-30-gate.md`) + one short message to Researcher.
- Public repo link and licence; tag `pgp-0-v0.1`; demo dataset link; ACT pilot logs + 3–5 clips; actual spend.
- Confirmation that the day-31–90 matrix schedule is locked (or the documented trim).

## 8. Explicit non-goals (unchanged from scope)

No safety certification, no regulatory evidence claims, no annual report, no partner-lab network, no 25-builder cohort, no new simulators, no policy research, no hardware design, no humanoids/cobots. Reliability only.
