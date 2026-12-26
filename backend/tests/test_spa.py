import os

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.spa import SpaStaticFiles


def test_changed_index_is_served_even_with_same_size_and_mtime(tmp_path):
    index = tmp_path / "index.html"
    index.write_text("<script src=/assets/a1.js></script>")
    os.utime(index, (1_540_000_000, 1_540_000_000))
    app = FastAPI()
    app.mount("/", SpaStaticFiles(directory=tmp_path, html=True))
    client = TestClient(app)

    first = client.get("/")
    assert first.headers["cache-control"] == "no-cache"
    assert "etag" not in first.headers
    assert "last-modified" not in first.headers

    index.write_text("<script src=/assets/b2.js></script>")
    os.utime(index, (1_540_000_000, 1_540_000_000))
    again = client.get(
        "/",
        headers={
            "If-None-Match": '"old"',
            "If-Modified-Since": "Sat, 20 Oct 2018 01:46:40 GMT",
        },
    )
    assert again.status_code == 200
    assert "b2.js" in again.text
