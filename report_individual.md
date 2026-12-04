# Report C-M1 — NguyenNamKhanh-2A202603398

Frozen at `2026-12-04T12:46:42+07:00` · benchmark `tau2-bench-retail` @ `7c1e4b9a2f05` · harness `36ebf02e1029` (git, dirty=False)

## 0. Pre-flight
- Benchmark pin verified: **True** (tree `f41886b8be0205b2…`)
- Harness matches instructor release `3f9d2c61b8a0`: **True**
- Dependencies match requirements.lock: **True** (Python 3.15.2)
- Slice checksums: retail_dev_task_ids.json=True, bfcl_fallback_task_ids.json=True, reference_score.json=True
- Pilot (3 tasks, n=1, cap $2): problems = none
- Fallback to BFCL multi-turn: **False** — Stay on tau2-bench-retail: longest failure streak 12.0 min <= 15.0 min and spend $0.00 <= $15.00.

## 1. Audit of the 60-trajectory calibration slice (Gate 1)
| audit_label | count | share |
|---|---|---|
| Valid | 38 | 0.6333 |
| Ambiguous-Instruction | 6 | 0.1 |
| Checker-Bug | 7 | 0.1167 |
| Simulator-Drift | 5 | 0.0833 |
| Env-Flake | 4 | 0.0667 |

Double audit (6 trajectories = 10 %): Cohen's κ = **0.3571**

| trajectory_id | primary_label | peer_label | final_label | rule |
|---|---|---|---|---|
| traj_010 | Valid | Ambiguous-Instruction | Ambiguous-Instruction | ambiguity-wins |
| traj_024 | Simulator-Drift | Simulator-Drift | Simulator-Drift | agree |
| traj_029 | Env-Flake | Simulator-Drift | Env-Flake | evidence-wins |
| traj_035 | Valid | Valid | Valid | agree |
| traj_040 | Ambiguous-Instruction | Ambiguous-Instruction | Ambiguous-Instruction | agree |
| traj_058 | Checker-Bug | Valid | Checker-Bug | evidence-wins |

Exclusion log (task level):

| id | reason | trajectories |
|---|---|---|
| retail_000 | Ambiguous-Instruction | traj_008 traj_040 traj_049 |
| retail_006 | Checker-Bug | traj_027 traj_032 |
| retail_007 | Ambiguous-Instruction | traj_010 |
| retail_011 | Ambiguous-Instruction | traj_033 traj_048 |
| retail_031 | Checker-Bug | traj_038 traj_046 traj_056 |

> TEAM NOTE: explain one Checker-Bug and one Simulator-Drift case in your own words (quote the trajectory).

- **Checker-Bug (`traj_038`, `retail_031`, action: `Exclude`)**: The legacy checker scored this trajectory as `pass` (`reward=1`), whereas strict replay scored it `fail`. More importantly, the task's golden answer itself violates policy rule **R3** (`golden return_delivered_order_items violates R3`): it attempts to refund a delivered order to a payment method that is neither the order's original payment method (`payment_history[0]`) nor a gift card belonging to the user. Because the ground truth is invalid, `retail_031` is excluded from the clean dev slice.
- **Simulator-Drift (`traj_005`, `retail_016`, action: `Flag`)**: The user simulator hallucinated an order ID that does not belong to Mei Chen (`"orders": ["#W6413900", "#W4296482"]`), stating `"The order number is #W2144641."` After `get_order_details` returned `"Error: order #W2144641 not found"` and the agent asked to double-check, the simulator insisted `"I'm sure it's #W2144641."`, forcing an unrecoverable `transfer_to_human_agents` (`termination_reason=agent_transfer`).

## 2. OFAT gap attribution (Gate 2)
| run | harness | simulator | model | trials | passes | pass_1 | delta_passes | delta_pass_1 | attribution |
|---|---|---|---|---|---|---|---|---|---|
| Run 0 (Local) | team | local | team | 100 | 43 | 0.43 |  |  |  |
| Run 1 | ref | local | team | 100 | 67 | 0.67 | 24 | 0.24 | Δ_Harness |
| Run 2 | ref | ref | team | 100 | 74 | 0.74 | 7 | 0.07 | Δ_Simulator |
| Run 3 (Ref) | ref | ref | ref | 100 | 90 | 0.9 | 16 | 0.16 | Δ_Model |
| Gap (Run 3 - Run 0) |  |  |  |  |  |  | 47 | 0.47 |  |
| Reference (GV) |  |  |  | 100 | 90 | 0.9 |  |  |  |
| Replication residual (Ref - Run 3) |  |  |  |  |  |  | 0 | 0.0 |  |

![waterfall](reports/waterfall_gap.png)

On the same 100-trial slice, Run 0 (Local) achieves pass^1 = 43.0% and Run 3 (Ref) achieves 90.0%, yielding a total gap of +47.0 percentage points (+47 passes). One-factor-at-a-time attribution decomposes this gap into Δ_Harness = +24.0 pp (+24 passes, 51.1% of gap), Δ_Simulator = +7.0 pp (+7 passes, 14.9% of gap), Δ_Model = +16.0 pp (+16 passes, 34.0% of gap). The largest contributor is Harness (+24.0 pp), so fixing Harness is priority #1. Against the GV reference (90.0%), the replication residual is +0.0 pp (+0 passes).

## 3. Dev baseline (Gate 3)
Metadata: domain/SHA = `tau2-bench-retail`/`7c1e4b9a2f05`, N = 45, k = 4, n = 4, simulator = `usersim-ref-2026-08-20`, config = {'harness': 'team', 'simulator': 'ref', 'model': 'team'}

| metric | value | 95% CI |
|---|---|---|
| pass^1 | 0.4722 | Wilson [0.4006, 0.545] |
| pass^4 | 0.3333 | bootstrap [0.2, 0.4667] |

pass^j curve: j=1: 0.472, j=2: 0.415, j=3: 0.372, j=4: 0.333

| unit economics | value |
|---|---|
| attempts (incl. retries) / trials / solved | 190 / 180 / 85 |
| target-agent cost, all attempts (USD) | 1.3636 |
| **cost per solved task (USD)** | 0.0160 |
| **latency per solved task (s)** | 25.89 |
| P50 / P95 latency of solved trials (s) | 12.62 / 19.39 |
| eval overhead — user simulator (USD) | 1.0714 |

### 5-bucket failure breakdown
| rank | bucket | count | share | leverage | priority_score |
|---|---|---|---|---|---|
| 1 | Harness / Infra Error | 70 | 0.7368 | 0.9 | 0.6631 |
| 2 | Tool Schema / Arg Error | 9 | 0.0947 | 0.7 | 0.0663 |
| 3 | Policy / Reasoning Violation | 7 | 0.0737 | 0.6 | 0.0442 |
| 4 | Context / State Tracking Loss | 8 | 0.0842 | 0.4 | 0.0337 |
| 5 | Simulator / Ambiguity Breakdown | 1 | 0.0105 | 0.2 | 0.0021 |
| 6 | Other | 0 | 0.0 | 0.0 | 0.0 |

'Other' share = 0.0% (gate: ≤ 15 %). Top-2 for sprint N21: **Harness / Infra Error**, **Tool Schema / Arg Error**.

> TEAM NOTE: for each of the top-2 buckets, describe the concrete fix you will ship in N21 and the metric you expect to move.

- **1. Harness / Infra Error (70 / 95 failures, share 73.68%, priority score 0.6631)**: All sampled failures in this bucket come from tool outputs containing `[truncated by harness]`, which strips order/item details before the agent can execute any write call (`0 successful writes`). In N21, we will increase/remove the harness tool-output truncation limit (or summarize/preserve structured JSON fields like `order_id`, `status`, `items`, `payment_history` instead of blind character truncation) and align with `system_prompt_ref` / `harness=ref`. Expected impact: directly recovers the +24.0 pp `Δ_Harness` gap observed in OFAT, lifting `pass^1` from `0.4722` toward `~0.67+` and `pass^4` accordingly, while reducing wasted turns/cost per solved task.
- **2. Tool Schema / Arg Error (9 / 95 failures, share 9.47%, priority score 0.0663)**: Failures such as `retail_004` stem from unrecovered `Error: invalid arguments for modify_pending_order_address` (missing/malformed nested `address` fields). In N21, we will add strict JSON-schema parameter descriptions/examples to the tool definitions and add a pre-call argument validator / self-correction prompt hint on `Error: invalid arguments` so the agent retries with the exact required keys (`address1`, `city`, `state`, `zip`, `country`). Expected impact: eliminates unrecovered write-tool schema errors, improving `pass^1` by ~4–5 pp and reducing `Context / State Tracking Loss` retries.

## 4. Frozen manifest (Gate 4)
- target model `acme-agent-8b-2026-10-01`, simulator `usersim-ref-2026-08-20`
- system prompt sha256 `d86a2784c728a8b6…`
- protocol k=4, n=4, hard budget cap N21–N23 = **$27.40**
