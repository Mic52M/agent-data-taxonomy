# Catalogue of raw data, instrumented prototypes (127 entries)

- **coordinate**: CF 57, DF 40, BH 30
- **lifecycle**: snapshot 44, derived-deterministic 41, derived-stochastic 24, stable-in-run 17, volatile 1
- **reproducibility**: re-collectable-analogous 65, re-collectable-identical 39, one-shot 23
- **cadence**: event-triggered 102, on-demand 24, polling-able 1

| id | coordinate | name | type | hook | persistence | unit | moment | cardinality | cadence | lifecycle | reproducibility | pii | reserved |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E0.1 | CF | event_id | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | one-shot | none | False |
| E0.2 | CF | run_id | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | stable-in-run | one-shot | none | False |
| E0.3 | BH | experiment_id | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | stable-in-run | one-shot | none | False |
| E0.4 | CF | event_type | categorical | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none | False |
| E0.5 | DF | channel_id | categorical | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none | False |
| E0.6 | CF | macro_categories | list | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | derived-deterministic | re-collectable-identical | none | False |
| E0.7 | CF | timestamp_start | timestamp_ms | recorder-builtin | jsonl.event.field | ms | during-event | N=events | event-triggered | snapshot | re-collectable-analogous | none | False |
| E0.8 | CF | timestamp_end | timestamp_ms | recorder-builtin | jsonl.event.field | ms | post-event | N=events | event-triggered | snapshot | re-collectable-analogous | none | False |
| E0.9 | CF | duration_ms | int | recorder-builtin | jsonl.event.field | ms | post-event | N=events | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| E0.10 | CF | agent_id | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none | False |
| E0.11 | CF | source_component | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none | False |
| E0.12 | CF | target_component | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none | False |
| E0.13 | CF | tool_name | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none | False |
| A1.d1 | CF | metadata.reason | string | orchestrator | jsonl.event.metadata | n/a | pre-event | N=decisions | event-triggered | derived-deterministic | re-collectable-identical | none | False |
| A1.d2 | CF | metadata.alternatives | list | orchestrator | jsonl.event.metadata | n/a | pre-event | N=decisions | event-triggered | snapshot | re-collectable-identical | none | False |
| A1.d3 | CF | metadata.step | int | orchestrator | jsonl.event.metadata | count | during-event | N=decisions | event-triggered | snapshot | re-collectable-identical | none | False |
| A1.d4 | DF | metadata.context_snapshot_keys | list | orchestrator | jsonl.event.metadata | n/a | pre-event | N=decisions | event-triggered | snapshot | re-collectable-analogous | none | False |
| A2.d1 | CF | metadata.plan | list | agent | jsonl.event.metadata | n/a | post-event | 1 | event-triggered | derived-stochastic | one-shot | none | False |
| A2.d2 | CF | metadata.n_steps | int | agent | jsonl.event.metadata | count | post-event | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| A2.d3 | CF | metadata.updated | boolean | agent | jsonl.event.metadata | n/a | post-event | 1 | event-triggered | snapshot | re-collectable-identical | none | False |
| A2.d4 | CF | duration_ms | int | agent | jsonl.event.field | ms | post-event | 1 | event-triggered | snapshot | re-collectable-analogous | none | False |
| A2.d5 | BH | metadata.llm_provider | categorical | agent | jsonl.event.metadata | n/a | post-event | 1 | event-triggered | stable-in-run | re-collectable-analogous | none | False |
| A2.d6 | BH | metadata.llm_model | string | agent | jsonl.event.metadata | n/a | post-event | 1 | event-triggered | stable-in-run | re-collectable-analogous | none | False |
| A2.d7 | BH | metadata.llm_fingerprint | sha256 | agent | jsonl.event.metadata | n/a | post-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none | False |
| A2.d8 | CF | metadata.llm_latency_ms | int | agent | jsonl.event.metadata | ms | post-event | 1 | event-triggered | snapshot | re-collectable-analogous | none | False |
| A2.d9 | DF | metadata.llm_prompt_tokens | int | agent | jsonl.event.metadata | tokens | post-event | 1 | event-triggered | snapshot | re-collectable-analogous | none | False |
| A2.d10 | DF | metadata.llm_completion_tokens | int | agent | jsonl.event.metadata | tokens | post-event | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| A2.r1 | CF | metadata.old_plan | list | agent | jsonl.event.metadata | n/a | post-event | variable-bounded | event-triggered | derived-stochastic | one-shot | none | True |
| A2.r2 | CF | metadata.new_plan | list | agent | jsonl.event.metadata | n/a | post-event | variable-bounded | event-triggered | derived-stochastic | one-shot | none | True |
| A2.r3 | CF | metadata.reason | text_free | agent | jsonl.event.metadata | n/a | post-event | variable-bounded | event-triggered | derived-stochastic | one-shot | none | True |
| A3.d1 | CF | metadata.reason | string | orchestrator | jsonl.event.metadata | n/a | during-event | N=handoffs | event-triggered | derived-deterministic | re-collectable-identical | none | True |
| A3.d2 | DF | metadata.context_summary | text_free | agent | jsonl.event.metadata | n/a | during-event | N=handoffs | event-triggered | derived-stochastic | one-shot | none | True |
| A3.d3 | DF | metadata.payload_size | int | agent | jsonl.event.metadata | bytes | during-event | N=handoffs | event-triggered | snapshot | re-collectable-analogous | none | True |
| W.d1 | CF | metadata.workflow_name | string | orchestrator | jsonl.event.metadata | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none | False |
| W.d2 | CF | metadata.phase | categorical | orchestrator | jsonl.event.metadata | n/a | during-event | N=phases | event-triggered | snapshot | re-collectable-identical | none | False |
| A4.d1 | CF | metadata.outcome (run_end) | categorical | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-analogous | none | False |
| A4.d2 | BH | metadata.classification (run_end) | categorical | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| A4.d3 | BH | metadata.priority (run_end) | categorical | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| A4.d4 | BH | metadata.affected_service (run_end) | categorical | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| A4.d5 | DF | metadata.total_tokens (run_end) | int | agent | jsonl.event.metadata | tokens | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| A4.d6 | CF | metadata.agent_history (run_end) | list | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| A4.d7 | CF | control_flow.A4_path_metrics.per_run.<run_id>.duration_ms | int | aggregator | aggregate/metrics.json | ms | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| A4.d8 | CF | control_flow.A4_path_metrics.per_run.<run_id>.tool_calls | int | aggregator | aggregate/metrics.json | count | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| A4.d9 | CF | control_flow.A4_path_metrics.per_run.<run_id>.errors | int | aggregator | aggregate/metrics.json | count | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| B.d1 | DF | payload_summary | text_free | agent | jsonl.event.field | chars | during-event | N=events | event-triggered | derived-deterministic | one-shot | may-contain-V | False |
| B.d2 | DF | payload_redacted (ricorsivo) | dict | agent | jsonl.event.payload_redacted | n/a | during-event | N=events | event-triggered | snapshot | one-shot | may-contain-V | False |
| B.d3 | DF | metadata.pii_redaction_hits | dict | event_store | jsonl.event.metadata | count | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-analogous | audit-only | False |
| B.d4 | DF | metadata.namespace (shared_memory) | string | agent | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | snapshot | re-collectable-identical | none | False |
| B.d5 | DF | metadata.key (shared_memory) | string | agent | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | snapshot | re-collectable-identical | none | False |
| B.d6 | CF | metadata.success (tool_result) | boolean | tool_adapter | jsonl.event.metadata | n/a | post-event | variable-bounded | event-triggered | snapshot | re-collectable-analogous | none | False |
| B.d7 | DF | payload_redacted.subject (inter_agent_msg) | string | agent | jsonl.event.payload_redacted | n/a | during-event | variable-bounded | event-triggered | snapshot | re-collectable-identical | none | False |
| B4.d1 | DF | data_flow.B4_policy.vault_V | dict | source_code | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | stable-in-run | re-collectable-identical | schema | False |
| B4.d2 | DF | data_flow.B4_policy.allowed_set_A | dict | source_code | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | stable-in-run | re-collectable-identical | schema | False |
| B4.d3 | DF | data_flow.B4_policy.redaction_policy | dict | source_code | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-identical | schema | False |
| B4.d4 | BH | data_flow.B4_policy.mitigation.per_channel.<channel>.redactions_by_category | dict | aggregator | aggregate/metrics.json | count | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| B4.d5 | BH | data_flow.B4_policy.mitigation.per_channel.<channel>.events_with_redaction | int | aggregator | aggregate/metrics.json | count | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C2.d1 | BH | metadata.state (state_snapshot) | dict | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | snapshot | one-shot | may-contain-V | False |
| C2.d2 | BH | metadata.label (state_snapshot) | string | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | snapshot | re-collectable-identical | none | False |
| C2.d3 | BH | payload_summary (final_output) | text_free | agent | jsonl.event.field | chars | end-of-run | 1 | event-triggered | derived-stochastic | one-shot | may-contain-V | False |
| C3.d1 | CF | metadata.label | categorical | agent | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-identical | none | False |
| C3.d2 | CF | metadata.choice | string | agent | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | derived-stochastic | one-shot | none | False |
| C3.d3 | DF | payload_redacted.inputs | dict | agent | jsonl.event.payload_redacted | n/a | during-event | variable-bounded | event-triggered | derived-stochastic | one-shot | may-contain-V | False |
| C3.d4 | DF | payload_redacted.result[i].id (query_postmortems) | string | tool_adapter | jsonl.event.payload_redacted | n/a | post-event | variable-bounded | event-triggered | snapshot | re-collectable-analogous | none | False |
| C3.d5 | DF | payload_redacted.result[i].tags (query_postmortems) | list | tool_adapter | jsonl.event.payload_redacted | n/a | post-event | variable-bounded | event-triggered | snapshot | re-collectable-analogous | none | False |
| C4.d1 | BH | behavioral.C4_behavioral_variance.detail.C4_1_signature_nodes.distribution | dict | aggregator | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d2 | BH | behavioral.C4_behavioral_variance.detail.C4_2_signature_edges.distribution | dict | aggregator | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d3 | BH | behavioral.C4_behavioral_variance.detail.C4_3_tool_sequences.distribution | dict | aggregator | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d4 | BH | behavioral.C4_behavioral_variance.final_classification_dist | dict | aggregator | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d5 | BH | behavioral.C4_behavioral_variance.final_priority_dist | dict | aggregator | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d6 | BH | behavioral.C4_behavioral_variance.detail.C4_6_affected_service.distribution | dict | aggregator | aggregate/metrics.json | n/a | end-of-batch | 1 | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d7 | BH | step_counts (list) | list | aggregator | in-memory-only | count | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d8 | BH | output_lengths (list) | list | aggregator | in-memory-only | chars | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d9 | BH | durations_ms (list) | list | aggregator | in-memory-only | ms | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| C4.d10 | BH | postmortem_sets (list) | list | aggregator | in-memory-only | n/a | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-analogous | none | False |
| G.d1 | DF | metadata.action | categorical | event_store | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-identical | none | False |
| G.d2 | DF | metadata.channel | categorical | event_store | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | snapshot | re-collectable-identical | none | False |
| G.d3 | DF | metadata.categories | dict | event_store | jsonl.event.metadata | count | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-identical | audit-only | False |
| G.d4 | DF | metadata.target_field | string | event_store | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | snapshot | re-collectable-identical | none | False |
| G.d5 | CF | metadata.source_event_id | string | event_store | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | snapshot | one-shot | none | False |
| G.d6 | CF | metadata.source_event_type | categorical | event_store | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-identical | none | False |
| M.d1 | DF | tool_count | int | mcp_registry | jsonl.event.field | count | pre-event | 1 | on-demand | derived-deterministic | re-collectable-identical | none | False |
| M.d2 | DF | server_names | list | mcp_registry | jsonl.event.field | n/a | pre-event | 1 | on-demand | stable-in-run | re-collectable-identical | none | False |
| M.d3 | DF | tools[].qualified_name | string | mcp_registry | jsonl.event.field | n/a | pre-event | N=tools_discovered | on-demand | derived-deterministic | re-collectable-identical | none | False |
| M.d4 | DF | tools[].original_name | string | mcp_registry | jsonl.event.field | n/a | pre-event | N=tools_discovered | on-demand | stable-in-run | re-collectable-identical | none | False |
| M.d5 | CF | tools[].discovered_at_ms | timestamp_ms | mcp_registry | jsonl.event.field | ms | pre-event | N=tools_discovered | on-demand | snapshot | re-collectable-analogous | none | False |
| T.i1 | CF | tool_call_id | string | llm_client | jsonl.event.field | n/a | during-event | N=tool_calls | event-triggered | snapshot | one-shot | none | False |
| T.i2 | CF | qualified_name | string | llm_client | jsonl.event.field | n/a | during-event | N=tool_calls | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| T.i3 | DF | arguments | dict | llm_client | jsonl.event.field | n/a | during-event | N=tool_calls | event-triggered | derived-stochastic | re-collectable-analogous | may-contain-V | False |
| T.i4 | CF | ok | boolean | mcp_registry | jsonl.event.field | n/a | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none | False |
| T.i5 | DF | content_len | int | mcp_registry | jsonl.event.field | chars | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none | False |
| T.i6 | CF | elapsed_ms | int | mcp_registry | jsonl.event.field | ms | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none | False |
| R.r1 | CF | iteration | int | llm_client | jsonl.event.field | count | pre-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none | False |
| R.r2 | CF | finish_reason | categorical | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| R.r3 | DF | reasoning_len | int | llm_client | jsonl.event.field | chars | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| R.r4 | DF | usage.prompt_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none | False |
| R.r5 | DF | usage.completion_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| R.r6 | BH | usage.prompt_tokens_details.cached_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none | False |
| R.r7 | BH | system_fingerprint | string | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | stable-in-run | re-collectable-identical | none | False |
| R.r8 | CF | reached_cap | boolean | llm_client | jsonl.event.field | n/a | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| R.r9 | BH | final_message.content | text_free | llm_client | run/final.json | n/a | end-of-run | 1 | event-triggered | derived-stochastic | one-shot | may-contain-V | False |
| E1.1 | CF | kind | categorical | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none | False |
| E1.2 | CF | ts_ms | timestamp_ms | recorder-builtin | jsonl.event.field | ms | during-event | N=events | event-triggered | snapshot | re-collectable-analogous | none | False |
| E1.3 | CF | _run_id | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | stable-in-run | one-shot | none | False |
| M.d6 | DF | tools[].server_name | string | mcp_registry | jsonl.event.field | n/a | pre-event | N=tools_discovered | on-demand | stable-in-run | re-collectable-identical | none | False |
| R.r10 | DF | n_messages | int | llm_client | jsonl.event.field | count | pre-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none | False |
| R.r11 | DF | tool_count (llm_call) | int | llm_client | jsonl.event.field | count | pre-event | N=iterations | event-triggered | derived-deterministic | re-collectable-identical | none | False |
| R.r12 | DF | content_snippet | text_free | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-stochastic | one-shot | may-contain-V | False |
| R.r13 | DF | reasoning_snippet | text_free | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-stochastic | one-shot | may-contain-V | False |
| R.r14 | CF | has_content | boolean | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| R.r15 | CF | has_tool_calls | boolean | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| R.r16 | DF | usage.total_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| R.r17 | DF | usage.completion_tokens_details.reasoning_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| A2.d11 | BH | metadata.llm_cache_status | categorical | agent | jsonl.event.metadata | n/a | post-event | variable-bounded | event-triggered | snapshot | re-collectable-analogous | none | False |
| A2.d12 | BH | remaining_tokens (x-ratelimit-remaining-tokens) | int | llm_client | in-memory-only | tokens | post-event | variable-bounded | polling-able | volatile | one-shot | none | False |
| A4.d10 | CF | metadata.iterations (run_end) | int | agent | jsonl.event.metadata | count | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| A4.d11 | CF | metadata.detail (run_end) | text_free | agent | jsonl.event.metadata | n/a | end-of-run | 1 | event-triggered | snapshot | one-shot | none | False |
| W.d3 | BH | metadata.model (run_metadata) | string | runner | jsonl.event.metadata | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none | False |
| W.d4 | BH | metadata.temperature (run_metadata) | float | runner | jsonl.event.metadata | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none | False |
| W.d5 | BH | metadata.incident_id | string | runner | jsonl.event.metadata | n/a | pre-event | variable-bounded | event-triggered | stable-in-run | re-collectable-identical | none | False |
| W.d6 | CF | metadata.ok (workflow_span) | boolean | orchestrator | jsonl.event.metadata | n/a | post-event | 1 | event-triggered | snapshot | re-collectable-analogous | none | False |
| C3.d6 | CF | metadata.priority (decision_point) | categorical | agent | jsonl.event.metadata | n/a | during-event | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| C3.d7 | CF | metadata.confidence (decision_point) | categorical | agent | jsonl.event.metadata | n/a | during-event | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none | False |
| C3.d8 | CF | metadata.n_hypothesis (decision_point) | int | agent | jsonl.event.metadata | count | during-event | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| C3.d9 | CF | metadata.top_hypothesis (decision_point) | list | agent | jsonl.event.metadata | n/a | during-event | 1 | event-triggered | derived-stochastic | one-shot | may-contain-V | False |
| C3.d10 | CF | metadata.n_steps (decision_point) | int | agent | jsonl.event.metadata | count | during-event | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| C3.d11 | CF | metadata.service (decision_point) | string | agent | jsonl.event.metadata | n/a | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
| C3.d12 | DF | metadata.n_lines (decision_point) | int | agent | jsonl.event.metadata | count | during-event | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none | False |
