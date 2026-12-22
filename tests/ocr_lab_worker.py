"""Disposable worker for generated grayscale pages only. Isolated flags required."""
import sys
import time
import json
from pathlib import Path


def send(**values):
    print("LAB "+json.dumps(values,ensure_ascii=True),flush=True)


def offline(event,args):
    if event.startswith(("socket.","subprocess.","os.spawn","os.system")):
        raise PermissionError("offline")


def main():
    if sys.stdin.buffer.read(1)!=b"L" or not sys.flags.isolated or not sys.flags.no_site:
        return 2
    sys.addaudithook(offline)
    import socket
    try:
        socket.socket()
    except PermissionError:
        send(socket_blocked=True)
    else:
        return 3
    root=Path(__file__).resolve().parents[1]
    engine=sys.argv[1]
    start=time.perf_counter()
    if engine=="rapid":
        site=root/".venv/phase6c2-eval/Lib/site-packages"
        sys.path.append(str(site))
        send(stage="imports")
        import numpy as np
        import onnxruntime as ort
        import cv2
        cv2.setNumThreads(1)
        send(stage="native_imports")
        models=site/"rapidocr/models"
        params={"Global.log_level":"error","EngineConfig.onnxruntime.intra_op_num_threads":1,
                "EngineConfig.onnxruntime.inter_op_num_threads":1,
                "EngineConfig.onnxruntime.enable_cpu_mem_arena":False,
                "Det.limit_type":"max","Det.limit_side_len":512,
                "Rec.rec_batch_num":1,"Cls.cls_batch_num":1}
        for section,name in zip(("Det","Rec","Cls"),("PP-OCRv6_det_small","PP-OCRv6_rec_small",
                                                    "ch_ppocr_mobile_v2.0_cls_mobile")):
            path=models/(name+".onnx")
            if not path.is_file():
                return 4
            params[section+".model_path"]=str(path)
        session=ort.InferenceSession
        providers=[]
        def local_session(*args,**kwargs):
            kwargs["providers"]=["CPUExecutionProvider"]
            opts=kwargs["sess_options"]
            opts.enable_mem_pattern=False
            opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
            obj=session(*args,**kwargs)
            if obj.get_providers()!=["CPUExecutionProvider"]:
                raise RuntimeError()
            providers.append("CPU")
            send(sessions=len(providers))
            return obj
        ort.InferenceSession=local_session
        from rapidocr import RapidOCR
        from rapidocr.utils.download_file import DownloadFile
        def denied(*args,**kwargs):
            raise PermissionError("offline")
        DownloadFile.run=staticmethod(denied)
        send(stage="loading")
        model_start=time.perf_counter()
        ocr=RapidOCR(params=params)
        # This release initializes each model lazily. Measure initialization
        # separately and verify providers before passing any document pixels.
        ocr._load_det_model()
        ocr._load_cls_model()
        ocr._load_rec_model()
        if len(providers)!=3:
            return 5
        send(model_ms=round((time.perf_counter()-model_start)*1000,2))
    elif engine=="tesseract":
        sys.path.extend([str(root),str(root/".venv/Lib/site-packages")])
        from medical_reports.ocr import English
        from PIL import Image
        ocr=English()
    else:
        return 6
    send(stage="initialized",init_ms=round((time.perf_counter()-start)*1000,2))
    result=[]
    while header:=sys.stdin.buffer.read(4):
        w=int.from_bytes(header[:2],"big")
        h=int.from_bytes(header[2:],"big")
        if not (0<w<=2600 and 0<h<=2600 and len(result)<10):
            return 7
        data=sys.stdin.buffer.read(w*h)
        if len(data)!=w*h:
            return 8
        then=time.perf_counter()
        if engine=="rapid":
            gray=np.frombuffer(data,dtype=np.uint8).reshape((h,w))
            output=ocr(cv2.cvtColor(gray,cv2.COLOR_GRAY2BGR))
            parts=list(output.txts or ())
            text="\n".join(parts)
            boxes=[] if output.boxes is None else output.boxes.tolist()
            scores=[] if output.scores is None else [float(v) for v in output.scores]
        else:
            with Image.frombytes("L",(w,h),data) as im:
                text,_=ocr.recognize(im)
            parts=[item[-1] for item in ocr.words]
            boxes=[[[x,y],[x+a,y],[x+a,y+b],[x,y+b]] for x,y,a,b in (v[4:8] for v in ocr.words)]
            scores=[item[-2] for item in ocr.words]
        result.append([text,parts,boxes,scores,round((time.perf_counter()-then)*1000,2)])
        send(stage="recognized",pages=len(result))
        del data
    if engine=="tesseract":
        ocr.close()
    send(rows=result)
    return 0


if __name__=="__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        send(failure=type(exc).__name__)
        sys.exit(9)
