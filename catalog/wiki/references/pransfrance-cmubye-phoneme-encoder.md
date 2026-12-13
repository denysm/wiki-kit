---
title: "Pransfrance/cmubye-phoneme-encoder"
category: reference
kind: model
areas: [learning-languages]
url: https://huggingface.co/Pransfrance/cmubye-phoneme-encoder
version: "454fa24"
licence: Apache-2.0
desk_checked: 2026-12-12
sources:
  - raw/repos/pransfrance-cmubye-phoneme-encoder-desk-check-2026-12-12.md
  - raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md
created: 2026-12-12
updated: 2026-12-12
tags: [catalog, card, area-learning-languages, kind-model, phone-recognition, ctc, wav2vec2, pronunciation-assessment, speechocean762]
confidence: medium
volatility: hot
verified: 2026-12-12
summary: "English phone-CTC encoder fine-tuned on a Mandarin-L1 learner corpus for pronunciation assessment, 42-token IPA set, Apache-2.0. Tried for confusable word pairs: 81 of 100 synthetic clips right, behind the multilingual espeak model, and blind to distraction/destruction. Not taken."
sensitivity: internal
id: "wiki:eba20245b534"
derived_by: "model"
cites: ["notes:5836b467b292", "repos:729d7e584c31"]
---

# Pransfrance/cmubye-phoneme-encoder

> A Hugging Face model (kind `model`, licence Apache-2.0, revision `454fa24` read): a wav2vec2-XLS-R-300M phone-CTC encoder fine-tuned on speechocean762 for pronunciation assessment. Tried in a sandbox next to the multilingual espeak phone model; not taken.

## Tasks it serves

| Task | Part | Area |
|------|------|------|
| Score how a learner says confusable word pairs, on the device | `model.safetensors` | learning-languages |
| Get frame phone posteriors tuned to what annotators heard in learner English | `model.safetensors` | learning-languages |
| Not this: tell vowels the merged 42-token set cannot separate (distraction/destruction was missed on all 5 voices) | `model.safetensors` | learning-languages |

## Run it here

- **No clone.** Card and metadata through the URLs in the desk check, at revision `454fa24`.
- **To try it**: `AutoModelForCTC` and `AutoProcessor` from `transformers`, in a throwaway environment. The card says scoring lives in a separate project; the trial used own scoring code instead.
- **Sends outward**: only the one-time download.
- **Do not install**: torch or transformers in the kit's Python; real installation waits for the user's yes.

## What's inside

| Part | What it does | Status | Needs | Check when |
|------|--------------|--------|-------|------------|
| `model.safetensors` | The only checkpoint, 1261987832 bytes: frame phone posteriors over a 42-token US IPA set. | tried | A venv with torch and transformers; 1261987832 bytes; CPU | The real task that would move it to `in use`: a lesson for a Mandarin-L1 or child learner, where its training data fits. |

## Tried

| Date | Task (by kind) | Part | Result | Cost | Record |
|------|----------------|------|--------|------|--------|
| 2026-12-12 | Score confusable word pairs for a learner's sounds lesson: 100 synthetic clips, 9 read and 11 spontaneous lines of one learner | `model.safetensors` | 81/100 synthetic right (68/80 native voices, 13/20 accented voice); 6/9 and 9/11 on the learner; median 0.093 s on CPU; not taken. | No cost; 1261987832-byte download | [trial record](../../raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md) |

## Verdict

Worse than the multilingual espeak model on native voices (90% of clear verdicts right against 94%) and unable to separate vowels its merged set joins; its card says it was fitted to Mandarin-L1 learners, many of them children. Revisit for that kind of learner, or on a new revision.

## See Also

- [[area-learning-languages|Learning languages]] ([Learning languages](../topics/area-learning-languages.md)): area page
- [[facebook-wav2vec2-xlsr-53-espeak-cv-ft|facebook/wav2vec2-xlsr-53-espeak-cv-ft]] (../references/facebook-wav2vec2-xlsr-53-espeak-cv-ft.md): the model taken

## Sources

- [Desk check: Pransfrance/cmubye-phoneme-encoder revision 454fa24](../../raw/repos/pransfrance-cmubye-phoneme-encoder-desk-check-2026-12-12.md): card, licence, files.
- [Trial: phone-CTC models scoring confusable word pairs](../../raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md): data, results, decision.
