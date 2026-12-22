# Frozen synthetic measurements

## RapidOCR CPU compared on identical pixels

Raw and positional counts use the same conventions as Tesseract below. Each engine received identical prepared bytes, one page at a time. The inputs were fixed before scoring. The first scoring pass recorded Tesseract alone. The subsequent paired run replaced only those preliminary Phase 6C.2 files with both engines' results. A proposed batching edit failed to decode the script and was never applied. All paired measurements use single-page workers.

|Measure|[Image](fresh_image.json)|[Scan including mixed](fresh_scan.json)|
|---|---|---|
|Numbers|132, 128 / 144|128, 101 / 144|
|Decimals|105, 103 / 111|104, 85 / 111|
|Negative values|26, 26 / 26|26, 22 / 26|
|Negative sign in position|26/26|22/26|
|Comparisons|26, 25 / 26|25, 21 / 26|
|Comparator in position|25/26|21/26|
|Scientific notation|25, 25 / 25|25, 17 / 25|
|Units|66, 64 / 138|51, 37 / 138|
|Micro units|0, 0 / 36|0, 0 / 36|
|Superscript units|6, 6 / 23|6, 5 / 23|
|Ranges|137, 132 / 137|131, 95 / 137|
|Aligned labels|140/144|111/144|
|Whole rows|63/144|40/144|
|Missing or unaligned|13/419|109/419|
|Wrong present|82/419|77/419|
|Character edits|1870/4980|2108/4980|
|Word edits|88/563|138/563|

The engines differed in whitespace-split text on 45/48 images and 47/48 scans. Digit-containing token sequences differed on 38/48 images and 41/48 scans. These include differences in ordering and punctuation. Agreement did not grant acceptance. No automatic interpretation pathway was added.

RapidOCR historical position scores for images were 119/136 numeric, 69/136 units, and for scans 25/46 numeric, 13/44 units. On [original images](legacy_images.json) RapidOCR preserved 84/84 numbers including the small-print negative and 12/24 units against Tesseract 83/84 and 12/24. On the [original scan](legacy_scan.json) both achieved 14/14 numbers and 2/4 units. On the corrected Arial page RapidOCR preserved 14/14 numbers and 3/4 units.

[Direct PDF](direct.json) preserved all 129 numbers, 98 decimals, 21 negatives, 26 comparisons, 123 units, 124 ranges and 129 rows in 43 representable reports. Zero edits in 4452 characters and 505 words. Five references with superscript nine were outside the direct encoder. See [scope and scoring](BENCHMARK_AUDIT.md).

## Tesseract primary pass

These counts use fresh images and rendered PDF views of the same 48 distinct texts. Each field shows raw exact hits, then hits in position, over the same denominator. A symbol alone is counted separately. No review outcome contributes to accuracy.

|Measure|[Image](fresh_image.json)|[Scan including mixed](fresh_scan.json)|
|---|---|---|
|Numbers|131, 117 / 144|124, 92 / 144|
|Decimals|99, 89 / 111|93, 74 / 111|
|Negative values|19, 14 / 26|17, 13 / 26|
|Negative sign in position|15/26|15/26|
|Comparisons|25, 23 / 26|24, 18 / 26|
|Comparator in position|23/26|20/26|
|Scientific notation|24, 23 / 25|21, 17 / 25|
|Units|69, 60 / 138|69, 50 / 138|
|Micro units|0, 0 / 36|0, 0 / 36|
|Superscript units|0, 0 / 23|0, 0 / 23|
|Ranges|130, 116 / 137|126, 93 / 137|
|Aligned labels|127/144|103/144|
|Whole rows|60/144|49/144|
|Missing or unaligned|49/419|118/419|
|Wrong present|77/419|66/419|
|Character edits|1512/4980|1673/4980|
|Word edits|106/563|138/563|

Historical [images](historical_image.json) 98/136 numeric and 54/136 unit positional hits, [scans](historical_scan.json) 24/46 and 15/44 under the new metrics. [Corrected glyph sample](corrected.json) Tesseract 13/14 numbers and 2/4 units. Better glyph coverage alone did not resolve recognition. The old score files remain unchanged. Review remains mandatory even for exact-looking or direct results.
