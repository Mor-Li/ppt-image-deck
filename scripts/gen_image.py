#!/usr/bin/env python3
"""Generate a PNG with the Images API. Only the Python standard library is needed."""

import argparse
import base64
import json
import os
import secrets
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

DEFAULT_MODEL = os.getenv("PPT_IMAGE_MODEL") or "gpt-image-1"
DEFAULT_SIZE = "1536x1024"
PNG = b"\x89PNG\r\n\x1a\n"


def multipart(fields, refs):
    boundary = secrets.token_hex(24)
    parts = []

    def add(headers, content):
        parts.extend([f"--{boundary}\r\nContent-Disposition: form-data; {headers}\r\n\r\n".encode(),
                      content, b"\r\n"])

    for name, value in fields.items():
        add(f'name="{name}"', value.encode("utf-8"))
    for index, path in enumerate(refs):
        raw = Path(path).read_bytes()
        if raw.startswith(PNG):
            fmt = "png"
        elif raw.startswith(b"\xff\xd8\xff"):
            fmt = "jpeg"
        elif raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
            fmt = "webp"
        else:
            raise ValueError(f"Expected PNG, JPEG or WebP: {path}")
        add(f'name="image[]"; filename="ref{index}.{fmt}"\r\nContent-Type: image/{fmt}', raw)
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None  # Do not forward authorization or images to a redirected URL.


def generate(prompt, refs=(), *, model=DEFAULT_MODEL, size=DEFAULT_SIZE, quality="high", timeout=600):
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        raise ValueError("Set OPENAI_API_KEY in the environment before rendering.")
    base = (os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    url = urlsplit(base)
    local = url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
    if not url.hostname or (url.scheme != "https" and not local) or url.query or url.fragment or url.username:
        raise ValueError("OPENAI_BASE_URL must be an HTTPS API root or local HTTP test server.")
    fields = dict(model=model, prompt=prompt, size=size, quality=quality)
    if refs:
        endpoint = "edits"
        body, mime = multipart(fields, refs)
    else:
        endpoint = "generations"
        body, mime = json.dumps(fields).encode(), "application/json"
    request = urllib.request.Request(f"{base}/images/{endpoint}", data=body,
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": mime})
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        # API messages may quote sensitive input, including parts of a rejected key.
        hint = {400: "Check model, size, prompt and references.", 401: "Check OPENAI_API_KEY.",
                403: "Check model access.", 404: "Check OPENAI_BASE_URL and model.",
                429: "Check quota or retry later."}.get(exc.code, "Check endpoint and server status.")
        raise RuntimeError(f"Images API returned HTTP {exc.code}. {hint}") from None
    try:
        raw = base64.b64decode(payload["data"][0]["b64_json"], validate=True)
    except (KeyError, IndexError, TypeError, ValueError):
        raise ValueError("Expected a base64 image in data[0].b64_json.") from None
    if not raw.startswith(PNG):
        raise ValueError("Expected PNG output from Images API.")
    return raw


def save_png(output, raw):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(raw)
            stream.close()
            tmp.replace(output)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-p", "--prompt", required=True)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--ref", nargs="+", action="extend", type=Path, default=[])
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--size", default=DEFAULT_SIZE)
    parser.add_argument("--quality", choices=["auto", "low", "medium", "high"], default="high")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()
    try:
        raw = generate(args.prompt, args.ref, model=args.model, size=args.size,
                       quality=args.quality, timeout=args.timeout)
        save_png(args.output, raw)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(args.output)


if __name__ == "__main__":
    main()
