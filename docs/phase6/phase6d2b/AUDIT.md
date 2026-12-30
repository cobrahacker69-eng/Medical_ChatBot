# Failure inventory before refinement

Phase 6D.2A at 64061d0145aa5a55c038b2c636f0446e9d39c16f. [Full positional replay](audit.json) includes actual and expected fields from all 24 old holdout pages followed by all six historical headerless pages. Four value failures, 45 unit misses and five association metric failures were reproduced. IDs and rows below are one-based for rows only.

- Skewed 28/6 and 40/6 turned the minus prefix into a tilde. Shadowed 42/3 dropped it. Projective 29/6 lost the decimal in 47.41. 40/1 changed HbA1c to HbAtc. The five association score misses are these five literal mismatches. No evidence that all five are column swaps.
- Units lost micro symbols, denominator case and superscripts. Multiplication signs became stars, letters or punctuation, token splits produced merged or missing characters. The error is present before normalization. Small-print 43 loses slashes and characters even in ordinary units. A vocabulary alone cannot restore lost glyphs.
- The historical header gate rejected 18/18 rows, including the qualitative panel. The old inverted-page case 50 in [6D.1](../phase6d1/holdout.json) turned Detected into 86 and <6.51 into 8. The 6D.2A replays already reproduced these prior failures ([audit](../phase6d2a/AUDIT.md)). Avoid relaxing a weak header score. Use a separate directional test with competing evidence.
- Phase 6D.1 low resolution, headerless merged Notdetected, 1O.5 becoming 10.5, and prior misplaced comparison symbols are distinct from medical interpretation. Preserve literal text and show conflict rather than repairing values.

Frozen new data and [development baseline](before.json) generated before changes. Old benchmark expectations unchanged.
