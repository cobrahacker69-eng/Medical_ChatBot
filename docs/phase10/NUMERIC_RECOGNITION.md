# Numeric boundaries

Retain original signs, operators, decimal text and significant zeros. Decode grouped thousands only with complete three-digit groups followed by an explicit fractional dot. A lone comma stays ambiguous. Decimal arithmetic supports explicit caret or raised powers after the multiplication sign, with bounded exponent length. Reject stacked exponent conventions.

Capture plus/minus and paired results as a single literal for review. They cannot become a single confirmed scalar. No medical range or expected value participates in recognition. A split signed or dotted literal needs the exact compact crop reading, proximity and confidence checks. Separate digit runs are never glued together. See tests/test_phase10.py.
