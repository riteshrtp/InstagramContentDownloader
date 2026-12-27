"""Official Instagram API, for the signed-in professional account's own media."""

from __future__ import annotations

import json
from datetime import datetime
from functools import partial
from pathlib import PurePosixPath
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import urlopen

from .core import IMAGE_EXT, VIDEO_EXT, Media

HOST = "graph.instagram.com"
FIELDS = "id,caption,media_type,media_url,timestamp,children{id,media_type,media_url}"


class ApiError(RuntimeError):
    pass


def open_https(url: str):
    if urlparse(url).scheme != "https":
        raise ApiError("Refusing a non-HTTPS address")
    return urlopen(url, timeout=60)


def get_json(url: str) -> dict:
    # Errors never include the URL, because it carries the access token.
    try:
        with open_https(url) as response:
            return json.load(response)
    except HTTPError as exc:
        raise ApiError(f"Instagram returned HTTP {exc.code}. Check that the token is valid.") from None
    except (URLError, ValueError, TimeoutError):
        raise ApiError("Could not read a reply from Instagram.") from None


def to_media(post: dict):
    taken = datetime.strptime(post["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
    for part in post.get("children", {}).get("data") or [post]:
        url = part.get("media_url")
        if not url:  # Instagram omits it for some copyrighted media
            continue
        suffix = PurePosixPath(urlparse(url).path).suffix.lower()
        if suffix not in IMAGE_EXT | VIDEO_EXT:
            suffix = ".mp4" if part.get("media_type") == "VIDEO" else ".jpg"
        yield Media(part["id"], suffix, taken, post.get("caption", ""), partial(open_https, url))


def read_account(token: str, fetch=get_json):
    url = f"https://{HOST}/me/media?" + urlencode({"fields": FIELDS, "limit": 50, "access_token": token})
    while url:
        page = fetch(url)
        for post in page.get("data", []):
            yield from to_media(post)
        url = page.get("paging", {}).get("next")
        if url and urlparse(url).netloc != HOST:
            raise ApiError("Unexpected pagination address")
