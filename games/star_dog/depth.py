"""Optional native z-buffer for the arcade's 32-bit pygame surfaces."""
from array import array
import ctypes as ct
import hashlib
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import warnings


def build(src, target):
    if os.name == "nt":
        # Locate the x64 desktop tools even outside a developer prompt.
        roots = [Path(os.environ[key]) for key in ("ProgramFiles", "ProgramFiles(x86)")]
        cl = max(p for root in roots for p in root.glob(
            "Microsoft Visual Studio/*/*/VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe"))
        sdk = max((roots[1]/"Windows Kits/10/Lib").glob("10.*"))
        libs = [cl.parents[3]/"lib/x64", sdk/"ucrt/x64", sdk/"um/x64"]
        cmd = [str(cl), "/nologo", "/O2", "/LD", "/MT", str(src), "/link",
               "/OUT:"+str(target), *("/LIBPATH:"+str(p) for p in libs)]
    else:
        cmd = ["cc", "-O3", "-shared", "-fPIC", str(src), "-o", str(target)]
    subprocess.run(cmd, cwd=target.parent, check=True, capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def load():
    src = Path(__file__).resolve().with_name("raster.c")
    cache = src.parent/"__pycache__"
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    name = f"raster-{platform.machine()}-{digest}" + (".dll" if os.name=="nt" else ".so")
    lib = cache/name
    if not lib.exists():
        cache.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            build(src, Path(tmp)/name)
            os.replace(Path(tmp)/name, lib)
    fn = ct.CDLL(str(lib)).raster
    fn.argtypes = [ct.c_void_p, ct.c_int, ct.c_int, ct.c_int, ct.c_void_p, ct.c_void_p, ct.c_int]
    fn.restype = None
    return fn


try:
    raster = load()
except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
    warnings.warn(f"Using polygon fallback (depth renderer unavailable: {exc})")
    raster = None


def paint(surf, faces):
    w,h = surf.get_size()
    if not w or not h:
        return
    depth = (ct.c_float * (w*h))()
    batch = []

    def flush():
        if batch:
            data = array("f", batch)
            # Release the surface lock before deferred sprites and blits.
            pixels = ct.c_char.from_buffer(surf.get_buffer())
            raster(ct.addressof(pixels), surf.get_pitch()//4, w,h,depth,*data.buffer_info())
            del batch[:]

    for _,screen,color in faces:
        if screen is None:
            flush()
            color()
        else:
            batch += (len(screen), color[0], color[1], color[2])
            for vertex in screen:
                batch += vertex
    flush()
