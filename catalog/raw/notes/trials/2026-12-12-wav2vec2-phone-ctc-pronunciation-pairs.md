---
title: "Trial: two phone-CTC models scoring confusable word pairs for a learner's sounds lesson"
source: session
type: notes
authors: ["kit owner", "Claude Code"]
source_date: 2026-12-12
ingested: 2026-12-12
repo: facebook/wav2vec2-xlsr-53-espeak-cv-ft
part: "pytorch_model.bin (xlsr-53-espeak); model.safetensors (cmubye); espeak-ng 1.52.0 for target phones"
version: "2c73378"
status: in use
tags: [catalog, trial, use-record, kind-model, pronunciation, phone-recognition, ctc, wav2vec2, espeak-ng, language-learning]
summary: "Sandbox trial on 2026-12-12, Apple M4 Mac mini 16 GB, macOS 27.2: two Hugging Face phone-CTC models (facebook/wav2vec2-xlsr-53-espeak-cv-ft at 2c73378, Pransfrance/cmubye-phoneme-encoder at 454fa24), with target phones from espeak-ng 1.52.0, scored which of two confusable words a speaker said. xlsr-53-espeak: 87 of 100 synthetic clips right, 7 of 9 and 9 of 11 on one learner's lines; cmubye: 81 of 100, 6 of 9, 9 of 11. xlsr-53-espeak taken into use for a tutor's sounds lesson; cmubye tried, not taken."
sensitivity: internal
id: "notes:5836b467b292"
derived_by: "model"
---

# Trial: phone-CTC models scoring confusable word pairs

- **Task, by kind**: scoring, on the device, how a language learner says known confusable word pairs (minimal pairs such as code/coat, word/world, stuck/stock), for the sounds lesson of a personal speaking tutor.
- **Kind of record**: sandbox trial; the best model was then taken into use for that lesson in its own virtual environment.
- **Machine**: Apple M4 Mac mini, 16 GB, macOS 27.2.

## Setup

- Environment: `uv` virtual environment, Python 3.12, torch 2.15.0, transformers 5.27.1, soundfile, scipy; 910 MB (torch 609 MB). Not installed on `PATH`.
- Models, downloaded on 2026-12-12 into the Hugging Face cache, both Apache-2.0:
  - `facebook/wav2vec2-xlsr-53-espeak-cv-ft`, revision `2c733782da5604684829819a5eb744c193fe9398`, `pytorch_model.bin` 1263535127 bytes, 392 espeak phone tokens (multilingual).
  - `Pransfrance/cmubye-phoneme-encoder`, revision `454fa24e22a19c86bba9e91c2b154ee34779d849`, `model.safetensors` 1261987832 bytes, 42-token US IPA set (no separate /ʌ/ vs /ə/ or /ɒ/ vs /ɑ/), tuned on speechocean762 (Mandarin-L1 learners, many children). The espeak IPA was mapped onto its set by a small table.
- Target phones: espeak-ng 1.52.0 from Homebrew (26 MB), en-us and en-gb variants, the better one taken.
- Method, own code (the papers' repositories state no licence, so nothing was copied): phone posteriors from the model; for a sentence with word X and its confusable Y, margin = CTC log-likelihood of the sentence with X minus the one with Y (torch `ctc_loss`, reduction none). A positive margin means the audio sounds like X. Verdicts: margin >= +1 clear, <= -1 sounds like Y, otherwise unclear. Scoring the pair takes under 1 ms.
- Data A: macOS `say` voices written to 16 kHz WAV files, nothing played. Carrier "Please say W again." for both words of 10 pairs (code/coat, word/world, stuck/stock, task/toss, distraction/destruction, advice/device, work/walk, hardest/hottest, feel/fill, seat/sit); 5 voices: en_US, en_GB, en_AU, en_IE and a ru_RU voice reading English (accented). 100 clips.
- Data B: 9 read sentences of one adult learner (Russian/Ukrainian first language, C1 English), microphone, 16 kHz; target word against a confusable (walk/work, work/walk, long/lung, last/lost, advice/device, meet/mitt, better/butter, will/wheel).
- Data C: 11 lines of the same learner's spontaneous speech cut from lesson recordings (48 kHz FLAC resampled to 16 kHz), including two lines a reviewer had marked as errors ("destruction" for distraction, "device" for advice).

## Result

Margin above 0 means the model agrees with the expected word.

| Model | Device | A all | A native 4 voices | A accented voice | B | C | Forward median / max (s) | Load (s) |
|---|---|---|---|---|---|---|---|---|
| xlsr-53-espeak | CPU | 87/100 | 74/80 | 13/20 | 7/9 | 9/11 | 0.094 / 2.05 (first call) | 4.5 |
| xlsr-53-espeak | MPS | same margins | | | | | 0.041 / 0.67 | 2.9 |
| cmubye | CPU | 81/100 | 68/80 | 13/20 | 6/9 | 9/11 | 0.093 / 1.49 | 3.7 |

- Native voices at threshold plus or minus 1: xlsr 68 clear-right, 4 wrong, 8 unclear (94% of clear verdicts right); cmubye 61 / 7 / 12 (90%). At plus or minus 2: xlsr 59 / 1 / 20, cmubye 49 / 6 / 25.
- cmubye missed distraction/destruction on all 5 voices (its merged vowel set).
- The learner's voice, xlsr: all 3 of the learner's "work" scored nearer "walk" (greedy phones "w oʊ …", "w oː r k"), likely a real rounded /ɜː/, matching an open item on that vowel; "destruction" was confirmed (/ʌ/ heard); a line a speech recogniser heard as "that device" scored as "advice" with a swallowed first vowel, matching the reviewer's note "weak first syllable". So 2 of the "misses" on the learner's voice are plausible true detections. The accented voice's misses (sit as seat, stuck as stock, world as word) look like real accent errors too.

## Decision

xlsr-53-espeak goes into use for the sounds lesson, in its own virtual environment, on CPU or MPS. cmubye is tried and not taken: worse on native voices and an English-only merged phone set.

## What this does not show

No human-labelled ground truth for the learner's lines; one learner; the synthetic native voices are clean speech; ten word pairs.

## Cost

No tokens, no money; downloads 2.5 GB for both models, plus espeak-ng 26 MB.
