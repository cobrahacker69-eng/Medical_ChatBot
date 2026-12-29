# Four-way detection

Probe bounded grayscale copies at 0, 90, 180 and 270 degrees counterclockwise. Probe long edge up to 960 pixels, or under 1400 after small-image doubling. Score distinct header vocabulary on one line, horizontal spread of header tokens and recognition quality. Require at least three anchors, spread above 22 percent, two more hits than the runner-up and mean recognition score at least 35. No numeric magnitudes or statistical expectations enter the choice. The recognizer supplies text and positions, not a separate trained orientation model.

If evidence is insufficient retain original orientation for raw review and omit OCR candidates. Headerless pages, non-English reports, dense borders and fragmented tables may be withheld. Four probes add cost. Only the chosen page gets full-size primary recognition. Manual rotation is for inspection only.

Across both splits the detector selected 40 correct cardinal rotations. It withheld all four contradictory pages and four grids. Four additional clipped pages had a correct orientation but no structured output. No known wrong rotation passed. This small challenge set cannot establish 99% reliability outside the tested examples.
