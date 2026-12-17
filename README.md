# Indian Sign Language assistant pilot

This repository contains a six-phrase Indian Sign Language (ISL) video recognizer and the draft data preparation tools for an Adaption text-to-signed-card selector. The recognizer is trained; the Adaption reply selector is **not trained yet**.

## What is here

- [`ISL_Phrase_Model/ISL_Phrase_Model`](ISL_Phrase_Model/ISL_Phrase_Model/README.md): video preprocessing, a trained six-class recognizer, evaluation, and retraining code. On the included 12-clip test split it got 9/12 correct, macro F1 0.739. Signer-independent accuracy is unknown.
- [`ISL-CSLTR_Six_Phrases`](ISL-CSLTR_Six_Phrases/README.txt): 43 source-derived sample videos, manifest, and attribution. The original dataset is credited in its README.
- [`catalogue/v1/cards.json`](catalogue/v1/cards.json): draft stable phrase IDs. Signed playback assets and translations still need ISL and language review.
- [`catalogue/v2/proposed_mapping.json`](catalogue/v2/proposed_mapping.json): proposed upper-case routing IDs from the updated brief, mapped to the existing visual IDs. Greeting and gratitude meanings need ISL review.
- [`adaption`](adaption/README.md): draft routing rubric, proposed examples, strict JSON validation, and scoring tools. The current Adaption invented dataset has label mistakes, so it must be corrected and reviewed before training.
- [`include_metadata (1)`](include_metadata%20(1)/Train_Test_Split/train_include.csv): reference metadata from INCLUDE. The upstream base checkpoint is excluded from Git; its source and hash are in the recognizer README.
- [`ISL_Unified_Architecture.pdf`](ISL_Unified_Architecture.pdf): architecture sketch.

## Try the recognizer

From the repository root with Python 3.12 installed on Windows:

```powershell
cd .\ISL_Phrase_Model\ISL_Phrase_Model
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe predict.py --video "..\..\ISL-CSLTR_Six_Phrases\could_you_please_talk_slower\19.mp4"
```

The first prediction may download the MediaPipe pose asset. See the [recognizer guide](ISL_Phrase_Model/ISL_Phrase_Model/README.md) for evaluation and retraining. The excluded upstream ST-GCN checkpoint is needed only for retraining the encoder-based classifier, not for running the included trained weights.

## Next model step

Review the generated Adaption examples with fluent English, Kannada, Hindi and ISL reviewers. Fix incorrect routing labels, then export approved prompt/completion rows and train the text reply selector in Adaption AutoScientist. The [Adaption guide](adaption/README.md) has the current preparation and evaluation commands. Do not claim a trained text model or deploy signed replies until that review is complete.

The updated project brief proposes a three-action output contract with clarification text and romanized or mixed-language inputs. Its draft implementation is in [`adaption/release_contract.py`](adaption/release_contract.py). The [training-readiness audit](adaption/runs/readiness-audit-2026-12-17.md) records the unresolved data and sign-review issues.

## Repository contents and licensing

The included ISL-CSLTR-derived clips carry the attribution and license details in [`ISL-CSLTR_Six_Phrases/README.txt`](ISL-CSLTR_Six_Phrases/README.txt). The vendored ST-GCN implementation has separate notices in [`vendor/NOTICE.md`](ISL_Phrase_Model/ISL_Phrase_Model/vendor/NOTICE.md). No blanket license is asserted for the remaining original code here.

Downloaded speech models under `models/`, the upstream ST-GCN checkpoint, local environments, and caches are excluded from Git to keep the repository usable. Their absence does not affect the included recognizer inference path.
