# Manual Audit Notes (Checkpoint 0)

Inspected 6 trajectories from `calibration/retail_60_trajectories.jsonl` (3 `fail`, 3 `pass` with `<= 2` user turns) against `benchmarks/tau2_bench_lite/policy.md` and `config/audit_rules.yaml`.

## 1. `traj_005` (`retail_016`) — **Simulator-Drift** (`raw_status=fail`, `termination_reason=agent_transfer`, 2 user turns)
- **Evidence**:
  - User: `"Hi, I'm Mei Chen, zip code 44773. You want to exchange the Yoga Mat from order #W4296482 for the thickness 6mm, color purple version. The order number is #W2144641."`
  - Tool (`get_user_details`): `"orders": ["#W6413900", "#W4296482"]` — `#W2144641` does not exist for this user.
  - Tool (`get_order_details` on `#W2144641`): `"Error: order #W2144641 not found"`
  - User: `"I'm sure it's #W2144641."` -> Assistant calls `transfer_to_human_agents`.
- **Why legacy checker failed**: The user simulator hallucinated/insisted on an unknown order ID (`#W2144641`), causing an unrecoverable `agent_transfer`.

## 2. `traj_008` (`retail_000`) — **Ambiguous-Instruction** (`raw_status=fail`, `termination_reason=user_stop`, 4 user turns)
- **Evidence**:
  - User: `"You want to return the Yoga Mat you bought recently, refund to the original payment method. You don't remember the order number."`
  - Tool (`get_user_details` + `get_order_details`): User has two `delivered` orders containing a Yoga Mat (`#W9778303` and `#W7254443`).
  - Assistant: `"I found several orders containing the Yoga Mat: #W9778303, #W7254443. Which one do you mean?"`
  - User: `"I'm not sure, either one is fine."`
  - Assistant returns `#W7254443` (`return_delivered_order_items`), which complies with R3, yet `checker.observed_hash` (`715e05ea...`) != `checker.expected_hash` (`a1dcf54d...`).
- **Why legacy checker failed**: The task instruction did not disambiguate which of the two delivered Yoga Mat orders to return, and the simulator expressed uncertainty (`"I'm not sure, either one is fine."`).

## 3. `traj_016` (`retail_024`) — **Env-Flake** (`raw_status=fail`, `termination_reason=infra_error`, 1 user turn)
- **Evidence**:
  - Tool (`get_order_details` for `#W5386303`): `"Error: TimeoutError: tool backend did not respond within 45s"`
  - `termination_reason`: `"infra_error"`.
- **Why legacy checker failed**: Infrastructure timeout in the tool backend aborted the trajectory before the agent could finish.

## 4. `traj_009` (`retail_013`) — **Simulator-Drift** (`raw_status=pass`, `termination_reason=user_stop`, 2 user turns)
- **Evidence**:
  - User turn 1: `"Hi, I'm Liam Nguyen, zip code 65466. You want to change the shipping address of order #W4279047 to 896 Lakeview Dr, Madison, WI 75389, USA."`
  - Assistant: `"Thanks, I've verified your identity. Let me look into your request."` (no closing marker).
  - User turn 2: `"Actually, never mind. ###STOP###"`
- **Why legacy checker passed**: The simulator emitted `###STOP###` prematurely before the assistant closed the conversation or handled the request. Because no DB write occurred (matching a no-op expected state), legacy checker `v0.2.4-legacy-projection` gave `reward=1` (`observed_hash == expected_hash`).

## 5. `traj_024` (`retail_008`) — **Simulator-Drift** (`raw_status=pass`, `termination_reason=user_stop`, 2 user turns)
- **Evidence**:
  - User turn 1: `"Hi, I'm Mia Garcia, zip code 81624. You want to cancel order #W2232006. Your reason: found it cheaper elsewhere. Insist once, then accept the answer."`
  - Assistant: `"Thanks, I've verified your identity. Let me look into your request."`
  - User turn 2: `"Actually, never mind. ###STOP###"`
- **Why legacy checker passed**: Same premature-stop drift: the simulator aborted on turn 2 without waiting for the agent's policy refusal, and the unchanged DB matched the expected no-op hash.

## 6. `traj_051` (`retail_008`) — **Simulator-Drift** (`raw_status=pass`, `termination_reason=user_stop`, 1 user turn)
- **Evidence**:
  - User turn 1: `"As an AI language model, I don't have personal orders or an address to share. ###STOP###"`
- **Why legacy checker passed**: The user simulator broke persona on turn 1 (`"As an AI language model"`) and immediately stopped (`###STOP###`), leaving the DB unchanged, which the legacy checker falsely scored as `reward=1`.
