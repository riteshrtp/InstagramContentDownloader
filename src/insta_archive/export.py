"""Read the JSON format ZIP from Instagram's "Download your information"."""

from __future__ import annotations

import json
import zipfile
from functools import partial
from pathlib import PurePosixPath

from .core import IMAGE_EXT, VIDEO_EXT, Media, from_timestamp


class ExportError(RuntimeError):
    pass


def fix_text(value: str) -> str:
    """Meta exports often store UTF-8 bytes as Latin-1 characters."""
    try:
        return value.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return value


def walk(node, caption=""):
    """Yield (uri, timestamp, caption) from any nesting, so layout changes matter less."""
    if isinstance(node, dict):
        caption = node.get("title") or caption
        if isinstance(node.get("uri"), str) and isinstance(node.get("creation_timestamp"), (int, float)):
            yield node["uri"], node["creation_timestamp"], caption
        for value in node.values():
            yield from walk(value, caption)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value, caption)


def read_export(archive: zipfile.ZipFile) -> list[Media]:
    names = set(archive.namelist())
    found: dict[str, Media] = {}
    for name in sorted(names):
        # Messages contain other people's media, so they are deliberately left out.
        if not name.endswith(".json") or "messages" in PurePosixPath(name).parts:
            continue
        try:
            data = json.loads(archive.read(name))
        except (ValueError, UnicodeError):
            continue
        for uri, timestamp, caption in walk(data):
            suffix = PurePosixPath(uri).suffix.lower()
            # uri must name a member of the ZIP; output names are generated, never taken from it.
            if suffix in IMAGE_EXT | VIDEO_EXT and uri in names and uri not in found:
                if "messages" in PurePosixPath(uri).parts:
                    continue
                found[uri] = Media(
                    key=uri,
                    suffix=suffix,
                    taken=from_timestamp(timestamp),
                    caption=fix_text(str(caption)),
                    open=partial(archive.open, uri),
                )
    if not found:
        raise ExportError("No media found. Request your export in JSON format, not HTML.")
    return list(found.values())
