---
title: "Desk check: espeak-ng/espeak-ng 1.52.0"
source: https://github.com/espeak-ng/espeak-ng
type: repos
authors: ["eSpeak NG contributors"]
source_date: 2026-12-10
ingested: 2026-12-12
url: https://github.com/espeak-ng/espeak-ng
kind: cli
version: "1.52.0"
licence: GPL-3.0-or-later
tags: [catalog, desk-check, kind-cli, phonemizer, text-to-speech, ipa, espeak-ng]
summary: "espeak-ng 1.52.0 read from the Homebrew formula, the installed command and the GitHub API on 2026-12-12: an open source speech synthesizer for more than a hundred languages and accents whose -q --ipa options print the phones of a text; GPL-3.0-or-later per Homebrew, 26.1MB installed."
sensitivity: internal
id: "repos:1afbea0502c3"
derived_by: "model"
---

# Desk check: espeak-ng/espeak-ng 1.52.0

Read on 2026-12-12 from `brew info espeak-ng`, `espeak-ng --version`, `espeak-ng --help`, a run of the command, and `gh api` on the repository.

## Repository facts

- Repository https://github.com/espeak-ng/espeak-ng: "eSpeak NG is an open source speech synthesizer that supports more than hundred languages and accents." Last push 2026-12-10T13:33:04Z; latest release `1.52.0`, published 2024-12-12T13:47:27Z. GitHub detects the licence as `GPL-3.0`.
- Homebrew: stable 1.52.0 (bottled), "License: GPL-3.0-or-later", installed 538 files, 26.1MB, one dependency (`pcaudiolib`); conflicts with `espeak`.
- `espeak-ng --version`: "eSpeak NG text-to-speech: 1.52.0".

## How to run here

- **Command**: `espeak-ng -q --ipa -v en-us "code coat"` printed `kˈoʊd kˈoʊt`; `-v en-gb "work walk"` printed `wˈɜːk wˈɔːk`. `-q`: "Quiet, don't produce any speech"; `--ipa`: "Write phonemes to stdout using International Phonetic Alphabet"; `-v <voice name>`: "Use voice file of this name from espeak-ng-data/voices".
- **Outbound calls**: none seen; the command works from local data.
- **Install steps to avoid**: none to add; a phonemizer package for a language runtime is a separate install and waits for the user's yes.

## Parts (commands)

- `espeak-ng`: the one command; speaks text, or with `-q --ipa` prints the IPA phones of the text.
