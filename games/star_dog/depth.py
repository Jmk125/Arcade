"""Optional native z-buffer for the arcade's 32-bit pygame surfaces."""
from array import array
from itertools import repeat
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
    digest = hashlib.sha256(src.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]
    name = f"raster-{platform.machine()}-{digest}" + (".dll" if os.name=="nt" else ".so")
    lib = cache/name
    # A ready-built copy ships for Windows machines without a compiler.
    ready = src.parent/"native"/name
    if ready.exists():
        lib = ready
    if not lib.exists():
        cache.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            build(src, Path(tmp)/name)
            os.replace(Path(tmp)/name, lib)
    dll = ct.CDLL(str(lib))
    fill, make = dll.paint_list, dll.build_model
    fill.argtypes = [ct.c_void_p, ct.c_int, ct.c_int, ct.c_int, ct.c_void_p,
                     ct.c_void_p, ct.c_void_p, ct.c_int]
    fill.restype = None
    make.argtypes = [ct.c_void_p, ct.c_int, ct.c_void_p, ct.c_void_p,
                     ct.c_void_p, ct.c_void_p, ct.c_int, ct.c_void_p]
    make.restype = ct.c_int
    return fill, make


try:
    raster, model_maker = load()
except (OSError, ValueError, KeyError, AttributeError, subprocess.SubprocessError) as exc:
    warnings.warn(f"Using polygon fallback (depth renderer unavailable: {exc})")
    raster = model_maker = None

# A face list entry whose polygon is already in the scene's buffer.
BUILT = object()
MOST_CORNERS = 60
VIEW = (ct.c_double * 31)()
_room = []


def room(floats, faces):
    """Scratch space for one model's polygons, grown as needed and reused."""
    if not _room or len(_room[0]) < floats or len(_room[1]) < faces:
        floats, faces = max(floats*2, 65536), max(faces*2, 4096)
        _room[:] = (ct.c_float*floats)(), (ct.c_double*faces)(), (ct.c_int*faces)(), ct.c_int()
    return _room


def build_model(packed, faces, floats, arena):
    """Light and project a packed model with the view in VIEW; return its face list entries."""
    out, depths, starts, used = room(floats, faces)
    made = model_maker(packed, faces, VIEW, out, depths, starts, len(arena), ct.byref(used))
    if not made:
        return ()
    arena.frombytes(ct.string_at(out, used.value*4))
    return zip(depths[:made], starts[:made], repeat(BUILT))


def polygon(arena, start):
    """Read a built polygon back, for surfaces the native filler cannot draw on."""
    n = int(arena[start])
    colour = tuple(int(c) for c in arena[start+1:start+4])
    return [tuple(arena[i:i+2]) for i in range(start+4, start+4+3*n, 3)], colour


def paint(surf, faces, arena=None):
    if arena is None:
        arena = array("f")
    w,h = surf.get_size()
    if not w or not h:
        return
    depth = (ct.c_float * (w*h))()
    batch = []

    def flush():
        if batch:
            starts = array("i", batch)
            # Release the surface lock before deferred sprites and blits.
            pixels = ct.c_char.from_buffer(surf.get_buffer())
            raster(ct.addressof(pixels), surf.get_pitch()//4, w,h,depth,
                   arena.buffer_info()[0], *starts.buffer_info())
            del pixels
            del batch[:]

    for _,screen,color in faces:
        if color is BUILT:
            batch.append(screen)
        elif screen is None:
            flush()
            color()
        else:
            batch.append(len(arena))
            arena.extend((len(screen), color[0], color[1], color[2]))
            for vertex in screen:
                arena.extend(vertex)
    flush()
