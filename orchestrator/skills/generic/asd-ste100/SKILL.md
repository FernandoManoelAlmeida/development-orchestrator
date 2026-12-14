---
name: asd-ste100
description: >-
  Clear language inspired by ASD-STE100 (~80% of the way) when creating or
  editing prose in project files. Use when generating, condensing, or reviewing
  docs, rules, or notes; when they ask for STE, controlled language, technical
  prose, or manual-style clarity. Chat replies: caveman skill.
---

# ASD-STE100 (~80%)

This skill produces texts that follow ASD-STE100 about 80% of the way.

## 80% goal

Imitate: short sentences; one idea per sentence; active voice; one term per concept; instructions in the imperative; concrete instead of vague abstract.

Leave out: the official Approved Dictionary; Issue-by-Issue audit; a claim of certified conformity.

Working language: `template` in `setting/language.json` for hub files; `repos[id]` for files of that child repo. Default: `en-US`. Adapted STE principles, not certified English.

## When to apply

Create or edit prose in files of the current project (docs, rules, READMEs, notes).

Full application: docs, rules, READMEs.

Light application: narrative or fiction prose — keep clarity and stable terms; do not force technical-manual rhythm on dialogue or literary description.

Do not use for user-facing chat replies — follow `caveman` there (hub default).

## Checklist

- One idea per sentence.
- Short sentences.
- Active voice.
- One term = one concept (do not vary the name of the same object only for style).
- Avoid ornamental synonyms.
- Instructions in the imperative (“Open”, “Copy”, “Run”).
- Avoid nominalizations and detours (“the realization of” → “do”).
- Prefer concrete over vague abstract.

## File mode

| Where | Notes |
|-------|--------|
| Markdown / project docs | Checklist above; combine with the style skills below |

## Exceptions

- Narrative / fiction: light application (see above).
- Hand-edited author prose: ask before rewriting.

## Relation to other skills

| Skill | Role |
|-------|------|
| `asd-ste100` | Structure and controlled lexicon (~80% STE) in files |
| `caveman` | Default short chat voice |
| `ultracave` / `megacave` | Opt-in chat modes |
| `no-ai-slop` | Human voice / slop |
