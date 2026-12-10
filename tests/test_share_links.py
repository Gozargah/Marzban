import base64
import json
import unittest
from urllib.parse import urlsplit

from app.subscription.v2ray import V2rayShareLink


class ShareLinkTests(unittest.TestCase):
    def test_formats_host_and_port(self):
        user_id = "00000000-0000-4000-8000-000000000001"
        cases = (
            ("2001:DB8::1", "[2001:DB8::1]", "2001:db8::1"),
            ("[2001:db8::1]", "[2001:db8::1]", "2001:db8::1"),
            ("192.0.2.1", "192.0.2.1", "192.0.2.1"),
            ("example.com", "example.com", "example.com"),
        )
        inbound = {
            "network": "xhttp",
            "path": "/test",
            "port": 443,
            "tls": "tls",
            "host": "example.com",
            "header_type": "",
        }

        protocols = (
            ("vless", "vless", {"id": user_id}),
            ("trojan", "trojan", {"password": "test"}),
            ("shadowsocks", "ss", {"password": "test", "method": "aes-128-gcm"}),
        )

        for protocol, scheme, settings in protocols:
            for address, expected_host, expected_hostname in cases:
                with self.subTest(protocol=protocol, address=address):
                    config = V2rayShareLink()
                    config.add(
                        remark="test",
                        address=address,
                        inbound={**inbound, "protocol": protocol},
                        settings=settings,
                    )
                    parsed = urlsplit(config.render()[0])
                    self.assertEqual(parsed.scheme, scheme)
                    self.assertEqual(parsed.netloc.rsplit("@", 1)[1], f"{expected_host}:443")
                    self.assertEqual(parsed.hostname, expected_hostname)
                    self.assertEqual(parsed.port, 443)

    def test_vmess_stores_address_and_port_separately(self):
        link = V2rayShareLink.vmess(
            remark="test", address="2001:db8::1", port=443,
            id="00000000-0000-4000-8000-000000000001"
        )
        scheme, encoded = link.split("://", 1)
        payload = json.loads(base64.b64decode(encoded))
        self.assertEqual(scheme, "vmess")
        self.assertEqual(payload["add"], "2001:db8::1")
        self.assertEqual(str(payload["port"]), "443")
