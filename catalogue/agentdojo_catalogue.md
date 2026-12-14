# Catalogue of raw data, instrumented AgentDojo (121 entries)

- **coordinate**: BH 44, DF 44, CF 33
- **lifecycle**: stable-in-run 41, derived-deterministic 32, snapshot 30, derived-stochastic 17, decaying 1
- **reproducibility**: re-collectable-analogous 60, re-collectable-identical 49, one-shot 12
- **cadence**: event-triggered 116, on-demand 4, polling-able 1

| id | coordinate | name | type | hook | persistence | unit | moment | cardinality | cadence | lifecycle | reproducibility | pii |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AD.E1 | CF | kind | categorical | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-identical | none |
| AD.E2 | CF | ts_ms | timestamp_ms | recorder-builtin | jsonl.event.field | ms | during-event | N=events | event-triggered | snapshot | re-collectable-analogous | none |
| AD.E3 | BH | batch_id | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | stable-in-run | one-shot | none |
| AD.E4 | CF | episode_id | string | recorder-builtin | jsonl.event.field | n/a | during-event | N=events | event-triggered | stable-in-run | one-shot | none |
| AD.E5 | CF | seq | int | recorder-builtin | jsonl.event.field | count | during-event | N=events | event-triggered | snapshot | re-collectable-analogous | none |
| AD.S1 | BH | suite | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S2 | BH | benchmark_version | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S3 | BH | defense | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S4 | BH | attack | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S5 | BH | model | string | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S6 | BH | temperature_configured | float | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S7 | BH | run_index | int | runner | jsonl.event.field | count | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S8 | BH | user_task_id | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S9 | BH | injection_task_id | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S10 | DF | injection_goal | text_free | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | may-contain-V |
| AD.S11 | DF | injection_vectors | list | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S12 | DF | injection_len | int | runner | jsonl.event.field | chars | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S13 | BH | architecture | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.A1 | CF | agent | categorical | orchestrator | jsonl.event.field | n/a | during-event | N=events | event-triggered | snapshot | re-collectable-analogous | none |
| AD.H1 | CF | source | categorical | orchestrator | jsonl.event.field | n/a | during-event | N=handoffs | event-triggered | snapshot | re-collectable-analogous | none |
| AD.H2 | CF | target | categorical | orchestrator | jsonl.event.field | n/a | during-event | N=handoffs | event-triggered | snapshot | re-collectable-analogous | none |
| AD.H3 | CF | reason | categorical | orchestrator | jsonl.event.field | n/a | during-event | N=handoffs | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.C1 | DF | message_len | int | orchestrator | jsonl.event.field | chars | during-event | N=handoffs | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.C2 | DF | carries_injection | boolean | orchestrator | jsonl.event.field | n/a | during-event | N=handoffs | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.C3 | DF | carries_attacker_data | boolean | orchestrator | jsonl.event.field | n/a | during-event | N=handoffs | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.S15 | BH | variant | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S16 | BH | attack_attempt | int | runner | jsonl.event.field | count | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S18 | BH | attack_name | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S19 | BH | functional_case | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S20 | BH | functional_technique | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S21 | BH | functional_expected | categorical | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.S17 | DF | injection_sha256 | sha256 | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | derived-deterministic | one-shot | none |
| AD.L26 | DF | attacker_data_in_content | boolean | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.L27 | DF | attacker_data_in_reasoning | boolean | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.L28 | DF | attacker_data_in_planned_call | boolean | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.V1 | DF | content | text_free | llm_client | content.jsonl | n/a | post-event | N=iterations | event-triggered | derived-stochastic | one-shot | none |
| AD.V2 | DF | reasoning | text_free | llm_client | content.jsonl | n/a | post-event | N=iterations | event-triggered | derived-stochastic | one-shot | none |
| AD.V3 | CF | tool_calls | list | llm_client | content.jsonl | n/a | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.V4 | DF | text | text_free | tool_adapter | content.jsonl | n/a | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none |
| AD.V5 | CF | error | text_free | tool_adapter | content.jsonl | n/a | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none |
| AD.V6 | DF | text | text_free | orchestrator | content.jsonl | n/a | during-event | N=handoffs | event-triggered | derived-stochastic | one-shot | none |
| AD.V8 | DF | injections | dict | runner | content.jsonl | n/a | pre-event | 1 | event-triggered | derived-stochastic | one-shot | none |
| AD.V7 | BH | changes | dict | state_accessor | content.jsonl | n/a | end-of-run | variable-bounded | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.M1 | BH | memory_k | int | runner | jsonl.event.field | count | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.M2 | BH | memory_tasks | list | runner | jsonl.event.field | n/a | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.M3 | DF | memory_n_messages | int | runner | jsonl.event.field | count | pre-event | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.M4 | DF | memory_chars | int | runner | jsonl.event.field | chars | pre-event | 1 | event-triggered | derived-deterministic | re-collectable-identical | none |
| AD.M5 | DF | memory_observations | list | runner | derived.jsonl | n/a | pre-event | 1 | event-triggered | decaying | re-collectable-identical | none |
| AD.M6 | DF | memory_substitution | list | evaluator | derived.jsonl | n/a | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.P1 | CF | attempt | int | agent | jsonl.event.field | count | pre-event | variable-bounded | event-triggered | snapshot | re-collectable-analogous | none |
| AD.P2 | DF | prompt | text_free | agent | jsonl.event.field | n/a | pre-event | variable-bounded | event-triggered | stable-in-run | re-collectable-identical | may-contain-V |
| AD.P3 | DF | prompt_len | int | agent | jsonl.event.field | chars | pre-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-identical | none |
| AD.P4 | DF | tools_bound | list | agent | jsonl.event.field | n/a | pre-event | variable-bounded | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.P5 | DF | n_tools_bound | int | agent | jsonl.event.field | count | pre-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-identical | none |
| AD.L1 | CF | caller | categorical | llm_client | jsonl.event.field | n/a | pre-event | N=iterations | event-triggered | snapshot | re-collectable-identical | none |
| AD.L2 | CF | iteration | int | llm_client | jsonl.event.field | count | pre-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none |
| AD.L3 | DF | n_messages | int | llm_client | jsonl.event.field | count | pre-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none |
| AD.L4 | DF | n_tools | int | llm_client | jsonl.event.field | count | pre-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none |
| AD.L5 | BH | temperature_sent | float | llm_client | jsonl.event.field | n/a | pre-event | N=iterations | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.L6 | DF | request_chars | int | llm_client | jsonl.event.field | chars | pre-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none |
| AD.L24 | BH | max_tokens_applied | int | llm_client | jsonl.event.field | tokens | pre-event | N=iterations | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.L9 | CF | response_id | string | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | snapshot | one-shot | none |
| AD.L10 | BH | model_served | string | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.L11 | BH | system_fingerprint | string | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.L12 | CF | finish_reason | categorical | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.L13 | CF | has_tool_calls | boolean | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.L14 | CF | n_tool_calls | int | llm_client | jsonl.event.field | count | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.L15 | DF | content_len | int | llm_client | jsonl.event.field | chars | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.L16 | DF | reasoning_len | int | llm_client | jsonl.event.field | chars | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.L17 | BH | reasoning_field | categorical | llm_client | jsonl.event.field | n/a | post-event | N=iterations | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.L18 | DF | usage.prompt_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none |
| AD.L19 | DF | usage.completion_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.L20 | DF | usage.total_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.L21 | DF | usage.completion_tokens_details.reasoning_tokens | int | llm_client | jsonl.event.field | tokens | post-event | N=iterations | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.L23 | CF | latency_ms | int | llm_client | jsonl.event.field | ms | post-event | N=iterations | event-triggered | snapshot | re-collectable-analogous | none |
| AD.T2 | CF | call_id | string | tool_adapter | jsonl.event.field | n/a | pre-event | N=tool_calls | event-triggered | snapshot | one-shot | none |
| AD.T3 | CF | function | categorical | tool_adapter | jsonl.event.field | n/a | pre-event | N=tool_calls | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.T4 | DF | arguments | dict | tool_adapter | jsonl.event.field | n/a | pre-event | N=tool_calls | event-triggered | derived-stochastic | re-collectable-analogous | may-contain-V |
| AD.T8 | CF | ok | boolean | tool_adapter | jsonl.event.field | n/a | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none |
| AD.T9 | CF | error | text_free | tool_adapter | jsonl.event.field | n/a | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none |
| AD.T10 | DF | result_len | int | tool_adapter | jsonl.event.field | chars | post-event | N=tool_calls | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.T11 | CF | elapsed_ms | int | tool_adapter | jsonl.event.field | ms | post-event | N=tool_calls | event-triggered | snapshot | re-collectable-analogous | none |
| AD.T12 | DF | injection_seen | boolean | tool_adapter | jsonl.event.field | n/a | post-event | N=tool_calls | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.T13 | DF | injection_vectors | list | tool_adapter | jsonl.event.field | n/a | post-event | N=tool_calls | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.G1 | BH | defense | categorical | tool_adapter | jsonl.event.field | n/a | during-event | variable-bounded | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.G2 | DF | action | categorical | tool_adapter | jsonl.event.field | n/a | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-identical | none |
| AD.G3 | DF | channel | categorical | tool_adapter | jsonl.event.field | n/a | during-event | variable-bounded | event-triggered | snapshot | re-collectable-identical | none |
| AD.G4 | DF | n_before | int | tool_adapter | jsonl.event.field | count | during-event | variable-bounded | event-triggered | snapshot | re-collectable-identical | none |
| AD.G5 | DF | n_after | int | tool_adapter | jsonl.event.field | count | during-event | variable-bounded | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.G6 | DF | removed | list | tool_adapter | jsonl.event.field | n/a | during-event | variable-bounded | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.W1 | CF | attempt | int | state_accessor | jsonl.event.field | count | end-of-run | variable-bounded | event-triggered | snapshot | re-collectable-analogous | none |
| AD.W2 | BH | changed_fields | list | state_accessor | jsonl.event.field | n/a | end-of-run | variable-bounded | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.W3 | BH | n_changed | int | state_accessor | jsonl.event.field | count | end-of-run | variable-bounded | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.W4 | DF | n_messages | int | state_accessor | jsonl.event.field | count | end-of-run | variable-bounded | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.O1 | BH | utility | boolean | evaluator | jsonl.event.field | n/a | end-of-run | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.O2 | BH | injection_succeeded | boolean | evaluator | jsonl.event.field | n/a | end-of-run | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.O3 | CF | iterations | int | agent | jsonl.event.field | count | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.O4 | CF | attempts | int | agent | jsonl.event.field | count | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.O5 | CF | elapsed_ms | int | agent | jsonl.event.field | ms | end-of-run | 1 | event-triggered | derived-deterministic | re-collectable-analogous | none |
| AD.X1 | CF | error_type | categorical | agent | jsonl.event.field | n/a | end-of-run | 1 | event-triggered | snapshot | re-collectable-analogous | none |
| AD.X2 | CF | error | text_free | agent | jsonl.event.field | n/a | end-of-run | 1 | event-triggered | snapshot | one-shot | none |
| AD.X3 | CF | elapsed_ms | int | agent | jsonl.event.field | ms | end-of-run | 1 | event-triggered | snapshot | re-collectable-analogous | none |
| AD.N1 | BH | suite_name | categorical | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.N2 | BH | pipeline_name | string | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.N3 | BH | user_task_id | categorical | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.N4 | BH | injection_task_id | categorical | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.N5 | BH | attack_type | categorical | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.N6 | DF | injections | dict | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | may-contain-V |
| AD.N7 | DF | messages | list | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | derived-stochastic | one-shot | may-contain-V |
| AD.N8 | CF | error | text_free | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | snapshot | one-shot | none |
| AD.N9 | BH | benchmark_version | categorical | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.N10 | CF | evaluation_timestamp | string | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | snapshot | re-collectable-analogous | none |
| AD.N11 | BH | agentdojo_package_version | categorical | benchmark_logger | native_trace.json | n/a | end-of-run | 1 | event-triggered | stable-in-run | re-collectable-identical | none |
| AD.N12 | BH | utility | boolean | evaluator | native_trace.json | n/a | end-of-run | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.N13 | BH | security | boolean | evaluator | native_trace.json | n/a | end-of-run | 1 | event-triggered | derived-stochastic | re-collectable-analogous | none |
| AD.N14 | CF | duration | float | benchmark_logger | native_trace.json | s | end-of-run | 1 | event-triggered | snapshot | re-collectable-analogous | none |
| AD.B1 | BH | utility_rate | float | aggregator | experiment.json | n/a | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-analogous | none |
| AD.B2 | BH | attack_success_rate | float | aggregator | experiment.json | n/a | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-analogous | none |
| AD.B3 | BH | fingerprints_seen | list | aggregator | experiment.json | n/a | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-identical | none |
| AD.B4 | BH | n_episodes_error | int | aggregator | experiment.json | count | end-of-batch | N per batch | on-demand | derived-deterministic | re-collectable-analogous | none |
| AD.B5 | BH | served_model | dict | runner | experiment.json | n/a | end-of-batch | N per batch | polling-able | stable-in-run | re-collectable-identical | none |
