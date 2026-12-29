# Recognition and layout

Tesseract English PSM 6 remains primary. PSM 7 rechecks the existing selected region. When budget permits, a PSM 4 autocontrast reading supplies additional comparison text. Comparisons never replace primary fields. The secondary text limit is 2400 characters. The original 100-word positional cap, 155000-byte detail allowance and 512 KiB wire cap still apply.

Vertical centers and word height group tokens. Horizontal header starts anchor fields. Repeated name anchors split parallel panels. A repeated header ends a previous block. Nonempty name fragments can join a later line with an ambiguity marker. Unknown cells and missing values are never inferred from reference intervals. Headerless text still relies on heuristics and always needs review. Supported vocabulary now includes British spellings, mEq/L, µIU/mL and ×10⁶/µL.

Retain Tesseract. The [isolated comparison](../phase6c2/ENGINE_COMPARISON.md), [dependency review](../phase6c2/DEPENDENCIES.md), [measurements](../phase6c2/PERFORMANCE.md) and [decision](../phase6c2/ENGINE_SELECTION.md) show no demonstrated improvement in combined scan units and complete rows from RapidOCR. No new dependency proposed. No RapidOCR integration, downloads or new engine trials.
