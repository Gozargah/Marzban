# SMProxy integration (crypt2 only)

SMProxy keeps its own `SMProxy/version/build-platform` User-Agent. No impersonation
or silent User-Agent retries are needed. Keep normal subscription responses and
metadata headers unchanged. Existing administrator response rules still apply.
Do not force an Xray JSON template on a mixed-protocol link list: it can omit
AnyTLS/TUIC not represented by that generator. This change does not add server
protocol support that is absent from the panel/core itself.

The new optional `smproxy_url` field defaults to the plain `smproxy://add/…` import URL.
Encryption is opt-in: select `crypt2` explicitly. Use it for an import button, clipboard and QR content.
Relative panel URLs do not produce this field; configure the public HTTP(S) base
URL. Marzban's HTML page also generates an absolute import URL from its existing
public subscription request. Never send a user's subscription URL to an external
encryption API, and do not cache/log the encrypted link as if it were public.

The encoder uses the published RSA-3072 public key (key ID b9e3c20a4eaedb4d),
RSA-OAEP SHA-256/MGF1 SHA-256 and a fresh AES-256-GCM key + 12-byte nonce per link.
AAD is exactly `SMProxy crypt2`; binary order is key ID8 + wrapped key384 + nonce12
+ ciphertext + tag16; output is unpadded Base64url. There is no crypt1 dependency.
Only the public key is distributed; no private key or service credentials are included.

Encryption is not provider authentication or a substitute for HTTPS/access control.
Recipients can recover the URL through their client. Existing endpoint permissions,
HWID/device limits, expiration and revocation are unchanged. Metadata/response-body
encryption is a separate feature and is not changed here.

Specification/public key: https://docs.smproxy.io/en/dev-docs/deep-links-smproxy/#crypt2-local-public-key-encryption

## Focused regression tests

```sh
python tests/test_smproxy.py
```

Use the project dependencies. Tests use a temporary RSA key; no client private key or user subscription is required. Full database/API integration testing is separate.

## Encryption selection (default: none)

The subscription HTML page has a selector: Unencrypted (default) / Encrypted (crypt2). Preparing a link does not change subscription settings. The UserResponse API field remains unencrypted by default. Choose crypt2 on the HTML page to prepare the encrypted link. The selector query is removed from the wrapped source URL; other query parameters remain intact.

## Optional metadata failure isolation

If an import URL cannot be represented (credentials in URL, oversized/malformed
URL, or cryptographic failure), omit the optional SMProxy field/button. The original
subscription URL/body/data remains unchanged. An explicit crypt2 selection never
falls back to a plain link. This limitation affects only optional import metadata.
