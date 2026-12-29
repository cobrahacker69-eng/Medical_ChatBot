# Phase 6D.1 · Local OCR verification

Baseline d8c13895f48bf08edfb2a1f5ebb16bce36b9e74b. Accuracy gate failed. Synthetic transcription only. [Reports](http://127.0.0.1:5000/reports) → upload fictional report → extract → view text → Lab results → generate. Use Show unresolved, inspect the evidence, compare your original, correct and review individually or reject. No clinical interpretation.

[Audit](AUDIT.md) · [Design](ARCHITECTURE.md) · [Processing](OCR_PIPELINE.md) · [Preprocessing](PREPROCESSING.md) · [Review](CONFIDENCE_AND_REVIEW.md) · [Results](EVALUATION.md) · [Security](SECURITY.md) · [Timing](PERFORMANCE.md) · [Limitations](LIMITATIONS.md) · [Progress](PROGRESS.md) · [Screenshots](screens/)

Using the existing Windows project interpreter from the repository root, run python -B -m tests.ocr_matrix dev fresh-dev and python -B -m tests.ocr_matrix holdout fresh-holdout. The second run replays exposed data. Use a fresh split for future blind evaluation. tests.advanced_replay accepts legacy, medical, reader, live or pg. Browser runs need the existing Chromium installation. Live needs the account server. The medical runner refuses to overwrite safety0.json. Preserve collected evidence in a separate folder before reruns.
