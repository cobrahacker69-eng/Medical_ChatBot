# Release limitations

- [Measured extraction errors](OCR_EVALUATION.md) include signed numbers, exponents, micro prefixes, symbols, missing cells and incorrect associations. Dense, wrapped, perspective-distorted, mixed orientation or unfamiliar layouts can omit, split or misplace rows. A warning does not establish what the original said. Keep manual entry and original inspection.
- Synthetic English fixtures do not establish clinical accuracy. No personalized explanations, abnormality judgments, diagnoses, treatment, inferred ranges, unit conversion or automatic interpretation.
- Education uses predefined questions and a small alias list. It cannot answer arbitrary document questions. No report-aware free-text model. Health chat remains separate. Education was checked against public MedlinePlus pages, without independent clinical sign-off.
- Session-only charts exclude inequality, scientific notation, qualitative, unitless and long numeric values. Report IDs are abbreviated on screen. Enter dates explicitly. A plot cannot establish clinical comparability. No durable history.
- See [security](SECURITY_AND_PRIVACY.md) for upstream TLS, worker isolation, dependency review and concurrent snapshot limitations. No new hosted login or OTP round trip. No independent accessibility certification, physical-device test, high-load benchmark or complete per-control audit.
