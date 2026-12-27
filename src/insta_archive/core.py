"""Shared types and the archive writer."""

from __future__ import annotations

import hashlib
import html
import json
import os
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Callable, ContextManager, Iterable
from urllib.parse import quote

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".gif"}
VIDEO_EXT = {".mp4", ".mov", ".webm"}


@dataclass(frozen=True)
class Media:
    key: str  # unique within its source, used to name the file
    suffix: str
    taken: datetime
    caption: str
    open: Callable[[], ContextManager[BinaryIO]]

    @property
    def folder(self) -> str:
        return "Videos" if self.suffix in VIDEO_EXT else "Images"

    @property
    def filename(self) -> str:
        digest = hashlib.sha256(self.key.encode()).hexdigest()[:10]
        return f"{self.taken:%Y%m%d_%H%M%S}_{digest}{self.suffix}"


@dataclass
class Summary:
    saved: int = 0
    skipped: int = 0
    failed: int = 0


def from_timestamp(value: float) -> datetime:
    return datetime.fromtimestamp(value, tz=timezone.utc)


def build_archive(items: Iterable[Media], destination: Path, log=print) -> Summary:
    """Copy media into Images/ and Videos/ and write index.json and index.html.

    Files that already exist are skipped, so a run can safely be repeated.
    """
    destination = Path(destination).expanduser()
    destination.mkdir(parents=True, exist_ok=True)
    index_path = destination / "index.json"
    try:
        index = {row["file"]: row for row in json.loads(index_path.read_text("utf-8"))}
    except (OSError, ValueError, KeyError, TypeError):
        index = {}

    summary = Summary()
    for item in items:
        relative = f"{item.folder}/{item.filename}"
        target = destination / relative
        if target.exists():
            summary.skipped += 1
        else:
            target.parent.mkdir(exist_ok=True)
            partial = target.with_name(target.name + ".part")
            try:
                with item.open() as source, partial.open("wb") as output:
                    shutil.copyfileobj(source, output)
                os.replace(partial, target)
                summary.saved += 1
            except Exception as exc:  # one bad file must not stop the run
                partial.unlink(missing_ok=True)
                summary.failed += 1
                log(f"Could not save {item.filename}: {type(exc).__name__}")
                continue
        index[relative] = {"file": relative, "taken": item.taken.isoformat(), "caption": item.caption}

    rows = sorted(index.values(), key=lambda row: row["taken"], reverse=True)
    index_path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), "utf-8")
    (destination / "index.html").write_text(gallery(rows), "utf-8")
    return summary


def gallery(rows: list[dict]) -> str:
    cards = []
    for row in rows:
        src = quote(row["file"])
        media = (
            f'<video src="{src}" controls preload="metadata"></video>'
            if row["file"].startswith("Videos/")
            else f'<img src="{src}" loading="lazy" alt="">'
        )
        cards.append(
            f"<figure>{media}<figcaption><b>{html.escape(row['taken'][:10])}</b> "
            f"{html.escape(row['caption'])}</figcaption></figure>"
        )
    return (
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        "<title>My archive</title><style>body{font-family:system-ui;margin:2rem;"
        "display:grid;gap:1rem;grid-template-columns:repeat(auto-fill,minmax(14rem,1fr))}"
        "figure{margin:0}img,video{width:100%;aspect-ratio:1;object-fit:cover}</style>"
        + "".join(cards)
    )
