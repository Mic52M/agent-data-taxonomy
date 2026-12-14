# Blind rating of the assignment rules

Two blind samples of 60 raw data each, drawn from the two catalogues. A
rater who has not seen the catalogue assigns coordinate, lifecycle and
reproducibility to each item from its description only, and the agreement
with the authors' assignment is measured with Cohen's kappa. The protocol
is in amendments 16 to 19 of
[`src/case_agentdojo/PREREGISTRATION.md`](../../src/case_agentdojo/PREREGISTRATION.md).

| File | Content |
|---|---|
| `sample_ids.json`, `sample2_ids.json` | ids of the raw data in the two samples |
| `items.json`, `items2.json` | the items shown to the rater (no attribute values) |
| `rating_sheet.html` | the rating page used by human raters |
| `llm_qwen*.json`, `llm_qwen*_raw.jsonl`, `llm_qwen*_manifest.json` | answers, raw outputs and run manifest of the automatic rater (Qwen3.8 27B, temperature 0), produced by [`scripts/interrater_llm.py`](../../scripts/interrater_llm.py) |
| `agreement*.json` | agreement and kappa per attribute, with every disagreement, produced by [`scripts/interrater_kappa.py`](../../scripts/interrater_kappa.py) |
| `agreement_llm_qwen_pre_amendment18.json`, `agreement2_llm_qwen_frozen.json` | results frozen before the corrections of amendment 18 and on the second sample |
| `amendment18_proposal.md` | the corrections of amendment 18 and their reasons |

The answer keys (`key_DO_NOT_SHARE.json`, `key2_DO_NOT_SHARE.json`) are
withheld while the human rating is open, so that a rater cannot see them.
They will be added to this folder when the rating closes; `make kappa`
needs them.
