"""Static file serving for the built frontend."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope


class SpaStaticFiles(StaticFiles):
    """StaticFiles that never lets a browser keep an outdated HTML page.

    The default ETag is derived from mtime and size. Image builds can pin mtimes, and two
    builds of index.html differ only in equal-length asset hashes, so the ETag stays the same
    across deploys. The browser then gets 304, keeps the old page and requests assets that no
    longer exist. HTML is therefore sent in full, with no validators.
    """

    def file_response(
        self,
        full_path: str | os.PathLike[str],
        stat_result: os.stat_result,
        scope: Scope,
        status_code: int = 200,
    ) -> Response:
        path = Path(full_path)
        if path.suffix != ".html":
            return super().file_response(full_path, stat_result, scope, status_code)
        return Response(
            path.read_bytes(),
            status_code=status_code,
            media_type="text/html",
            headers={"Cache-Control": "no-cache"},
        )
