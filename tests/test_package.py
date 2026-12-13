from importlib.metadata import distribution

import cronwitness


def test_package_is_installed() -> None:
    assert distribution("cronwitness").metadata["Name"] == "cronwitness"
    assert cronwitness.__name__ == "cronwitness"
