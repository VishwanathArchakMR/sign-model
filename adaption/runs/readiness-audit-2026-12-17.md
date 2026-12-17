# Training readiness audit, 2026-12-17

## Verified local inventory

- The existing six-phrase visual recognizer, its exported weights, 43 source-derived clips, and 42 cached landmark records remain in the repository. The documented 9/12 clip result does not establish unseen-signer accuracy.
- The text-model directory contains nine **unreviewed** seed proposals, a family registry, a draft prompt/validator, and an audit script. It contains no exported Adaption dataset, approved training rows, Qwen adapter, paired base-versus-adapter predictions, or trained text-model result.
- The generated 1,000-row Adaption dataset was seen as successful in the app, but no CSV export is present locally. Visible examples included clear unsupported messages labeled `clarify`; those labels are unsuitable as training truth.
- Existing catalogue IDs are lower-case visual phrase IDs. The updated brief proposes six upper-case output IDs; `catalogue/v2/proposed_mapping.json` records a one-to-one proposed mapping without changing the trained visual model.

## Semantic blockers

- `GREETING` is proposed as “Hello,” while the existing video is labeled “Hi, how are you?”
- `THANK_YOU` is proposed for plain thanks, while the existing video is labeled “Thank you so much.”
- No fluent ISL reviewer is currently available to confirm the signed meanings or approve playback. All v2 mapping entries therefore remain pending.
- Kannada, Hindi, romanized, and mixed-language examples need language review. Nine existing seeds are unreviewed; none can be used as gold labels.

## Implemented now

- `catalogue/v2/proposed_mapping.json` preserves the visual IDs and records the meaning conflicts.
- `adaption/release_contract.py` defines the proposed three-action JSON contract, accepts native, romanized, and mixed-language codes, rejects malformed decisions, and retains the original caption when output or playback is not approved.
- Contract tests check the ID mapping, strict JSON, original-caption fallback, approval gate, and romanized/mixed prompt handling.

## Required before a paid training run

1. Export the generated Adaption rows to this workspace for a real row-by-row audit. Preserve the original export unchanged.
2. Resolve the greeting and gratitude meanings with a fluent ISL signer and approve the playback assets. Review the language labels and translations with fluent speakers.
3. Correct, deduplicate, and split semantic families; create independent development and locked test sets. Approve only adjudicated rows.
4. Then capture a base-model benchmark, run Adaption AutoScientist on reviewed training rows, export the actual adapter, and compare the two on the same locked examples.

The proposed 12,000-row target and acceptance metrics are design goals, not completed results. No text-model training, deployment claim, or release artifact exists yet.
