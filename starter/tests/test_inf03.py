from importlib.metadata import metadata


def test_installed_python_distribution():
    from importlib.metadata import distribution
    dist = distribution("lqcviw")
    assert metadata("lqcviw")["Requires-Python"]
    assert {ep.name for ep in dist.entry_points} >= {"lqcviw", "lqcviw-cli"}
