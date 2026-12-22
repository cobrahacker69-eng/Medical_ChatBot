"""Windows-only synthetic evaluation. No application import or shared credentials."""
import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/phase6/phase6c2"
BUDGET = 256 * 1024**2


class Basic(c.Structure):
    _fields_ = [("time", c.c_int64*2), ("flags", w.DWORD),
                ("working", c.c_size_t*2), ("active", w.DWORD),
                ("affinity", c.c_size_t), ("extra", w.DWORD*2)]


class Extended(c.Structure):
    _fields_ = [("basic", Basic), ("io", c.c_uint64*6),
                ("process", c.c_size_t), ("job", c.c_size_t),
                ("peak_process", c.c_size_t), ("peak_job", c.c_size_t)]


class Accounting(c.Structure):
    _fields_ = [("user", c.c_int64), ("kernel", c.c_int64),
                ("rest", c.c_int64*2), ("faults", w.DWORD),
                ("count", w.DWORD), ("active", w.DWORD), ("terminated", w.DWORD)]


def launch(engine, data, cancel=False):
    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = w.HANDLE
    handle = w.HANDLE(kernel.CreateJobObjectW(None, None))
    if not handle:
        raise c.WinError(c.get_last_error())
    limits = Extended()
    limits.basic.flags = 0x2000 | 0x200 | 0x100 | 8
    limits.basic.active = 1
    limits.process = limits.job = BUDGET
    env = {k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT","WINDIR"}}
    env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", OMP_THREAD_LIMIT="1",
               MKL_NUM_THREADS="1", OPENCV_FOR_THREADS_NUM="1")
    child = None
    start = time.perf_counter()
    try:
        if not kernel.SetInformationJobObject(handle,9,c.byref(limits),c.sizeof(limits)):
            raise c.WinError(c.get_last_error())
        child = subprocess.Popen([sys._base_executable, "-I", "-S", "-B",
                                  str(ROOT/"tests/ocr_lab_worker.py"),engine],
                                 stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL,env=env,
                                 creationflags=subprocess.DETACHED_PROCESS)
        if not kernel.AssignProcessToJobObject(handle,w.HANDLE(child._handle)):
            raise c.WinError(c.get_last_error())
        status = "completed"
        if cancel:
            child.stdin.write(data[:1])
            child.stdin.flush()
            time.sleep(.15)
            before=time.perf_counter()
            kernel.TerminateJobObject(handle,1)
            child.wait(timeout=3)
            return round((time.perf_counter()-before)*1000,2)
        try:
            buf,_ = child.communicate(data,timeout=max(.001,30-(time.perf_counter()-start)))
        except subprocess.TimeoutExpired:
            status="timeout"
            kernel.TerminateJobObject(handle,1)
            buf,_ = child.communicate()
        elapsed=time.perf_counter()-start
        usage=Accounting()
        for key,obj in ((9,limits),(1,usage)):
            if not kernel.QueryInformationJobObject(handle,key,c.byref(obj),c.sizeof(obj),None):
                raise c.WinError(c.get_last_error())
        # A process handle can signal before the job accounting update lands.
        cleanup=time.perf_counter()
        while usage.active and time.perf_counter()-cleanup<1:
            time.sleep(.005)
            if not kernel.QueryInformationJobObject(handle,1,c.byref(usage),c.sizeof(usage),None):
                raise c.WinError(c.get_last_error())
        lines=buf.splitlines()
        if child.returncode and status=="completed":
            status="failed"
        info=dict(status=status,exit=child.returncode,ms=round(elapsed*1000,2),
                  peak_job_bytes=limits.peak_job,peak_process_bytes=limits.peak_process,
                  cleanup_wait_ms=round((time.perf_counter()-cleanup)*1000,2),
                  processes=usage.count,active_after=usage.active,
                  cpu_percent_one_core=round((usage.user+usage.kernel)/1e5/elapsed,2))
        rows=[]
        for line in lines:
            if line.startswith(b"LAB "):
                item=json.loads(line[4:])
                if "rows" in item:
                    rows=item.pop("rows")
                info.update(item)
        return info,rows
    finally:
        if child:
            if child.poll() is None:
                child.kill()
                child.wait()
            for pipe in (child.stdin,child.stdout):
                pipe.close()
        kernel.CloseHandle(handle)
