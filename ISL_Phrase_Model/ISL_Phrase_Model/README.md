# Six-phrase Indian Sign Language recognizer

This is a trained, closed-set video classifier. Give it a trimmed video of one complete phrase by one person. It returns a candidate phrase and scores, or asks for a retake when tracking fails. The six labels come from the accompanying ISL-CSLTR pilot. A raw webcam stream needs turn segmentation before this model can consume it.

## Try a video on Windows

From a checkout at `C:\sign-model`, open `C:\sign-model\ISL_Phrase_Model\ISL_Phrase_Model`. Open PowerShell there and run the following commands with 64-bit Python 3.12 installed. Leave your existing resource folders beside the model directory.

```powershell
cd C:\sign-model\ISL_Phrase_Model\ISL_Phrase_Model
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe predict.py --video "..\..\ISL-CSLTR_Six_Phrases\could_you_please_talk_slower\19.mp4"
```

The last command runs an actual held-out example. Replace the path with your own trimmed video to try a new signer. The first fresh video run needs internet to download MediaPipe's heavy pose landmark asset. Further video inference can run offline with the installed dependencies and cached asset. Evaluating or retraining from the included landmark cache requires no video download. For Linux, Colab or Kaggle, install the same requirements with Python 3.12 and run commands from this directory. A matching CUDA PyTorch 2.6.0 installation can be used for training.

## Pilot result

From 43 videos, 42 were eligible. `can_i_help_you/03.mp4` was held out of all splits because its original filename is `cannot help.MP4` while the corpus table labels it “can i help you”. Resolve this with a fluent ISL reviewer before using the clip. The other sentence labels are as supplied by the corpus.

The fixed, seeded split used four training, one validation and two test clips per phrase. The final test set was used after model selection. The corpus subset offers no verified signer ID for each clip. A participant or recording setup can therefore recur across splits. The result describes these twelve known-phrase clips. Recognition on new users, spontaneous sign streams and unfamiliar meanings remains unmeasured.

| Phrase | Correct / test clips |
| --- | ---: |
| Can I help you? | 1 / 2 |
| Can you repeat that please? | 2 / 2 |
| Could you please talk slower? | 2 / 2 |
| Hi, how are you? | 2 / 2 |
| Thank you so much | 1 / 2 |
| What is your phone number? | 1 / 2 |
| **All six** | **9 / 12 (75%)** |

Test macro-F1 was **0.739**, with zero tracking rejects. An always-one-class baseline gets 2/12 on this balanced test set. The observed errors were help → thanks, thanks → greeting, and phone number → repeat. See `model/test.json` for each prediction and the confusion matrix.

## What was trained

The encoder comes from AI4Bharat's official INCLUDE ST-GCN (epoch 215, step 23543). We verified its graph adjacency and loaded all 170 encoder state entries strictly. Its original head classified 263 isolated signs. The replacement head classifies the six whole phrases. The full INCLUDE training dataset and the speech models are unnecessary for these steps.

The extractor decodes each RGB video at its native frame rate using MediaPipe Holistic 0.10.21, complexity 2, with a new tracker for each clip. It uses the OpenHands minimal-27 selection from body, left hand and right hand, zeros for undetected joints, and the released clip-level shoulder normalization. Only x and y enter the encoder. Clips keep their native length, with no inter-clip padding. The selected head uses the average final encoder features and the difference between late and early feature averages. Train-only feature centering/scaling and a six-way linear layer map the resulting 512 features to logits.

| Candidate | Validation correct | Validation macro-F1 | Validation cross-entropy |
| --- | ---: | ---: | ---: |
| Frozen encoder, whole-clip mean | 4 / 6 | 0.556 | 1.333 |
| **Frozen encoder, mean and early/late difference** | **4 / 6** | **0.611** | **1.256** |
| Update final block, mean and early/late difference | 4 / 6 | 0.611 | 1.266 |

We selected by validation macro-F1, breaking ties using lower validation cross-entropy. The selected head had 3,078 trainable parameters and was saved at epoch 49. Updating the final block did not improve the selection score. The training report includes optimizer-stage outcomes, seed and checkpoint provenance.

## Use the trained weights

- `model/recognizer.pt` contains the trained encoder, head, feature normalization and label order. The video command loads this checkpoint. `network.load_model` can load it into a Python service.
- `model/recognizer.ts` is a standalone TorchScript export of the same trained network. Use `torch.jit.load("model/recognizer.ts").eval()` on CPU. Its input is float32 `[batch, 2, frames, 27]` after the provided video extraction and normalization. Its output is `[batch, 6]` logits. The embedded `model.json` lists the label order. Use individual clips or batches of equal length. Extra zero padding will affect the output.
- `predict.py` returns `confirm_or_repeat` for tracked clips and `retake` for inadequate tracking. It requires at least 3 frames and 10% of frames with both shoulders visible and at least one hand detected. This is a basic tracking check. Softmax scores are uncalibrated, and unsupported signing may still receive a confident candidate. Ask the signer to confirm before speaking it.

## Evaluate and retrain

Run these commands from this directory using the environment where you installed the requirements (on Windows use `.\.venv\Scripts\python.exe` for `python`).

```powershell
python evaluate.py
$base = Get-ChildItem "..\include_stgcn (1)" -Recurse -Filter "epoch=215-step=23543.ckpt" | Select-Object -First 1
python train.py --base "$($base.FullName)" --split-mode clip --out runs/retrained
python evaluate.py --model runs/retrained/recognizer.pt --out runs/retrained/test.json
python export.py --model runs/retrained/recognizer.pt --out runs/retrained/recognizer.ts
```

The included `poses/` contains the 42 cached per-clip features used in this run. To rebuild these from the videos use `python prepare.py --videos "../../ISL-CSLTR_Six_Phrases" --out poses-rebuilt` and pass `--poses poses-rebuilt` to training and evaluation. The base loader expects the published checkpoint with SHA-256 `4431c46087b2f71a824274a4654179e7bcc7d443cbc60bb95d12a9f11361c7ef`. If your copy has a different name, point `--base` to that file. The official release is linked in `vendor/NOTICE.md`. The original training YAML is included for provenance. Its old dataset paths are unused.

For a stronger evaluation, collect multiple takes of each of the six phrases with verified signer IDs. Keep every session from any one signer in a single split. Create a CSV with the same fields as `data/pilot.csv`, entering a relative video path, one of the six labels, `train`, `validation`, `test`, or `exclude`, the verified signer ID, and the SHA-256 of each video. The original source path and note can be blank for new clips. Each evaluated split needs all six labels. Use the same new manifest in each command:

```text
python prepare.py --videos path/to/clips --manifest data/reviewed.csv --out reviewed-poses
python train.py --base path/to/base.ckpt --poses reviewed-poses --manifest data/reviewed.csv --split-mode signer --out runs/signer-pilot
python evaluate.py --model runs/signer-pilot/recognizer.pt --poses reviewed-poses --manifest data/reviewed.csv --out runs/signer-pilot/test.json
```

The signer mode checks for empty or overlapping signer IDs and exact duplicate video hashes. Include idle, incomplete, unfamiliar and occluded signing in a separate rejection study before enabling automatic delivery. Reserve a fresh signer cohort if the current test examples influence future design decisions.

## Provenance

See `vendor/NOTICE.md`, the OpenHands license and citation, and `data/DATASET_NOTICE.txt` for dataset attribution, source URLs and terms. The pilot recordings are by Elakkiya R and NATARAJAN B, ISL-CSLTR v1 (2021), DOI 10.17632/kcmpdxky7p.1. The included landmark derivatives follow the adapted subset's CC BY-SA 4.0 terms. This package contains derived landmarks; the original videos remain in your dataset folder.

The visual model was trained using PyTorch on CPU. Adaption's published AutoScientist model list does not currently list OpenHands ST-GCN. The Qwen text-to-card component in the broader project is a separate training task. [Adaption supported models](https://docs.adaptionlabs.ai/autoscientist/supported-models/)
