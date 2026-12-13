import base64
import hashlib
import importlib.util
from pathlib import Path
import unittest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

spec = importlib.util.spec_from_file_location("smproxy", Path(__file__).parents[1] / "app/subscription/smproxy.py")
smproxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smproxy)

class SMProxyTest(unittest.TestCase):
    def test_roundtrip(self):
        private = rsa.generate_private_key(public_exponent=65537, key_size=3072)
        public = private.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        url = "https://example.com/sub/token?name=тест&x=%2F#fragment"
        link = smproxy.smproxy_link(url, public)
        self.assertNotEqual(link, smproxy.smproxy_link(url, public))
        encoded = link.removeprefix("smproxy://crypt2/")
        self.assertNotIn("=", encoded)
        data = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        key = private.decrypt(data[8:392], padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
        self.assertEqual(AESGCM(key).decrypt(data[392:404], data[404:], b"SMProxy crypt2").decode(), url)
        with self.assertRaises(Exception):
            AESGCM(key).decrypt(data[392:404], data[404:-1] + bytes([data[-1] ^ 1]), b"SMProxy crypt2")

    def test_encryption_is_opt_in(self):
        url = "https://example.com/sub/token?x=%2F#fragment"
        self.assertEqual(smproxy.select_smproxy_link(url), "smproxy://add/" + url)
        self.assertEqual(smproxy.select_smproxy_link(url, "none"), "smproxy://add/" + url)
        self.assertTrue(smproxy.select_smproxy_link(url, "crypt2").startswith("smproxy://crypt2/"))
        with self.assertRaises(ValueError):
            smproxy.select_smproxy_link(url, "crypt1")

    def test_optional_encoding_failure_does_not_break_subscription(self):
        from unittest.mock import patch
        for url in ["https://user:pass@example.com/sub", "https://[bad", "/relative", "https://example.com/" + "x"*8192]:
            self.assertIsNone(smproxy.optional_smproxy_link(url, "crypt2"))
        url = "https://example.com/sub/token"
        with patch.object(smproxy, "smproxy_link", side_effect=RuntimeError("fixture failure")):
            self.assertEqual(smproxy.optional_smproxy_link(url), "smproxy://add/" + url)
            self.assertIsNone(smproxy.optional_smproxy_link(url, "crypt2"))
        with self.assertRaises(ValueError):
            smproxy.optional_smproxy_link(url, "invalid")

    def test_public_key_and_validation(self):
        public = serialization.load_pem_public_key(smproxy.PUBLIC_KEY)
        spki = public.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        self.assertEqual(hashlib.sha256(spki).hexdigest()[:16], "b9e3c20a4eaedb4d")
        for value in ["file:///tmp/x", "https://user:pass@example.com/sub", "/sub/token", "https://example.com/\n", "https://example.com/" + "x"*8192]:
            with self.assertRaises(ValueError):
                smproxy.smproxy_link(value)

if __name__ == "__main__":
    unittest.main()
