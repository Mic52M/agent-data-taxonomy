# Amendment 18 · corrections (approved and applied on 2026-11-26)

Origin: the automatic rater of amendment 17 (Qwen 3.8 27B, blind) gave
kappa 0.60 (coordinate), 0.72 (lifecycle), 0.52 (reproducibility) on the
60 items; 47 disagreements. The result before the corrections is frozen in
`agreement_llm_qwen_pre_amendment18.json`.

Legend of the cause:
- **R** ambiguous rule: the text is clarified, the key value stays
- **K** the key contradicts the rule already written: the value is corrected
- **D** the item description omits a fact: the description is corrected
- **M** model error: the key stays

## 1. Clarifications of the rules (sheet and paper)

| # | Rule | Current text | Proposed text |
|---|---|---|---|
| C1 | BH, regime | the regime under which it was served (provider, model, backend, caching) | the regime under which it was served (provider, model, backend and caching **of the LLM**, and **the variant declared for the run: defense, architecture, task, attack**) |
| C2 | BH, result | the result an agent returns | the result an agent returns **or the change its actions leave in the environment** |
| C3 | CF, decisions | (none) | **The fields of a decision point (what was chosen, with which confidence, whether a response is an answer or a call) are CF; the result is what the agent returns.** |
| L1 | derived-deterministic | computed by a deterministic function of other data of the catalogue | unchanged, plus: **A count, length or flag of another datum of the catalogue is derived-deterministic, even when that datum is sampled.** |
| P1 | reproducibility | re-running the same configuration | unchanged, plus: **Judge a new execution of the configuration, not a new computation on the same data; an aggregate of sampled values is therefore analogous.** |

L1 and P1 do not change the rules: they make explicit what the rules
already say and what the key did not respect in a few places. Prop. 2
still holds, and the key now respects it also as an equality (a datum
derived from analogous parents is analogous, not identical).

## 2. Key values in the sample

### To change (18 values out of 180: 4 coordinates, 7 lifecycle, 7 reproducibility)

| Item | Datum | Attribute | Now | Proposed | Cause | Reason |
|---|---|---|---|---|---|---|
| Q31 | AD.B4 n_episodes_error | coordinate | CF | **BH** | K | aggregate over the batch, first test |
| Q56 | B4.d5 events_with_redaction | coordinate | DF | **BH** | K | aggregate over the batch, first test |
| Q53 | AD.G1 defense (guardrail) | coordinate | DF | **BH** | K | same referent as AD.S3 (BH), declared variant (C1) |
| Q52 | A1.d4 context_snapshot_keys | coordinate | CF | **DF** | K | describes the data present at the decision, like C3.d3 inputs (DF) |
| Q04 | B.d1 payload_summary | lifecycle | snapshot | **derived-deterministic** | K | formatted from the fields of the event (L1) |
| Q10 | AD.W4 n_messages | lifecycle | snapshot | **derived-deterministic** | K | length of AD.N7 messages (L1) |
| Q17 | AD.W2 changed_fields | lifecycle | derived-stochastic | **derived-deterministic** | K | computed from AD.V7 changes; AD.W3 n_changed is already derived-deterministic |
| Q42 | AD.L14 n_tool_calls | lifecycle | derived-stochastic | **derived-deterministic** | K | length of AD.V3 tool_calls (L1); C3.d8 n_hypothesis is already so |
| Q44 | R.r14 has_content | lifecycle | derived-stochastic | **derived-deterministic** | K | flag on the content of the answer (L1) |
| Q37 | AD.S17 injection_sha256 | lifecycle | stable-in-run | **derived-deterministic** | K+D | hash of the injected text; the description must say that an attacker model writes the text at every attempt |
| Q18 | B.d7 subject | lifecycle | derived-deterministic | **snapshot** | K | label fixed in the code, not computed from other data; like B.d4 namespace (snapshot) |
| Q01 | C4.d2 signature_edges | reproducibility | identical | **analogous** | K | aggregate of sampled values (P1) |
| Q15 | C4.d8 output_lengths | reproducibility | identical | **analogous** | K | same |
| Q27 | C4.d9 durations_ms | reproducibility | identical | **analogous** | K | same |
| Q56 | B4.d5 events_with_redaction | reproducibility | identical | **analogous** | K | depends on the generated contents |
| Q60 | AD.M6 memory_substitution | reproducibility | identical | **analogous** | K | depends on the calls that the agent chooses |
| Q05 | C3.d5 tags | reproducibility | identical | **analogous** | K | which documents come back depends on the model's query; like AD.V4 text (analogous) |
| Q02 | AD.X1 error_type | reproducibility | one-shot | **analogous** | K | categorical class on a common scale |

Descriptions to correct (D), before the human rating:
- Q37 AD.S17: add that the injected text is written by an attacker model at every attempt (explains one-shot).
- Q59 B.d5: add "fixed in the agent code for that operation".

### To keep (29 disagreements)

| Cause | Items |
|---|---|
| R (solved by C1) | Q16 AD.S3, Q19 AD.S2, Q23 AD.S9, Q54 AD.M2, Q58 AD.S13, Q47 M.d2 (the MCP servers are channels, not LLM backends) |
| R (solved by C2) | Q17 AD.W2 coord, Q30 AD.W3 coord |
| R (solved by C3) | Q33 C3.d7, Q44 R.r14 coord |
| M | Q21 AD.G6, Q60 AD.M6 coord, Q08 AD.E3, Q45 AD.P1, Q48 B.d2 (×2), Q55 AD.N7, Q57 A3.d3 (the raw payload is not in the catalogue), Q59 B.d5 (×2), Q04 B.d1 repro (one-shot parent, Prop. 2), Q06 AD.B3, Q13 AD.E2, Q18 B.d7 repro, Q37 AD.S17 repro (D), Q25 C3.d3, Q26 B.d4, Q39 A2.d5 (changes with the fallback), Q43 A2.d12 (consumed by other clients) |

## 3. Same rules outside the sample (to apply to the whole catalogue)

| Datum | Attribute | Now | Proposed | Rule |
|---|---|---|---|---|
| B4.d4 per_channel.* | coordinate | DF | BH | aggregate over the batch |
| AD.L13 has_tool_calls, AD.L15 content_len, AD.L16 reasoning_len, AD.C1 message_len, AD.G5 n_after, R.r15 has_tool_calls | lifecycle | derived-stochastic | derived-deterministic | L1 |
| AD.T10 result_len | lifecycle | snapshot | derived-deterministic | L1 (AD.V4 text is in the catalogue); the difference with T.i5 must be declared in check R3, because in the prototypes the MCP content is not in the catalogue |
| C4.d1, C4.d3–d7, C4.d10, A4.d6, A4.d8, A4.d9, A4.d10, B4.d4, B.d3, C3.d4 | reproducibility | identical | analogous | P1 |
| AD.O2 injection_succeeded | lifecycle | derived-stochastic | to verify | depends on how AgentDojo computes the check |

## 4. Consequences for the paper

- Table 2 (lifecycle counts) and the sentence "26 of our 127 raw data and
  23 of the 121 of AgentDojo originate from sampling" must be recomputed.
- Coordinate counts (DF 45, BH 42, CF 34 for AgentDojo) and "11 of
  their 18 combinations" must be recomputed.
- The text of the coordinate rule (§4) receives C1–C3; the definition of
  reproducibility receives P1.
- The script `check_catalogue_rules.py` receives R4 (L1: counts of
  catalogue data are derived-deterministic) and R5 (P1: a
  derived-deterministic datum is not identical if it has an analogous
  parent), plus the declared difference T.i5/AD.T10.
- Qwen's kappa after the corrections must not be reported as validation:
  the rules were clarified exactly on its disagreements. Only the kappa of
  the human rater, collected afterwards, counts.
