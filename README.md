# human-eval-harness

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![No API Key](https://img.shields.io/badge/No_API_Key-required-brightgreen?style=flat)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=flat)

Side-by-side human evaluation of LLM outputs with inter-rater metrics. Presents two model responses to the same question, collects quality scores and preferences, and computes aggregate statistics including Cohen's kappa.

**No API key required** — this project runs entirely offline.

---

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python main.py                  # score all 5 response pairs interactively
python main.py --report         # view summary from saved scores
python main.py --response R003  # score one specific response
```

---

## How it works

```mermaid
flowchart TD
    A([python main.py]) --> B[Load responses.json]
    B --> C[Load scores.json]
    C --> D{report flag?}
    D -->|yes| R[Show report]
    D -->|no| E{response flag?}
    E -->|yes| F[Filter to single response]
    E -->|no| G[All responses]
    F & G --> H[Next response]
    H --> I{Already scored?}
    I -->|yes, no rescore| J[Skip]
    I -->|no, or rescore| K[Display question + Model A and B]
    K --> L[Collect quality A/B, preference, notes]
    L --> M[Save to scores.json]
    M --> N{More responses?}
    J --> N
    N -->|yes| H
    N -->|no| R
    R([Show aggregate stats and Cohen's kappa])
```

1. Loads `data/responses.json` — pairs of Model A vs Model B answers
2. Presents each pair side-by-side in the terminal
3. Prompts the human evaluator for:
   - Quality score A (1–5)
   - Quality score B (1–5)
   - Preference (A / B / TIE)
   - Optional notes
4. Saves scores to `data/scores.json` after each item
5. Computes and displays aggregate stats + Cohen's kappa

---

## Project structure

```
data/
  responses.json      5 prompt engineering Q&A pairs (Model A vs Model B)
  scores.json         persisted human scores (created on first run)

metrics.py            Cohen's kappa, preference stats, average scores
main.py               interactive CLI scorer + report display
```

---

## Adding your own responses

Edit `data/responses.json`. Each item needs:
```json
{
  "id": "R006",
  "question": "Your question here",
  "model_a": "First model's response",
  "model_b": "Second model's response"
}
```

---

## Metrics

| Metric | Meaning |
|---|---|
| Win rate A/B | Fraction of items where each model was preferred |
| Avg quality A/B | Mean quality score (1–5) per model |
| Cohen's κ | Agreement between quality scores for A vs B — measures how consistently one model outscores the other |

**Kappa interpretation:** <0.20 Slight · 0.20–0.40 Fair · 0.40–0.60 Moderate · 0.60–0.80 Substantial · >0.80 Almost perfect

### Why Cohen's kappa?

Cohen's kappa measures agreement between the two quality score distributions — it tells you how consistently Model A outscores (or underscores) Model B across all items, beyond what you'd expect by chance.

In plain terms: *"Is the quality gap between the two models consistent, or random?"* A high kappa means one model reliably scores higher; a low kappa means the scores are noisy and the preference votes matter more than the quality scores.

---

## Where this fits in a real pipeline

In a real evaluation setup, the full pipeline looks like this:

```
Questions → LLM A + LLM B → responses.json → [this harness] → scores.json → metrics
```

This project covers the **last two steps**. The first step — calling the models via API and saving their outputs — is intentionally left out so the harness runs offline with no API key. `data/responses.json` stands in for that step: it contains pre-captured model outputs that a human evaluator can score.

---

## Why this matters

Human evaluation is the ground truth for LLM quality. This harness demonstrates:
- Structured evaluation methodology (not just "which looks better")
- Quantitative agreement measurement (Cohen's kappa)
- Reproducible scoring with persisted results
- Separation of data, scoring logic, and metrics
