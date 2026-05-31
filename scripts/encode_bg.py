#!/usr/bin/env python3
"""Encode a background image into a base64 data URI written to bg_uri.txt.

Usage:
    python3 -m scripts.encode_bg <path/to/bg.jpg> [out_file]
"""
import sys
import base64
import mimetypes
from pathlib import Path


def encode(path: str, out: str = "bg_uri.txt") -> str:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(p)
    mime, _ = mimetypes.guess_type(str(p))
    if not mime:
        mime = "image/jpeg"
    raw = p.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    uri = f"data:{mime};base64,{b64}"
    Path(out).write_text(uri, encoding="utf-8")
    print(f"Wrote {out} ({len(uri):,} chars, mime={mime})")
    return uri


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) > 2 else "bg_uri.txt"
    encode(sys.argv[1], out)
