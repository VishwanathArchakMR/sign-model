<div align="center">

<img src="assets/hero.svg" width="100%" alt="Indian Sign Language model — trained six-phrase recognizer, text router in development" />

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.6-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Holistic-0097A7?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Research%20Pilot-38516c?style=for-the-badge)

**A multimodal Indian Sign Language assistant research project — connecting visual signing, captions, and human-confirmed communication.**

[Quick start](#try-the-recognizer) · [Model card](MODEL_CARD.md) · [Architecture](ISL_Unified_Architecture.pdf) · [Adaption](adaption/README.md) · [Developer portfolio](https://github.com/VishwanathArchakMR)

</div>

---

## 01 / The mission

Make everyday conversations more accessible for deaf and hearing users through AI that recognizes a small vocabulary of Indian Sign Language phrases, communicates uncertainty, and preserves the original message when a signed reply cannot be safely selected.

The long-term design connects video recognition, speech transcription, multilingual captions, spoken replies and reviewed signed cards. This repository is a **six-phrase research pilot**, not a general-purpose ISL translator or a validated live video-call assistant.

## 02 / Measured visual-model results

| Metric | Documented result |
|---|---:|
| Source-derived videos | 43 |
| Eligible clips | 42 |
| Supported phrases | 6 |
| Train / validation / test | 24 / 6 / 12 |
| Held-out clip accuracy | **9 / 12 (75%)** |
| Test macro-F1 | **0.739** |
| Test tracking rejects | 0 |
| Unseen-signer accuracy | Not established |

These results are reported in the [recognizer documentation](ISL_Phrase_Model/ISL_Phrase_Model/README.md), not independently rerun for this README. The small clip split has no verified signer separation; these numbers cannot establish generalization.

| Recognized phrase | Correct / test clips |
|---|---:|
| Can I help you? | 1 / 2 |
| Can you repeat that please? | 2 / 2 |
| Could you please talk slower? | 2 / 2 |
| Hi, how are you? | 2 / 2 |
| Thank you so much | 1 / 2 |
| What is your phone number? | 1 / 2 |

## 03 / System architecture

```mermaid
flowchart TD
    A[Trimmed ISL video] --> B[MediaPipe Holistic]
    B --> C[OpenHands minimal-27 landmarks]
    C --> D[Pretrained INCLUDE ST-GCN encoder]
    D --> E[Trained six-class phrase head]
    E --> F{Tracking adequate?}
    F -- No --> G[Request retake]
    F -- Yes --> H[Candidate phrase and user confirmation]
    H -. Future integration .-> I[Multilingual captions and speech]
    J[Text or speech transcript] -. Planned .-> K[Adaption reply selector]
    K -. Proposed contract .-> L{Approved signed card?}
    L -- Yes --> M[Reviewed card playback]
    L -- No --> N[Preserve original caption or clarify]
```

The solid visual-recognition path reflects the included implementation; dotted paths represent planned integrations or the draft reply-selector workflow. No end-to-end speech or signed-card deployment is claimed.

## 04 / Development status

| Component | Status |
|---|---|
| Six-class video recognizer | Trained; weights included |
| TorchScript export | Included |
| Evaluation and retraining tools | Included |
| Adaption reply-selection preparation and validation | Draft implementation |
| English, Kannada and Hindi routing data | Requires fluent-language review |
| Signed-card mappings and playback | Pending fluent ISL review |
| Text-selector training, paired evaluation and export | Not completed |
| Live camera turn segmentation and integrated speech pipeline | Not validated |

## 05 / Repository guide

This repository contains a six-phrase Indian Sign Language (ISL) video recognizer and the draft data preparation tools for an Adaption text-to-signed-card selector. The recognizer is trained; the Adaption reply selector is **not trained yet**.

### What is here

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


---

<div align="center">

**Accessibility through evidence, transparency and human confirmation.**

[View developer profile](https://github.com/VishwanathArchakMR) · [Explore more projects](https://github.com/VishwanathArchakMR/VishwanathArchakMR/blob/main/PROJECTS.md)

</div>
