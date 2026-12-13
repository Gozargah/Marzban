# Native SMProxy response metadata

Set the optional `SUB_SMPROXY_HEADERS` JSON object in the environment. It defaults
 to `{}`. Invalid configuration is rejected when subscription routes are loaded,
 rather than failing individual user requests. Restart Marzban after changing it.

```dotenv
SUB_SMPROXY_HEADERS='{"s-providerid":"YOUR_ISSUED_PROVIDER_ID","s-siteurl":"https://provider.example/account","support-url":"https://provider.example/support","announce":"Service news","s-hide-protocol":"0"}'
```

Both automatic and explicit-format subscription handlers apply this metadata after
shared headers, only when User-Agent begins with `SMProxy/` (case insensitive).
The ordinary title/support/update interval and computed traffic/expiry remain in
place. Missing fields are omitted; explicit empty/off/0 strings are retained.
Other clients and response body negotiation are unchanged. No request HWID logic
or authentication is introduced or bypassed by recognizing the User-Agent.

`app/subscription/smproxy-headers.json` lists the supported public header names:
provider/account/support, banners/announcements, routing/geo, DNS/bootstrap,
fragment/noise/PQ, migration/fallback, per-app lists, visibility, appearance,
fonts/layout/actions and provider app preferences. This is a ready backend
configuration, not a dashboard editor. Existing per-user quota, HWID/device and
group state cannot be forged through it. The operator supplies their own issued
Provider ID; the client independently enforces privileges.

Text/JSON containing Unicode or newlines is converted to `base64:` automatically.
Limits: 64 fields, 64 KiB JSON, 8192 UTF-8 bytes per value. Duplicate names after
case normalization, unknown/reserved headers and control-character injection are
rejected. Field-specific semantics follow the public SMProxy contract; no guessed
values are emitted. Subscription response headers are independent of opt-in
`crypt2`, which encrypts only an import URL.

Tests exercise both actual route functions through FastAPI/TestClient, using
fixture users and subscription generators without starting a database or Xray.
They verify SMProxy/other-client isolation, existing body/quota preservation,
Unicode/multiline and validation. Full deployment/DB integration is not claimed.

[Metadata contract](https://docs.smproxy.io/en/dev-docs/subscription-metadata/)
