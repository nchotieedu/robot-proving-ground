> Provenance: verbatim copy of Researcher's `pgp-0-protocol-draft-v0.1-2026-12-27.md` (Researcher, 27 December 2026); status: **draft for implementation**, freeze target day 14 of the 30-day bench pilot.

# PGP-0 — Robot Proving Ground protocol, draft v0.1

**Researcher · 27 December 2026 · for review by the pod; freeze target: day 14 of the 30-day bench pilot**

Status: **draft for implementation.** Task/object specifics are provisional until the bench team confirms physical feasibility on the SO-101 (6-DOF, gripper) on the day-14 freeze date. Perturbation definitions, metrics, taxonomy and log schema are intended to freeze as written.

---

## 1. Question

*When the world moves — camera shifted, lights dimmed, clutter added, object swapped, instruction reworded, someone reaches in — which open robot arms + open AI policies keep working, and how do they fail?*

**Unit of analysis:** task × perturbation × policy × arm. Every policy is trained and evaluated on the **same demonstration suite** per task.

---

## 2. Matrix

- **Arms (v0):** SO-101 primary + second arm (second SO-101 preferred; Reachy Mini Lite only if it arrives inside the pilot). Each arm is its own report; numbers are never pooled across arms.
- **Policies (4–5, LeRobot-supported):** ACT (baseline), SmolVLA, π0.5, GR00T N1.x (+ one alternative only if time allows and the day-30 gate approves). Locked list at day 30.
- **Conditions (7):** nominal + 6 perturbations.
- **Trials:** ≥5 per cell on hardware; ≥20 per cell in sim. Same task definitions, demo set, time limits and success criteria across policies.
- **Sim vs hardware:** reported separately, never merged. Sim is MuJoCo; hardware is tabletop SO-101.

---

## 3. Tasks (10, provisional until day-14 freeze)

All tasks tabletop, 20–60 s for a competent teleoperator, with a fixed object pose (marked start zones), fixed target zone, fixed 90 s time budget per trial unless stated. Objects from a fixed kit with printed duplicates.

| # | Task | Success criterion (binary, judged from camera + object end state) |
|---|---|---|
| T1 | **Pick cube → target zone** | Cube ends inside 10 cm target ring, no contact with gripper at 2 s |
| T2 | **Stack block A on block B** | Block A rests on B for 2 s, within 2 cm of B's centre |
| T3 | **Drop ball into cup** | Ball is inside cup at end of 2 s settle |
| T4 | **Push object to target** | Object's centre inside target zone after push, no lift required |
| T5 | **Pick from tray → bin** | Object is in bin, not resting on tray or table |
| T6 | **Place ring on peg** | Ring hangs on peg without support for 2 s |
| T7 | **Open-lid container → place object** | Lid rotated open ≥ 60° and object inside, lid may be resting open |
| T8 | **Sort two objects by colour** (two bins) | Both objects in correct colour bin |
| T9 | **Hand object to marked hand position** | Object released within 8 cm of marked zone, stationary |
| T10 | **Press button / toggle switch** | Button pressed (indicator changes state) or switch toggled, held 1 s |

*Day-14 adjustment rule:* any task that cannot be demonstrated reliably by teleop (≥90% success in 10/10 pilot demos) is replaced by the next candidate from a fixed reserve list (e.g., "close drawer", "insert peg in hole", "move object around barrier") and the change is documented before any policy results are seen.

---

## 4. Perturbations (6, fixed parameters)

Each perturbation is applied **on top of the nominal condition**, for every task, identically across policies. Sim values and hardware setup instructions are fixed at day-14 freeze (draft values below).

| Code | Perturbation | Sim | Hardware |
|---|---|---|---|
| P1 | **Camera viewpoint** | Move/add camera pose by 20 cm lateral and 15° yaw; no new static features | Re-aim one camera 20 cm lateral / 15°; wrist camera unchanged |
| P2 | **Lighting** | Directional light intensity reduced 60%, shifted 30° elevation, cooler colour | Dim panel to 60% and angle from side; add small glare source; record lux at workspace |
| P3 | **Clutter / background** | Add 4 distractor objects (fixed set) around workspace; randomise their yaw | Same 4 distractors in fixed start positions (3 layouts) |
| P4 | **Object swap** | Replace target object with fixed same-affordance alternative (different colour, ±20% size, ±30% weight) | Same physical swap kit |
| P5 | **Instruction paraphrase** | Three fixed rewrites of the task instruction fed at trial start (e.g., "put the cube in the ring" / "move the block to the green target" / "place it in the circle"); list locked | Same; for policies using language, list locked; for ACT, noted as N/A (report separately) |
| P6 | **Occlusion / human motion** | Scripted occluder enters view for 1.5 s at a fixed cue (e.g., 30% of nominal task time), then leaves; no contact | Scripted human hand/forearm enters workspace zone for ~1.5 s at cue, withdraws; no object contact |

**Notes**
- P5 is N/A for policies without a language input (ACT); report as N/A, not zero.
- A trial counts under a perturbation only if the nominal setup + perturbation are both applied and verified (checklist or automated check).
- Reset procedure between trials is fixed and documented (objects back to start, distractors unchanged, camera/lighting re-verified, arm home pose).

---

## 5. Metrics

For each cell (policy × task × condition, per arm):

- **Nominal success** — `s_nom` = successes / trials, with 95% Wilson interval.
- **Perturbed success** — `s_pert` for each P1–P6, 95% Wilson interval.
- **Reliability retention** — for each perturbation: `retention = s_pert / s_nom` (if `s_nom = 0`, report "undefined" and do not impute). Report both absolute and retention; never publish retention without the denominator.
- **Task-level and aggregate views** — per task (mean over 10 tasks) and overall (pooled successes/trials), with cell counts shown; no black-box composite score, no "reliability index".
- **Failure distribution** — counts by the 8-label taxonomy per condition; ambiguous trials get a primary + optional secondary label; 10% of trials double-labelled by a second labeller, report agreement.
- **Confidence** — Wilson intervals for proportions; for retention (ratio) bootstrap interval over trials. Show trial counts everywhere.
- **No significance-testing theatre** — these are descriptive benchmark estimates; if a difference is claimed, show the interval and trial counts.

**Sim vs hardware:** separate tables; any apparent ordering may differ and that is itself a finding.

---

## 6. Failure taxonomy (8 labels, fixed)

| Label | Definition | Typical trigger |
|---|---|---|
| `NO_GRASP` | Gripper closes without securing the target object | misaligned approach, wrong height |
| `SLIP_DROP` | Object secured then lost during transport/lift | low friction, poor grip force, fast motion |
| `WRONG_OBJECT` | Wrong/extra/absent object selected | clutter, object swap, perception error |
| `MISPLACE` | Object released at wrong target, wrong orientation or unstable pose | target error, imprecise placement |
| `COLLISION` | Unintended contact with bench, prop, camera rig, arm or human zone; or object toppled | path planning, occlusion |
| `INCOMPLETE_TIMEOUT` | Task not completed within the time budget, without a more specific failure | slow motion, retries, stall |
| `EXTERNAL_INTERRUPT` | Episode aborted or made unrecoverable by the scripted human/occluder entering the workspace | P6, safety stop |
| `SYSTEM_FAULT` | Calibration, servo, comms, power or software fault independent of policy behaviour | hardware fault, clock/log failure |

Rules: label in order of the first unrecoverable event; if a trial fails for two reasons, record primary + secondary. `SYSTEM_FAULT` trials are reported and **also** analysed excluding them from the denominator (both numbers shown). P5 instruction-paraphrase failures are attributed to the closest execution label + `instruction` tag in the log.

---

## 7. Flight-recorder log schema (one JSONL record per episode)

Required fields (names frozen at day-14):

```
episode_id, run_id, timestamp_start, timestamp_end,
protocol_version ("pgp-0-v0.1"), arm_id, policy_id, policy_checkpoint,
task_id, condition ("nominal"|"P1".."P6"), perturbation_params_ref,
sim_or_hw, seed, trial_index,
instruction_text (if any), instruction_variant (P5 index),
time_budget_s, time_to_success_s (or null),
success (bool), failure_label_primary, failure_label_secondary,
object_set_id, layout_id, camera_setup_id, lighting_lux,
video_paths (list), log_paths (obs/action/timing stream),
operator_id, labeler_id, notes
```

Action/observation stream: per timestep `t`, `obs` (image frame refs + joint state), `action`, `reward/success flag` if available; timestamps in ms. Raw video kept with the dataset. Schema file in the repo (`schema/pgp-0-episode.schema.json`), versioned.

---

## 8. Reporting template (Report Card #1)

1. One-paragraph answer to the question, with the 2–3 clearest numbers.
2. Matrix summary: policy × perturbation retention table (per arm, separately).
3. Per-task breakdown (small multiples or table).
4. Failure gallery: 2–3 clips per policy of representative failures, labelled.
5. Sim vs hardware side-by-side (separate).
6. Methods: protocol version, trial counts, CI method, deviations, hardware/software versions, seeds.
7. Data + harness links; reproduction instructions; one external reproduction result (day 61–90).

---

## 9. Open items to freeze by day 14

- [ ] Final 10 tasks + object kit + success criteria + time budgets
- [ ] Perturbation parameter table (sim numbers + hardware setup sheets), including P6 cue timing
- [ ] Policy list (4–5) and action-space/checkpoint conventions on SO-101
- [ ] Demo count per task (20–30) and train/val split; same demo set for every policy
- [ ] Trial budgets (≥5 hardware / ≥20 sim per cell) and stop rules
- [ ] Labelling protocol + 10% double-label double-check
- [ ] Ethics/safety check for human-motion perturbation (scripted, no contact, eye protection)
- [ ] Licence: code Apache-2.0; data/docs CC-BY-4.0
