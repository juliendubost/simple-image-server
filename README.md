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

`tests/test_app.py` reads top to bottom as a tour of how the server works. Tests use a temporary database and upload directory.

Configuration (environment variables)
-------------------------------------

| Variable          | Default       |
|-------------------|---------------|
| `IMAGES_DB`       | `images.db`   |
| `UPLOAD_DIR`      | `./uploads`   |
| `MAX_UPLOAD_SIZE` | `5242880` (5 MB) |
