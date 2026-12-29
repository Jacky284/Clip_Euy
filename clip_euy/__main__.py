# Copyright (C) 2026 Miqdad
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# This file is part of Luna. See LICENSE and NOTICE at the repository root.

"""Development entry point (python -m clip_euy) with auto-reload.

For daily use prefer start.sh / start.bat: the reloader restarts the process, and a
reload stops in-flight jobs. They come back as failed and can be retried.
"""
import os

import uvicorn

# Deliberately does not import clip_euy.app: the reloader parent must not load .env into its
# environment, or workers inherit stale values and an edited .env never takes effect.
def main() -> None:
    host = os.getenv("LUNA_HOST", "127.0.0.1")
    try:
        port = int(os.getenv("CLIP_EUY_PORT") or os.getenv("LUNA_PORT", "8000"))
    except ValueError:
        port = 8000
    uvicorn.run("clip_euy.app:app", host=host, port=port, reload=True, reload_dirs=["clip_euy"])


if __name__ == "__main__":
    main()
