"""How the image server works, told as tests. Read from top to bottom.

    POST /upload  ->  file saved in UPLOAD_DIR under a random name
                  ->  row (filename, filepath) added to the `images` table
    GET /{name}   ->  filepath looked up in the table  ->  file served
"""
import asyncio
from pathlib import Path

import pytest

from simple_image_server import app as server, db

# The server never inspects the content, only the extension: any bytes will do.
IMAGE = b"pretend this is a picture"


def upload(client, name="cat.png", content=IMAGE):
    return client.post("/upload", files={"file": (name, content)})


def stored_files():
    return set(server.UPLOAD_DIR.iterdir())


# --- The main concept: upload an image, get a URL, fetch it back -------------


def test_uploaded_image_can_be_fetched_from_the_returned_url(client):
    uploaded = upload(client)
    assert uploaded.status_code == 201

    fetched = client.get(uploaded.json()["url"])
    assert fetched.status_code == 200
    assert fetched.content == IMAGE
    assert fetched.headers["content-type"] == "image/png"


def test_original_name_is_replaced_by_a_random_one(client):
    first = upload(client, "cat.png").json()["filename"]
    second = upload(client, "cat.png").json()["filename"]

    # Only the extension is kept, so same-named uploads never collide.
    assert first != second
    assert "cat" not in (Path(first).stem, Path(second).stem)
    assert first.endswith(".png") and second.endswith(".png")


# --- Under the hood: the file is on disk, the database knows where -----------


def test_upload_writes_a_file_and_a_database_row(client):
    filename = upload(client).json()["filename"]

    filepath = asyncio.run(db.get_filepath(filename))
    assert filepath == str(server.UPLOAD_DIR / filename)
    assert Path(filepath).read_bytes() == IMAGE


def test_database_decides_which_file_is_served(client, tmp_path):
    # A file registered by hand is served, even from outside UPLOAD_DIR...
    elsewhere = tmp_path / "some-file.gif"
    elsewhere.write_bytes(b"from elsewhere")
    asyncio.run(db.add_image("public-name.gif", str(elsewhere)))
    assert client.get("/public-name.gif").content == b"from elsewhere"

    # ...while a file sitting in UPLOAD_DIR without a row is not.
    (server.UPLOAD_DIR / "unregistered.png").write_bytes(IMAGE)
    assert client.get("/unregistered.png").status_code == 404


def test_image_whose_file_was_deleted_is_not_found(client):
    filename = upload(client).json()["filename"]
    (server.UPLOAD_DIR / filename).unlink()

    assert client.get(f"/{filename}").status_code == 404


# --- What the server refuses -------------------------------------------------


@pytest.mark.parametrize("name", ["script.exe", "drawing.svg", "no_extension"])
def test_only_known_image_extensions_are_accepted(client, name):
    before = stored_files()
    response = upload(client, name)

    assert response.status_code == 400
    assert "Unsupported extension" in response.json()["error"]
    assert stored_files() == before


def test_upload_without_a_file_is_rejected(client):
    response = client.post("/upload")

    assert response.status_code == 400
    assert response.json() == {"error": "No file provided"}


def test_too_large_file_is_rejected_and_leaves_nothing_on_disk(client, monkeypatch):
    monkeypatch.setattr(server, "MAX_UPLOAD_SIZE", 10)
    before = stored_files()

    assert upload(client, content=b"x" * 10).status_code == 201  # exactly at the limit
    after_accepted = stored_files()
    assert len(after_accepted) == len(before) + 1

    assert upload(client, content=b"x" * 11).status_code == 413
    assert stored_files() == after_accepted


# --- The upload page ---------------------------------------------------------


def test_home_page_shows_the_upload_form(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "<form" in response.text
