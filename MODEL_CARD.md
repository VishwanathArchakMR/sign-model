# Model card — Six-phrase Indian Sign Language recognizer

## Model identity
A closed-set research video classifier adapted from AI4Bharat's INCLUDE ST-GCN encoder. The original 263-sign head is replaced by a six-phrase head using mean and early/late encoder features (512 features). The selected head has 3,078 trainable parameters. See the [training guide](ISL_Phrase_Model/ISL_Phrase_Model/README.md) for checkpoint provenance and model selection.

## Input and output
- Input: one trimmed video of one complete supported phrase by one person.
- Preprocessing: MediaPipe Holistic, OpenHands minimal-27 selection, shoulder normalization.
- TorchScript input: float32 tensor [batch, 2, frames, 27]; output: six logits. Use individual or equal-length clips; padding changes outputs.
- Inference: candidate phrase and uncalibrated scores, or retake for inadequate tracking.
- Files: [recognizer documentation and artifacts](ISL_Phrase_Model/ISL_Phrase_Model/README.md), including model/recognizer.pt and model/recognizer.ts.

## Evaluation
43 source clips, 42 eligible; fixed split of 24 training, 6 validation and 12 test clips. One conflicting label was excluded. Reported held-out clip accuracy 75% (9/12), macro-F1 0.739. These are existing repository results, not a new benchmark. Signer identities are not verified across splits. No unseen-signer, spontaneous signing or unsupported-phrase benchmark is reported.

## Intended use
Research, reproducible experimentation, demonstrations of six known phrases with explicit signer confirmation. This is not a replacement for a qualified ISL interpreter, especially in medical, legal or emergency contexts.

## Limitations and safeguards
The classifier is closed-set, may confidently misclassify unsupported signing, and does not translate unrestricted ISL. Softmax scores are not calibrated. Tracking checks do not prove semantic correctness. Obtain confirmation before speaking or acting on a candidate. Obtain consent for recording and ensure permissions before redistributing clips. The draft text router and signed-card catalogue require separate language and ISL review.

## Data and licensing
See [dataset attribution](ISL-CSLTR_Six_Phrases/README.txt) and [upstream notices](ISL_Phrase_Model/ISL_Phrase_Model/vendor/NOTICE.md). No blanket repository or model license is asserted here. Review applicable terms before redistributing weights or data.

## Roadmap
Resolve label ambiguity, collect consented signer-identified clips, use signer-disjoint evaluation, test out-of-vocabulary rejection and calibration, review multilingual mappings and playback, then train and benchmark the Adaption text selector. No trained text adapter or validated live assistant is claimed.

## Conversation interface

The [local app](README.md#run-the-conversation-app) separates historical replay, inference over stored landmarks and inference on new browser frames. Camera and file turns use a bounded, resized frame stream. No accuracy estimate is available for this path. Speaker edits stay in the browser and are never training labels. English is the source caption. The other language drafts are separate from the review catalogue. Signed reply playback stays disabled.
