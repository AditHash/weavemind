"""Smoke test for the installed SDK."""

from importlib.metadata import version

import weavemind


def test_package_import_and_version():
    assert weavemind.__version__ == version("weavemind")
