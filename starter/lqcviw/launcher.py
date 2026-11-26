"""Choose a compatible Qt native window before Qt or VTK initializes."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile


def graphics_attempts(env, linux):
    if not linux:
        return [("nativo", dict(env))]
    if not env.get("DISPLAY"):
        raise ValueError("O visualizador requer X11 ou XWayland. Abra em uma sessão gráfica com XWayland ativo (pacote xwayland).")
    # VTK 9.4 embeds vtkXOpenGLRenderWindow by XID. A Qt Wayland surface
    # cannot supply that identifier, even when an XWayland server is running.
    primary = dict(env, QT_QPA_PLATFORM="xcb")
    if primary.get("LIBGL_ALWAYS_SOFTWARE") == "1":
        return [("XCB / OpenGL por software", primary)]
    software = dict(primary, LIBGL_ALWAYS_SOFTWARE="1", QT_OPENGL="software")
    software.pop("MESA_LOADER_DRIVER_OVERRIDE", None)
    return [("XCB / OpenGL", primary), ("XCB / OpenGL por software", software)]


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        plans = graphics_attempts(os.environ, sys.platform.startswith("linux"))
    except ValueError as exc:
        print(f"LQCViw: {exc}", file=sys.stderr)
        return 2
    diagnose = "--diagnostico-grafico" in args
    if diagnose:
        print("Sessão:", os.environ.get("XDG_SESSION_TYPE", "não informada"), flush=True)
    with TemporaryDirectory(prefix="lqcviw-display-") as directory:
        ready = Path(directory) / "ready.json"
        for name, env in plans:
            with TemporaryFile(mode="w+b") as errors:
                result = subprocess.run([sys.executable, "-m", "lqcviw.gui", "--qt-worker", str(ready), *args],
                                        env=env, stderr=errors)
                if ready.exists():
                    if diagnose:
                        print(json.dumps(json.loads(ready.read_text()), ensure_ascii=False, indent=2))
                    if result.returncode:
                        print("LQCViw encerrou depois de abrir a janela.", file=sys.stderr)
                    return result.returncode if result.returncode >= 0 else 128 - result.returncode
                errors.seek(0, 2)
                errors.seek(max(0, errors.tell() - 4096))
                detail = errors.read().decode(errors="replace").strip()
                print(f"LQCViw: falha ao iniciar via {name} (código {result.returncode}).\n{detail}", file=sys.stderr)
    print("Verifique XWayland/X11, libxcb-cursor0, libxcb-shape0 e o driver Mesa. "
          "O relatório pode ser repetido com lqcviw --diagnostico-grafico.", file=sys.stderr)
    return 2
