# Instagram Content Downloader

A small Tkinter desktop app that downloads images, videos, and carousel items from an Instagram profile timeline into `<download location>/<username>/Images` and `Videos` folders. Existing filenames are skipped so a run can be repeated.

## Run

Install Python 3 and the Python packages:

```sh
python -m pip install -r requirements.txt
python instaContent_downloader.py
```

Enter a username (with or without `@`) and a destination folder. If the destination is blank, the current working directory is used.

## Limitations

The downloader uses undocumented Instagram web endpoints. Instagram can change or block these endpoints, and private or login-restricted profiles may not be available. The app reports request and response errors, but it cannot guarantee access will work. Use it only for content you are allowed to download.
