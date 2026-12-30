<div align="center">

<img src="assets/hero.svg" width="100%" alt="Indian Sign Language model — trained six-phrase recognizer, text router in development" />

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.6-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Holistic-0097A7?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Research%20Pilot-38516c?style=for-the-badge)

**A multimodal Indian Sign Language assistant research project — connecting visual signing, captions, and human-confirmed communication.**

[Quick start](#run-the-conversation-app) · [Model card](MODEL_CARD.md) · [Architecture](ISL_Unified_Architecture.pdf) · [Adaption](adaption/README.md) · [Developer portfolio](https://github.com/VishwanathArchakMR)

</div>

---

## Run the conversation app

[Download the project ZIP](https://github.com/VishwanathArchakMR/sign-model/archive/refs/heads/main.zip), extract it and open the folder containing `run.py`. On Windows with Python 3.12, double-click **Start.cmd**. On other platforms, run `python3 run.py`. The app opens at [127.0.0.1:8766](http://127.0.0.1:8766/). Stop it with Ctrl+C in the terminal.

**Recorded mode** runs with Python 3.11 or 3.12 and no extra packages. It replays 12 held-out videos with the predictions saved in `model/test.json`. Try clip 19, then clip 02. Open **Compare with dataset label** to see a known mistake. Correct the wording, select a language and confirm. **Speak caption** requires an installed local voice in that language. The Hindi and Kannada wording is a draft and should be checked before use. Editing one language does not translate your changes into the others.

**Model mode** runs the included CPU checkpoint on cached poses for the examples and extracts new landmarks for your own recordings. Install from the repository root on Windows with 64-bit Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\Start.cmd --model
```

On Linux, use `python3.12 -m venv .venv`, the same two pip commands with `.venv/bin/python` and then `.venv/bin/python run.py --model`. Keep the project folder intact. MediaPipe may download its heavy pose asset on the first new turn. No microphone is requested.

- Choose **Open video** for a browser-decodable clip of one complete phrase, up to 10 seconds and 64 MiB. Or choose **Start camera**, check framing, then **Record turn** and **Finish turn**. Keep both hands and shoulders visible. Wait for review before starting the next turn.
- The browser decodes the clip into up to 150 letterboxed 384 × 288 frames. These go to a loopback-only Python process in memory. Keep the tab visible. This sampling differs from the evaluation preprocessing. The published accuracy does not measure this camera workflow.
- A partner can type or paste a complete reply, including mixed-language text. Only confirmed captions and manually submitted turns enter the history. Keep the last 50 turns in the tab, save a JSON copy with both participants’ permission, or clear the conversation. Clearing cannot remove downloaded files.
- **Recorded results** and **Local model** identify the two modes. Neither approves signed replies. Dataset videos are for inspection, never for answering a partner.

### Verify the build

Run these commands from the project root. The browser test needs Playwright and Chrome with H.264 playback. Set `CHROMIUM` to the Chrome executable. The test uses fake camera input and checks frame transport independently of the trained model.

```bash
python -m unittest discover -s tests -v
python checks/pose_test.py
python checks/reproduce.py
python -m pip install playwright
CHROMIUM="$(command -v google-chrome)" python checks/browser.py
```

The unit tests need only Python. The pose and reproduction checks need NumPy and CPU PyTorch. The reproduction check compares eager and exported logits and verifies every prediction against the existing test report. With all model dependencies installed, run `python checks/new_turn.py` for a separate end-to-end smoke test on newly decoded clip 19. This may download the heavy MediaPipe asset. Use a separate signer-disjoint collection to assess new users.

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
    H --> I[Editable captions and optional local speech]
    J --> N[Complete caption]
    J[Text or speech transcript] -. Planned .-> K[Adaption reply selector]
    K -. Proposed contract .-> L{Approved signed card?}
    L -- Yes --> M[Reviewed card playback]
    L -- No --> N
```

The local app supports manual turns and caption replies. The proposed Adaption selector still needs reviewed data and signed playback assets.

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
| Camera and file input | Manual turns. Accuracy on new recordings remains unmeasured |
| Caption review and speech | Editable English, Hindi and Kannada with optional local voices |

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
