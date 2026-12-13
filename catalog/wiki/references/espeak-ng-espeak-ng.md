---
title: "espeak-ng/espeak-ng"
category: reference
kind: cli
areas: [learning-languages]
repo: espeak-ng/espeak-ng
version: "1.52.0"
licence: GPL-3.0-or-later
desk_checked: 2026-12-12
sources:
  - raw/repos/espeak-ng-espeak-ng-desk-check-2026-12-12.md
  - raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md
created: 2026-12-12
updated: 2026-12-12
tags: [catalog, card, area-learning-languages, kind-cli, phonemizer, ipa, text-to-speech]
confidence: medium
volatility: warm
verified: 2026-12-12
summary: "Open source speech synthesizer for more than a hundred languages and accents; its --ipa option prints the phones of a text. In use to get the target phones of a sentence for pronunciation scoring, with the en-us and en-gb variants; GPL-3.0-or-later, 26.1MB installed."
sensitivity: internal
id: "wiki:2646fdb855d4"
derived_by: "model"
cites: ["notes:5836b467b292", "repos:1afbea0502c3"]
---

# espeak-ng/espeak-ng

> A command-line speech synthesizer (kind `cli`, licence GPL-3.0-or-later, version `1.52.0` read from the Homebrew formula): used here only for its phone output, to say which phones a sentence should have.

## Tasks it serves

| Task | Part | Area |
|------|------|------|
| Get the target phones of a sentence in a language or accent, to score a learner against | `espeak-ng` | learning-languages |
| Print IPA for a word pair to see where two confusable words differ | `espeak-ng` | learning-languages |

## Run it here

- **In use**: the Homebrew `espeak-ng` 1.52.0, called as a separate command with `-q --ipa -v en-us` or `-v en-gb`; the better variant was taken per sentence.
- **Sends outward**: nothing seen.
- **Do not install**: a phonemizer package for a language runtime on top of it; real installation waits for the user's yes.

## What's inside

| Part | What it does | Status | Needs | Check when |
|------|--------------|--------|-------|------------|
| `espeak-ng` | Speaks text, or with `-q --ipa` prints its phones; `-v` picks the voice file. | in use | The Homebrew package, 26.1MB installed | Re-check on a release after 1.52.0: the phone set is what the espeak-trained phone model expects. |

## Tried

| Date | Task (by kind) | Part | Result | Cost | Record |
|------|----------------|------|--------|------|--------|
| 2026-12-12 | Target phones for confusable word pairs in a learner's sounds lesson | `espeak-ng` | Gave the target phones for all pairs in the trial; en-us and en-gb variants, best taken. | No cost | [trial record](../../raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md) |

## Verdict

A small, local source of target phones; the trial used them against both phone models, and the model with the smaller phone set needed a small mapping table. Revisit on a new release.

## See Also

- [[area-learning-languages|Learning languages]] ([Learning languages](../topics/area-learning-languages.md)): area page
- [[facebook-wav2vec2-xlsr-53-espeak-cv-ft|facebook/wav2vec2-xlsr-53-espeak-cv-ft]] (../references/facebook-wav2vec2-xlsr-53-espeak-cv-ft.md): the phone model scored against these phones

## Sources

- [Desk check: espeak-ng/espeak-ng 1.52.0](../../raw/repos/espeak-ng-espeak-ng-desk-check-2026-12-12.md): version, licence, options.
- [Trial: phone-CTC models scoring confusable word pairs](../../raw/notes/trials/2026-12-12-wav2vec2-phone-ctc-pronunciation-pairs.md): use in the trial.
