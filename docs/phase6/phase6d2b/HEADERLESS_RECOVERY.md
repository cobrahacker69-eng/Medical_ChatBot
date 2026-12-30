# Headerless recognition

The existing labelled orientation score is evaluated first. A failed header decision can only fall back when header evidence is weak. The alternative requires at least three ordered text bands, aligned starts, result tokens following the name, support on at least three quarters of detected lines, two or more recognized assay labels, a minimum engine score, no competing assay hits in other rotations and exactly one viable direction. Truncated 100-token probes do not qualify. No expected clinical values enter the decision.

A second spatial pass infers column starts only with several widely separated, aligned rows. Compact rows retain literal token ranges and must map back to the observed tokens. Unsupported rows can be omitted. The existing clipping gate remains active. Contradictory orientation requires manual comparison or a better upload. Bordered reports remain difficult.

[Before](audit.json) zero of 18 available. [After](audit_after.json) 18/18 displayed, 10/18 complete. No wrong rotation displayed on the three rotated headerless holdout pages, and all three conflicting-direction controls withheld. These are limited examples. No guarantee for arbitrary layouts or languages. Earlier 6D.2A release notes still describe that checkpoint accurately.
