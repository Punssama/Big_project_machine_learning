---
Title: Bài tập lớn cuối kì môn học máy
Type: Big project
tags:
  - machine-learning
  - big-project
  - svm
  - random-forest
  - lightGBM
created: 09/12/2026
---
# Researching and Implementing Machine Learning Algorithms to Classify and Predict Git Conflicts in CI/CD Environments
--- 

# Personal Info:

### Full name: `Đặng Huy Phong`
### Student ID: `2451170937`
### Class: `66KTPM2`

---

# Pre-CI QualityGate (`git-cicd-conflict-triage`)

A lightweight machine learning gatekeeper that predicts, classifies, and routes Git merge conflicts and implicit CI/CD risks **before** triggering resource-heavy CI/CD pipelines.

## Overview

Standard Git dry-merge checks (`git merge-tree`) only detect binary, line-level textual collisions. They treat trivial import overlaps the same as complex business-logic clashes, and they often miss **semantic conflicts**—where two branches modify separate files without textual overlap, yet break compilation or tests after merging.

**Pre-CI QualityGate** sits between `git push` and your main CI/CD runner. Using fast metadata extraction and a modality-split ensemble (**SVM + Random Forest + LightGBM**), it diagnoses Pull Request risk in seconds to cut wasted build minutes and reduce senior developer review fatigue.

## Pipeline Workflow

1. **Trigger:** Developer opens or updates a Pull Request (`git push`).
2. **Dry Merge & Feature Extraction:** Runs an in-memory `git merge-tree` check and extracts tabular branch metrics (`git_metrics`) alongside code/commit text artifacts.
3. **ML Classification:** Ensemble model predicts the conflict category and confidence score.
4. **Automated Triage:**
   * **Safe PRs** proceed directly to the full CI/CD build and test pipeline.
   * **Low-risk syntax/config conflicts** are routed to an AST-validated auto-resolve bot.
   * **High-risk semantic conflicts or low-confidence predictions** pause heavy CI runners and tag `SENIOR_DEV_REVIEW`.

## Classification & Triage Matrix

| Category | Description | Default Triage Action |
| :--- | :--- | :--- |
| `CLEAN_PASS` | No textual or semantic conflict indicators detected | `AUTO_MERGE_CI` (Proceed to full CI/CD) |
| `SYNTAX_FORMAT_CONFLICT` | Collisions limited to imports, comments, or formatting | `AUTO_RESOLVE_BOT` (Auto-merge + AST syntax check) |
| `DEPENDENCY_CONFIG_CONFLICT` | Collisions isolated to build/dependency manifests (`pom.xml`, `package.json`, `.yml`, etc.) | `AI_CONFIG_AGENT` (Manifest reconciliation) |
| `LOGIC_SEMANTIC_CONFLICT` | Core logic clashes or clean textual merges with high post-merge breakage risk | `SENIOR_DEV_REVIEW` (Block heavy CI & escalate) |

## Project Structure

```text
git-cicd-conflict-triage/
├── configs/
│   └── labeling_rules.yaml        # Weak-supervision heuristic rules for dataset labeling
├── data/
│   ├── raw/                       # Mined historical merge samples (.jsonl)
│   └── repos/                     # Local Git repositories for historical merge replay
├── src/
│   ├── mining/
│   │   └── git_miner.py           # Historical merge replay & feature extractor
│   ├── models/
│   │   └── triage_router.py       # Confidence-gated router & AST-safe auto-resolve bot
│   └── schemas/
│       └── dataset_schema.py      # Pydantic v2 runtime data contracts
└── pyproject.toml                 # Package configuration & dependencies