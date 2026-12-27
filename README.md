simple-image-server
===================

A small async image server built with [Starlette](https://www.starlette.io/) and SQLite ([aiosqlite](https://github.com/omnilib/aiosqlite)).

- `GET /` — HTML upload page
- `POST /upload` — multipart upload (`file` field); returns `{"filename", "url"}`
- `GET /{filename}` — looks up `filename` in the `images` table and serves the file at its `filepath`

Uploaded files are stored in `UPLOAD_DIR` under a random name; the SQLite table `images (filename, filepath)` maps names to paths.

Install & run
-------------

    poetry install
    poetry run uvicorn app:app --reload

Tests
-----

    poetry run pytest

`simple_image_server/tests` reads top to bottom as a tour of how the server works. Tests use a temporary database and upload directory.

Configuration
-------------

    cp config.ini.template config.ini

Then edit `config.ini` (not versioned) and restart the server. Set `CONFIG_FILE` to use a file in another location. Relative paths in the file are resolved from its folder.

Each setting can also be given as an environment variable, which takes precedence over the file:

| `config.ini` key | Variable          | Default       |
|---|---|---------------|
| `images_db` | `IMAGES_DB`       | `images.db`   |
| `upload_dir` | `UPLOAD_DIR`      | `./uploads`   |
| `max_upload_size` | `MAX_UPLOAD_SIZE` | `5242880` (5 MB) |
