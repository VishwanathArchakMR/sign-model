from http.client import HTTPConnection
import json
from threading import Thread
import unittest
from unittest.mock import Mock

from run import Session, serve
from frames import FRAME_BYTES


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.session = Session()
        self.server = serve(self.session)
        Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, url, body=None, **headers):
        client = HTTPConnection(self.server.address, timeout=5)
        client.request("GET" if body is None else "POST", url, body, headers)
        response = client.getresponse()
        data = response.read()
        client.close()
        return response.status, data

    def test_allowlist_and_ranges(self):
        self.assertEqual(self.request("/config", Host="example.org")[0], 403)
        self.assertEqual(self.request("/video/03")[0], 404)
        self.assertEqual(self.request("/../README.md")[0], 404)
        self.assertEqual(self.request("/video/02", Range="bytes=4-7"), (206, b"ftyp"))
        self.assertEqual(self.request("/video/02", Range="bytes=9000000-")[0], 416)
        self.assertEqual(json.loads(self.request("/sample/02")[1])["source"], "Saved test result")

    def test_inference_boundary(self):
        headers = {"Origin":"http://"+self.server.address, "Content-Type":"application/octet-stream"}
        self.assertEqual(self.request("/recognize", b"")[0], 403)
        self.assertEqual(self.request("/recognize", b"", **headers)[0], 404)
        self.session.engine = object()
        self.session.recognize = Mock(return_value={"action":"retake"})
        self.assertEqual(self.request("/recognize", b"short", **headers)[0], 413)
        self.session.recognize.assert_not_called()
        self.assertEqual(self.request("/recognize", bytes(3*FRAME_BYTES), **headers)[0], 200)
