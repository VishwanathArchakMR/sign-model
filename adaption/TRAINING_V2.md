# V2 training pipeline — development handoff

This branch adds the new pipeline without changing the existing visual recognizer or the legacy files. The actual 1,000-row export is still missing. No language labels or videos have been approved by this change. No training job has been submitted.

## 1. Intake

Export the real Adaption dataset as CSV with prompt and completion columns. Preserve that file unchanged and do not commit private conversations or held-out examples to GitHub.

From the repository root:

```powershell
py -3.12 -m adaption.training_v2 audit adaption/data/generated.csv adaption/data/review_queue.jsonl adaption/data/audit_report.json
```

The intake supports the existing v1 structured prompt and v2 structured prompt, with the Input JSON suffix. Other layouts are flagged for manual recovery. It extracts script hints from the message (not the instruction), preserves raw prompt and completion, proposes legacy action aliases, flags unresolved clarification text, greeting/gratitude conflicts, duplicate messages and conflicting labels, and records SHA-256 provenance. It does not certify semantic correctness or infer romanized language from script alone.

## 2. Review

Resolve the catalogue meanings with a fluent ISL reviewer before release training. Assign human reviewers for source-language text. For each queue entry, correct the message/language if needed while preserving raw fields, supply the final decision with action, sign_id, clarification, record reviewer and set review_status to approved only after adjudication. Assign a semantic family and split. Create a separate registry JSON with a families object mapping family IDs to train, dev or test. Keep translations, paraphrases and contrastive examples together. Independently author held-out families and check near-duplicates manually; the automatic gate catches normalized exact duplicates, not all semantic leakage.

Do not convert all legacy clarify labels automatically. A clear unsupported utterance should be SHOW_CAPTION. A genuine clarification needs a reviewed question in the source language.

## 3. Export

After approval of all catalogue meanings, update the catalogue version and align the approved rows with it. Use the current shared v2 prompt renderer. With independently reviewed train, dev and test families:

```powershell
py -3.12 -m adaption.training_v2 export adaption/data/reviewed_v2.jsonl adaption/data/family_splits_v2.json adaption/data/export_v2
```

The export contains train.csv, dev.jsonl, test.jsonl and a manifest with hashes. Upload only train.csv to Adaptive Data/AutoScientist; use dev for candidate selection and keep test private. Start with the existing README's proposed Qwen small-model LoRA recipe if the model is still supported and its multilingual baseline is adequate. No paid run without checking actual estimated credits. Capture model revision, recipe, dataset hashes and actual run ID.

## 4. Evaluation

Use the exported prompts unchanged for both base and adapter. Preserve raw model output. Produce one JSONL prediction row per benchmark example with example_id, base_raw and adapter_raw (both strings). Once the final candidate is selected on dev, evaluate against the locked test:

```powershell
py -3.12 -m adaption.training_v2 score adaption/data/export_v2/test.jsonl adaption/eval/paired_v2.jsonl
```

The scorer rejects duplicate, unknown or missing predictions and reports paired-set route accuracy, strict contract validity, sign precision/recall, false sign selection on non-sign inputs, clarification routing recall, and per-language results. Clarification wording requires separate human assessment. Metrics are not measured until genuine predictions exist. No playback approval is inferred by successful training.

## 5. Regression tests

```powershell
py -3.12 -m unittest discover -s tests -v
```

New tests cover legacy conversion, conflicting labels, unchanged source bytes, catalogue gate, family isolation, duplicate rejection, held-out export isolation and paired scoring. Fixtures are synthetic and must not be used as real evaluation metrics.
