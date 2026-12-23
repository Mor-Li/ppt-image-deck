"""Offline checks for the two request formats. No credentials or dependencies needed."""
import base64
import json
import os
import tempfile
import unittest
from email import policy
from email.parser import BytesParser
from pathlib import Path
from unittest.mock import patch

from scripts import gen_image as api

PIXEL = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="


class ImageTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, {"OPENAI_API_KEY": "test", "OPENAI_BASE_URL": ""})
        environment.start()
        self.addCleanup(environment.stop)
        opener = patch("urllib.request.build_opener")
        self.open = opener.start().return_value.open
        self.addCleanup(opener.stop)
        response = self.open.return_value.__enter__.return_value
        response.read.return_value = json.dumps({"data": [{"b64_json": PIXEL}]})

    def test_missing_key(self):
        os.environ.pop("OPENAI_API_KEY")
        with self.assertRaisesRegex(ValueError, "OPENAI_API_KEY"):
            api.generate("title slide")
        self.open.assert_not_called()

    def test_generation(self):
        self.assertEqual(api.generate("title slide", model="gpt-image-1"), base64.b64decode(PIXEL))
        request = self.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/images/generations")
        self.assertEqual(request.get_header("Authorization"), "Bearer test")
        self.assertEqual(json.loads(request.data), dict(model="gpt-image-1", size="1536x1024",
                                                        quality="high", prompt="title slide"))

    def test_edit(self):
        os.environ["OPENAI_BASE_URL"] = "https://example.org/v1/"
        with tempfile.TemporaryDirectory() as folder:
            refs = [Path(folder) / name for name in ("a.png", "b.jpg")]
            refs[0].write_bytes(base64.b64decode(PIXEL))
            refs[1].write_bytes(b"\xff\xd8\xffsample")
            api.generate("路线", refs, model="gpt-image-1.5")
            request = self.open.call_args.args[0]
            self.assertEqual(request.full_url, "https://example.org/v1/images/edits")
            header = f"Content-Type: {request.get_header('Content-type')}\r\n\r\n".encode()
            message = BytesParser(policy=policy.default).parsebytes(header + request.data)
            parts = list(message.iter_parts())
            names = [p.get_param("name", header="content-disposition") for p in parts]
            self.assertEqual(names, ["model", "prompt", "size", "quality", "image[]", "image[]"])
            self.assertEqual(parts[1].get_payload(decode=True).decode(), "路线")
            self.assertEqual([p.get_payload(decode=True) for p in parts[-2:]],
                             [p.read_bytes() for p in refs])
