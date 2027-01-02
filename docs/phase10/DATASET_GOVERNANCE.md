# Dataset governance

All new inputs are synthetic. tests/phase10.py defines disjoint DEV and FINAL literal sets. Development uses five rows across four images. The independent challenge uses six different rows repeated under eight renderings. The 48 opportunities do not represent 48 statistically independent measurements. The perspective case is a transformed JPEG, not a camera photograph. No patient material, outside dataset or clinical population is represented.

Before and after input hashes match across all eight cases. The separate frozen cohort uses tests/final_matrix.py and its original digest, renderer and scorer. No tuning followed the frozen evaluation. Preserve before.json, after.json, holdout.json and the Phase 6–9 records. Run python -B -m tests.phase10_verify for read-only verification. The original generation commands write named outputs. Use a new output directory for future trials.

Historical fixture collisions and font limitations remain as documented in the [Phase 6 audit](../phase6/phase6c2/BENCHMARK_AUDIT.md). No inference of clinical validity follows from synthetic data.
