"""Shared by the tests: import the kit's modules, and give each test its own settings files. No test opens a browser."""
import contextlib
import io
import json
import os
import sys
import tempfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import provider  # noqa: E402

LINKS = {"org_id": "org", "file_url": "https://app.vizcom.com/workbench/f",
         "studio_url": "https://app.vizcom.com/workbench/f/drawing/d", "video_url": "https://app.vizcom.com/workbench/v"}


@contextlib.contextmanager
def settings(base=None, local=None):
    """Point provider at temporary config files; yields the folder."""
    with tempfile.TemporaryDirectory() as d:
        cfg, loc = os.path.join(d, "config.json"), os.path.join(d, "config.local.json")
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump(base if base is not None else {"vizcom": {"mode": "Standard", "resolution": "1K"}}, f)
        if local is not None:
            with open(loc, "w", encoding="utf-8") as f:
                json.dump(local, f)
        with mock.patch.object(provider, "CONFIG", cfg), mock.patch.object(provider, "LOCAL", loc):
            yield d


def quiet():
    return contextlib.redirect_stdout(io.StringIO())
