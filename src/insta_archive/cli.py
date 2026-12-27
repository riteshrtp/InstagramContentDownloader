from __future__ import annotations

import argparse
import os
import sys
import zipfile
from pathlib import Path

from .api import ApiError, read_account
from .core import build_archive
from .export import ExportError, read_export


def from_zip(source: Path, destination: Path, log=print):
    with zipfile.ZipFile(source) as archive:
        return build_archive(read_export(archive), destination, log)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="insta-archive", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser("export", help="organise your Instagram data export ZIP")
    export.add_argument("zipfile", type=Path)
    export.add_argument("-o", "--output", type=Path, default=Path("archive"))
    api = sub.add_parser("api", help="download your own media (needs INSTAGRAM_ACCESS_TOKEN)")
    api.add_argument("-o", "--output", type=Path, default=Path("archive"))
    sub.add_parser("gui", help="open the desktop window")
    args = parser.parse_args(argv)

    try:
        if args.command == "gui":
            from .gui import run

            run()
            return 0
        if args.command == "export":
            result = from_zip(args.zipfile, args.output)
        else:
            token = os.environ.get("INSTAGRAM_ACCESS_TOKEN")
            if not token:
                raise ApiError("Set INSTAGRAM_ACCESS_TOKEN first. See docs/USAGE.md.")
            result = build_archive(read_account(token), args.output)
    except (ApiError, ExportError, OSError, zipfile.BadZipFile) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Saved {result.saved}, already present {result.skipped}, failed {result.failed}")
    print(f"Open {args.output / 'index.html'} to browse.")
    return 1 if result.failed else 0
