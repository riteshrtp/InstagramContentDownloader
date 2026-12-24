"""Download public Instagram profile media using the legacy web endpoints.

Instagram's web endpoints are undocumented and may change. This script reports
those failures instead of assuming every response has the expected JSON shape.
"""

import os
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import requests
from termcolor import cprint


PROFILE_URL = "https://www.instagram.com/{username}/?__a=1"
POST_URL = "https://www.instagram.com/p/{shortcode}/?__a=1"
TIMELINE_URL = "https://www.instagram.com/graphql/query/"
REQUEST_TIMEOUT = (10, 60)


class DownloadError(RuntimeError):
    """A request or response from Instagram could not be handled."""


def get_json(session, url, *, params=None):
    """Fetch JSON and turn network/HTTP/format failures into readable errors."""
    try:
        response = session.get(url, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise DownloadError(f"Request failed for {response_url(url, params)}: {exc}") from exc
    except ValueError as exc:
        raise DownloadError(
            f"Instagram returned a non-JSON response for {response_url(url, params)}. "
            "The profile may be private, login may be required, or Instagram may "
            "have changed its web endpoints."
        ) from exc


def response_url(url, params):
    return requests.Request("GET", url, params=params).prepare().url


def download_file(session, url, destination):
    """Stream a media file to disk and avoid leaving a partial final file."""
    destination = Path(destination)
    temporary = destination.with_name(destination.name + ".part")
    try:
        with session.get(url, stream=True, timeout=REQUEST_TIMEOUT) as response:
            response.raise_for_status()
            with temporary.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 64):
                    if chunk:
                        output.write(chunk)
        temporary.replace(destination)
    except (requests.RequestException, OSError) as exc:
        temporary.unlink(missing_ok=True)
        raise DownloadError(f"Could not save {destination.name}: {exc}") from exc


def save_media(session, url, directory, filename):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / filename
    if destination.exists():
        cprint(f"{filename} already exists; skipping.", "green")
        return

    cprint(f"Downloading {filename}...", "yellow")
    download_file(session, url, destination)
    cprint(f"{filename} downloaded.\n", "green")


def image_downloader(edge, images_path, session=None):
    session = session or requests.Session()
    node = edge["node"]
    save_media(
        session,
        node["display_url"],
        images_path,
        f"{node['taken_at_timestamp']}.jpg",
    )


def video_downloader(shortcode, videos_path, session=None):
    """Download one video post."""
    session = session or requests.Session()
    data = get_json(session, POST_URL.format(shortcode=shortcode))
    try:
        media = data["graphql"]["shortcode_media"]
        video_url = media["video_url"]
        timestamp = media["taken_at_timestamp"]
    except (KeyError, TypeError) as exc:
        raise DownloadError(f"Instagram did not return video data for post {shortcode}.") from exc
    save_media(session, video_url, videos_path, f"{timestamp}.mp4")


def sidecar_downloader(shortcode, images_path, videos_path, session=None):
    """Download images and videos from a carousel post."""
    session = session or requests.Session()
    data = get_json(session, POST_URL.format(shortcode=shortcode))
    try:
        media = data["graphql"]["shortcode_media"]
        timestamp = media["taken_at_timestamp"]
        children = media["edge_sidecar_to_children"]["edges"]
    except (KeyError, TypeError) as exc:
        raise DownloadError(f"Instagram did not return carousel data for post {shortcode}.") from exc

    for number, edge in enumerate(children, start=1):
        node = edge.get("node", {})
        if node.get("is_video"):
            save_media(
                session,
                node["video_url"],
                videos_path,
                f"{timestamp}_{number}.mp4",
            )
        else:
            save_media(
                session,
                node["display_url"],
                images_path,
                f"{timestamp}_{number}.jpg",
            )


def mainFun(interfaceUserName, interfacePath):
    """Download a profile timeline beneath the selected destination."""
    username = interfaceUserName.strip().lstrip("@").strip("/")
    if not username or "/" in username:
        raise DownloadError("Enter a valid Instagram username, without a URL.")
    if not interfacePath:
        raise DownloadError("Choose a download location.")

    profile_path = Path(interfacePath).expanduser().resolve() / username
    images_path = profile_path / "Images"
    videos_path = profile_path / "Videos"
    images_path.mkdir(parents=True, exist_ok=True)
    videos_path.mkdir(parents=True, exist_ok=True)

    cprint(f"Instagram user: {username}\nDownload folder: {profile_path}", "cyan")
    with requests.Session() as session:
        profile = get_json(session, PROFILE_URL.format(username=username))
        try:
            user_id = profile["graphql"]["user"]["id"]
        except (KeyError, TypeError) as exc:
            raise DownloadError(
                f"Instagram did not return profile data for @{username}. "
                "The account may be private or the endpoint may have changed."
            ) from exc

        cursor = ""
        while True:
            data = get_json(
                session,
                TIMELINE_URL,
                params={
                    "query_id": "17880160963012870",
                    "id": user_id,
                    "first": 12,
                    "after": cursor,
                },
            )
            try:
                timeline = data["data"]["user"]["edge_owner_to_timeline_media"]
                edges = timeline["edges"]
                page_info = timeline["page_info"]
            except (KeyError, TypeError) as exc:
                raise DownloadError(
                    "Instagram returned an unexpected timeline response. "
                    "Its web endpoint may have changed or access may be restricted."
                ) from exc

            for edge in edges:
                node = edge.get("node", {})
                media_type = node.get("__typename")
                try:
                    if media_type == "GraphImage":
                        image_downloader(edge, images_path, session)
                    elif media_type == "GraphVideo":
                        video_downloader(node["shortcode"], videos_path, session)
                    elif media_type == "GraphSidecar":
                        sidecar_downloader(node["shortcode"], images_path, videos_path, session)
                except (KeyError, TypeError) as exc:
                    raise DownloadError("Instagram returned incomplete media information.") from exc

            if not page_info.get("has_next_page"):
                break
            cursor = page_info.get("end_cursor")
            if not cursor:
                raise DownloadError("Instagram indicated another page but supplied no cursor.")
            time.sleep(10)

    cprint(f"Finished. Files are in {profile_path}", "green")


def start_download(username_var, path_var, root):
    username = username_var.get().strip()
    location = path_var.get().strip() or os.getcwd()
    if not username:
        messagebox.showerror("Missing username", "Enter an Instagram username.", parent=root)
        return

    root.withdraw()
    try:
        mainFun(username, location)
    except DownloadError as exc:
        cprint(str(exc), "red")
        messagebox.showerror("Download failed", str(exc), parent=root)
    except OSError as exc:
        messagebox.showerror("Download failed", str(exc), parent=root)
    finally:
        root.destroy()


def main():
    root = tk.Tk()
    root.title("Instagram Media Downloader")
    username_var = tk.StringVar()
    path_var = tk.StringVar(value=os.getcwd())

    tk.Label(root, text="Instagram username").grid(row=0, column=0, padx=8, pady=6, sticky="w")
    tk.Entry(root, textvariable=username_var, width=42).grid(row=0, column=1, padx=8, pady=6)
    tk.Label(root, text="Download location").grid(row=1, column=0, padx=8, pady=6, sticky="w")
    tk.Entry(root, textvariable=path_var, width=42).grid(row=1, column=1, padx=8, pady=6)
    tk.Button(root, text="Download", command=lambda: start_download(username_var, path_var, root)).grid(
        row=2, column=1, padx=8, pady=10, sticky="e"
    )
    tk.Button(root, text="Quit", command=root.destroy).grid(row=2, column=0, padx=8, pady=10, sticky="w")
    root.mainloop()


if __name__ == "__main__":
    main()
