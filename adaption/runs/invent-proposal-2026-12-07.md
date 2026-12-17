# Invent a Dataset proposal — 2026-12-07

Status: launched with the user's approval. The Adaption dashboard showed `Running` on 2026-12-07 at 18:16 IST. Completion and final row count are pending.

Adaption page: https://adaptionlabs.ai/app/invent/b09922e7-dc69-479a-bbd5-fb5aa717d89f/summary
Dataset page: https://adaptionlabs.ai/app/dataset/b09922e7-dc69-479a-bbd5-fb5aa717d89f

Displayed configuration: `isl_reply_card_selector`, Text, Instruction dataset, 1,000 rows, 100-credit estimated cost, 1,250-credit pre-launch balance. These are proposed candidate rows and are not reviewer-approved or an AutoScientist training run. Actual completed row count and charged balance have not yet been verified.

## Submitted description

Create a candidate instruction dataset for a six-card Indian Sign Language reply selector. Each prompt is one natural user reply in English, Kannada, or Hindi. Each completion is exactly one JSON object with keys action and phrase_id. Valid actions: show_card with one exact ID below; caption_only with null; clarify with null. Six IDs and meanings: can_i_help_you = speaker offers help to addressee; can_you_repeat_that_please = ask to repeat the immediately preceding utterance; could_you_please_talk_slower = ask addressee to speak more slowly; hi_how_are_you = greet and ask how addressee is; thank_you_so_much = express strong gratitude; what_is_your_phone_number = ask for addressee own phone number. Include balanced exact matches, natural paraphrases, clear unsupported messages, and genuinely ambiguous messages. Include contrast pairs that change speaker/addressee roles, possession, negation, named people, specific objects, conditions, or add a second request. A card is valid only when it preserves the COMPLETE meaning. For example, Could you say that again? selects repeat; Could you repeat my address? is caption_only. Kannada and Hindi should use native script, plus a few tagged code-switched examples. Keep each original idea, translation, paraphrases and near misses together as one semantic family. Produce candidates for human review, not asserted gold labels. Use fictional details, no private data.

## Required checks after generation

Download/export original rows. Check schema and JSON decisions, exact IDs, action counts, language counts, duplicates, contrast pairs, family grouping and native wording. Add the fixed catalogue definitions through `selection.render` before any final training upload. Keep independently authored development and private test families outside Adaption generation. Record the actual dataset ID, row count, credit charge and export hash after launch.
