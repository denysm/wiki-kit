---
title: "facebook/wav2vec2-xlsr-53-espeak-cv-ft"
category: reference
kind: model
areas: [learning-languages, live-speech-and-calls]
url: https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft
version: "2c73378"
licence: Apache-2.0
desk_checked: 2026-12-12
sources:
  - raw/repos/facebook-wav2vec2-xlsr-53-espeak-cv-ft-desk-check-2026-12-12.md
  - raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md
created: 2026-12-12
updated: 2026-12-12
tags: [catalog, card, area-learning-languages, area-live-speech-and-calls, kind-model, phone-recognition, ctc, wav2vec2, multilingual, pronunciation]
confidence: medium
volatility: cold
verified: 2026-12-12
summary: "Multilingual wav2vec2 phone recogniser fine-tuned on Common Voice that outputs espeak-style phonetic labels, Apache-2.0. In use to tell which of two confusable words a learner said: 87 of 100 synthetic clips and 16 of 20 lines of one learner right, 0.094 s median per forward pass on CPU."
sensitivity: internal
id: "wiki:b1387345878e"
derived_by: "model"
cites: ["notes:5836b467b292", "repos:5202afe1b786"]
---

# facebook/wav2vec2-xlsr-53-espeak-cv-ft

> A Hugging Face model (kind `model`, licence Apache-2.0, revision `2c73378` read): a wav2vec2 XLSR-53 checkpoint fine-tuned to recognise phonetic labels in multiple languages. In use for a tutor's sounds lesson, as the phone-posterior source for scoring confusable word pairs.

## Tasks it serves

| Task | Part | Area |
|------|------|------|
| Score how a learner says confusable word pairs (code/coat, word/world, stuck/stock), on the device | `pytorch_model.bin` | learning-languages |
| Get the phones a speaker actually produced, to see which sound was swapped | `pytorch_model.bin` | learning-languages |
| Hear phones of languages other than English in a learner's speech (multilingual label set) | `pytorch_model.bin` | live-speech-and-calls |
| Not this: turn speech into words. The model outputs phonetic labels and needs a dictionary to reach words | `pytorch_model.bin` | live-speech-and-calls |

## Run it here

- **No clone.** Card and metadata through the URLs in the desk check, at revision `2c73378`.
- **In use**: `pytorch_model.bin` at `2c73378`, in a virtual environment of its own (Python 3.12, torch 2.15.0, transformers 5.27.1), on CPU or MPS. Target phones come from [[espeak-ng-espeak-ng|espeak-ng]] and the scoring is own code: the CTC log-likelihood of a sentence with one word minus the same sentence with its confusable.
- **Sends outward**: only the one-time download.
- **Do not install**: torch or transformers in the kit's Python; real installation waits for the user's yes.

## What's inside

| Part | What it does | Status | Needs | Check when |
|------|--------------|--------|-------|------------|
| `pytorch_model.bin` | The only checkpoint, 1263535127 bytes: 16 kHz speech in, a string of phonetic labels out (392 espeak phone tokens in the trial). | in use | A venv with torch and transformers; 1263535127 bytes; CPU or MPS | Re-check on a new revision, and on more learners' recordings: the trial had one learner and no human-labelled ground truth. |

## Tried

| Date | Task (by kind) | Part | Result | Cost | Record |
|------|----------------|------|--------|------|--------|
| 2026-12-12 | Score confusable word pairs for a learner's sounds lesson: 100 synthetic clips, 9 read and 11 spontaneous lines of one learner | `pytorch_model.bin` | 87/100 synthetic right (74/80 native voices, 13/20 accented voice); 7/9 and 9/11 on the learner; median 0.094 s on CPU, 0.041 s on MPS; taken into use. | No cost; 1263535127-byte download | [trial record](../../raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md) |

## Verdict

The better of two phone-CTC models tried for telling a learner's confusable words apart, fast enough to answer in under a second. Its misses on the learner matched real errors in two cases; it is a margin between two words, not a calibrated score. Revisit on a new revision or when more learners' lines are available.

## See Also

- [[area-learning-languages|Learning languages]] ([Learning languages](../topics/area-learning-languages.md)): area page
- [[area-live-speech-and-calls|Live speech and calls]] ([Live speech and calls](../topics/area-live-speech-and-calls.md)): area page
- [[pransfrance-cmubye-phoneme-encoder|Pransfrance/cmubye-phoneme-encoder]] (../references/pransfrance-cmubye-phoneme-encoder.md): the other model tried
- [[espeak-ng-espeak-ng|espeak-ng/espeak-ng]] (../references/espeak-ng-espeak-ng.md): target phones

## Sources

- [Desk check: facebook/wav2vec2-xlsr-53-espeak-cv-ft revision 2c73378](../../raw/repos/facebook-wav2vec2-xlsr-53-espeak-cv-ft-desk-check-2026-12-12.md): card, licence, files.
- [Trial: phone-CTC models scoring confusable word pairs](../../raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md): data, results, decision.
