# Isolated evaluation scope

Baseline 4f8f1d4e0ff5ec50865eb7a2bceeb812e62f84e5. Keep the working English Tesseract 5.5.6 reader. Evaluate only RapidOCR 3.10.1 with ONNX Runtime 1.32.0 CPU and the shipped PP-OCRv6 small detector and recognizer plus the shipped text orientation model. RapidOCR supports model boxes and recognition scores. These may describe whole lines. No inferred cells or engine confidence equivalence.

PaddleOCR 3.8.0 with PaddlePaddle 3.3.1 offers optional structure pipelines. The reviewed Windows PyPI runtime wheels included 3.13 but lacked a matching CPython 3.14 wheel. Larger runtime and alternate Python environment were outside approval. EasyOCR and GPU frameworks were excluded. No hybrid or application replacement is authorized.

Sources include [RapidOCR release](https://pypi.org/project/rapidocr/3.10.1/), [model licenses](https://github.com/RapidAI/RapidOCR/blob/v3.10.1/python/MODEL_LICENSES.md), [ONNX Runtime](https://pypi.org/project/onnxruntime/1.32.0/), [PaddleOCR](https://pypi.org/project/paddleocr/3.8.0/) and [PaddlePaddle](https://pypi.org/project/paddlepaddle/3.3.1/).
