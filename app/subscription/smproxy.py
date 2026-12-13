"""Local SMProxy crypt2 import URLs. Only the public key is embedded."""
import base64
import hashlib
import os
from urllib.parse import urlsplit
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PUBLIC_KEY = b"""-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEA0er4HtHHZXM0LV3XUyoi
26NdshuR/ypxRQpFGpwBXI6l4VWr6Leln+VG16OH1FaHLNhrSX3bPTlEi0ZsLiH1
D3WQsi7pFJsYl3/zBXHo/ExEfbJDcHWL+iW/xw2W5vCfAikKH0Rcikc4UpwE0Isp
v7PiAMHsBEBz6ymFIW8XGeWEJk/m9y3ve+TalimHXukQSiR9TrdRCHaoihi+PvxS
QZt0CVmiaLye3kEeZ0cP6SP8DQVA3FOLmrhv9Q9zoEn9w2bMFsZlpSQ4+sO9ekFJ
yv9lTc5vXATlNqrWw+yPlJFK9x6mRslVwfG8w6KfsEts2ywRgGifX/aWjGYBZ02K
6anJIAnr9EfXe/lzN5+mRfWGeR8cPO8tXB3RGrvpFfsL8v//xGoYAr38m93CIDIT
UQd3LvFgTo9xh1PAaSpQAziZZznPADqhH0SvYNbnWumbpGdk/yZjvxSsZfriavf3
4qIgAxdLrdXVp98f7cXiRR95bhoCPRyS+QaRZAP/pGlbAgMBAAE=
-----END PUBLIC KEY-----"""

def smproxy_link(url: str, public_pem: bytes = PUBLIC_KEY) -> str:
    if not isinstance(url, str) or len(url.encode("utf-8")) > 8192 or any(ord(c) < 33 or ord(c) == 127 for c in url):
        raise ValueError("Invalid subscription URL")
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("An absolute HTTP(S) subscription URL is required")
    public = serialization.load_pem_public_key(public_pem)
    if public.key_size != 3072:
        raise ValueError("crypt2 requires RSA-3072")
    spki = public.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    key, nonce = os.urandom(32), os.urandom(12)
    wrapped = public.encrypt(key, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    sealed = AESGCM(key).encrypt(nonce, url.encode("utf-8"), b"SMProxy crypt2")
    return "smproxy://crypt2/" + base64.urlsafe_b64encode(hashlib.sha256(spki).digest()[:8] + wrapped + nonce + sealed).decode().rstrip("=")

def select_smproxy_link(url: str, encryption: str = "none") -> str:
    if encryption == "crypt2":
        return smproxy_link(url)
    if encryption == "none":
        return "smproxy://add/" + url
    raise ValueError("Unsupported SMProxy import encryption")

def optional_smproxy_link(url: str, encryption: str = "none"):
    """Never fail an existing subscription because optional import metadata fails."""
    if encryption not in ("none", "crypt2"):
        raise ValueError("Unsupported SMProxy import encryption")
    try:
        if not isinstance(url, str) or len(url.encode("utf-8")) > 8192 or any(ord(c) < 33 or ord(c) == 127 for c in url):
            return None
        parsed = urlsplit(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            return None
        return select_smproxy_link(url, encryption)
    except Exception:
        # Do not log the URL or silently downgrade an explicit crypt2 choice.
        return None
