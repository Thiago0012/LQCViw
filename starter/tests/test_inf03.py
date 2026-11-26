from importlib.metadata import metadata


def test_installed_python_distribution():
    from importlib.metadata import distribution
    dist = distribution("lqcviw")
    assert metadata("lqcviw")["Requires-Python"]
    assert {ep.name for ep in dist.entry_points} >= {"lqcviw", "lqcviw-cli"}


def test_graphics_supervisor_retries_only_before_first_frame(tmp_path, monkeypatch):
    import sys
    import pytest
    from lqcviw import launcher

    if not sys.platform.startswith("linux"):
        pytest.skip("composição de janela X11/XWayland em Linux")
    monkeypatch.setenv("DISPLAY", ":44")
    monkeypatch.setenv("QT_QPA_PLATFORM", "wayland")
    monkeypatch.delenv("LIBGL_ALWAYS_SOFTWARE", raising=False)
    attempts = []
    def fail_first(command, env, ready, errors):
        attempts.append((env["QT_QPA_PLATFORM"], env.get("LIBGL_ALWAYS_SOFTWARE")))
        if len(attempts) == 1:
            return 1
        ready.write_text("{}")
        return 0
    monkeypatch.setattr(launcher, "run_worker", fail_first)
    assert launcher.main([]) == 0
    assert attempts == [("xcb", None), ("xcb", "1")]
    def fail_after_ready(command, env, ready, errors):
        attempts.append("ready")
        ready.write_text("{}")
        return 1
    monkeypatch.setattr(launcher, "run_worker", fail_after_ready)
    assert launcher.main([]) == 1 and attempts.count("ready") == 1
    monkeypatch.delenv("DISPLAY")
    assert launcher.main([]) == 2


def test_graphics_worker_timeout_and_readiness(tmp_path):
    import os
    import sys
    from lqcviw.launcher import run_worker

    ready = tmp_path / "ready"
    with (tmp_path / "stderr").open("wb") as log:
        command = [sys.executable, "-c", "import time; time.sleep(10)"]
        assert run_worker(command, os.environ, ready, log, .15) == 124
        command = [sys.executable, "-c",
                   "import pathlib,sys,time;pathlib.Path(sys.argv[1]).touch();time.sleep(.4)", str(ready)]
        assert run_worker(command, os.environ, ready, log, .25) == 0
