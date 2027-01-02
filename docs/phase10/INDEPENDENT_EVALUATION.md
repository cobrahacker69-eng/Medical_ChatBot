# Independent synthetic challenge

[Original before](before.json), [original after](after.json), [derived scores](paired.json). Position-sensitive literal scoring is shared with the frozen evaluation. All reported accuracy counts below were identical before and after.

|Metric|Count|
|---|---|
|Complete across all rows|30/48 (62.50%)|
|Complete among displayed rows|30/42 (71.43%)|
|Displayed and withheld|42/48 and 6/48|
|Incorrect displayed, warnings, unflagged|12, 12, 0|
|Association, numeric, decimal position, interval|42/42 each|
|Units, micro units, exponent units|30/42, 2/14, 1/7|
|Minus and comparison operators|7/7 each|
|Automatic acceptance|0|

Native PDF 6/6. Scan, low contrast, rotated, headerless, synthetic perspective JPEG and plain image each 4/6. Severe blur withheld all six. The 12 wrong displayed rows all had unit errors. Unresolved states changed from 37 to 36 and review-required from 5 to 6. Neither is confirmation. No overall transcription improvement.

## Rotation metadata erratum

The original harness omitted the rotation angle in the descriptor passed to measure. Its default 0 made the scorer count the correct 270° correction as an error. The generator applies Image.Transpose.ROTATE_90. The rotated 525 × 1320 PNG regenerated with Calibri size 27 matched both stored SHA-256 values e9b1ff3a2d965475c047bd35538e14495f049afc8af851f36f07635ddc77ffc1. The corrected sum is 90 + 270 = 360°.

Raw records remain intact. replay.py sets the input angle in memory and scores a separate paired.json. tests/phase10_verify.py independently regenerated the image, checked raw and derived metrics and confirmed that only wrong_rotation changed, from 1 to 0 in both runs. The generator now passes 90 for future runs. No frozen expectation or row field changed.
