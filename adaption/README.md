# Adaption reply selector — current state

This folder is a draft foundation for the six-card reply-selection model. No Qwen training run, measured text-model baseline, approved multilingual training set, or public model release exists here yet. The nine `data/seed_proposals.jsonl` records are illustrative, unreviewed proposals. Do not upload them as gold labels.

## Files

- `../catalogue/v1/cards.json`: six stable IDs and draft meanings. Captions and playback assets are explicitly unreviewed/missing.
- `prompts/rubric.md`: decision rules for human review.
- `data/family_splits.json`: seed family registry; all current seed families are training only.
- `data/seed_proposals.jsonl`: authoring records, including Kannada and Hindi proposals requiring native review.
- `selection.py`: prompt renderer shared by upload and inference, strict JSON validator, paired scorer.

## Prepare a real upload

Have fluent source-language reviewers resolve each proposed label and wording. Separately, have fluent ISL users approve card meanings and public playback. Add independently authored development and private test families to the registry; keep their rows out of training. Expand reviewed training families in Adaption Adaptive Data, checking every transformed label and preserving the family split. Aim for at least 1,000 effective SFT rows, with all six cards and the two fallback actions represented across English, Kannada and Hindi.

Mark only adjudicated training rows `"review_status":"approved"`. Then run from `C:\sign-model`:

```powershell
py -3.12 .\adaption\selection.py upload .\adaption\data\reviewed.jsonl .\adaption\data\upload.csv
```

The command refuses an empty or unreviewed upload. The CSV has exactly `prompt` and `completion` columns. Import it into Adaptive Data, preview both columns, and confirm that any adapted/expanded dataset keeps the exact decision labels. Pin `Qwen/Qwen3.5-0.8B`, instruction SFT and LoRA in AutoScientist; inspect the current model list and estimated credits before launch.

## Evaluate a real export

Use the same `selection.render(message, language)` for untouched base and exported adapter inference, with the same catalogue version and decoding controls. Save one JSONL record per locked example containing `example_id`, `language`, `catalogue_version`, `expected_action`, `expected_phrase_id`, `base_raw`, and `adapter_raw`. Raw fields contain the actual model text, not parsed or corrected decisions. Then run:

```powershell
py -3.12 .\adaption\selection.py score .\adaption\eval\paired_predictions.jsonl
```

The scorer counts paired correctness, invalid outputs and wrong cards. It does not generate model predictions. Keep the private test sealed until selecting one candidate on development data. Record run ID, dataset revision, hashes, model revisions and raw outputs before claiming improvement.

## Product boundary

A valid `show_card` still needs an approved signed asset for that ID; otherwise display the unchanged original caption. A corrected or ambiguous message must never silently select a different card. The visual package is currently at `C:\sign-model\ISL_Phrase_Model\ISL_Phrase_Model`, one directory deeper than its own README assumes.
