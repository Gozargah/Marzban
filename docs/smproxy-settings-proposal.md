# Proposed SMProxy settings section (not implemented by this PR)

Source audit: Marzban app/routers/subscription.py and config.py; Remnawave
subscription.service.ts customResponseHeaders/finalization and response-rule schema;
SMProxy actual ConfigManager.swift recognized headers and provider-settings-v1 contract.

| Panel controls | Wire headers | Proposed behavior |
|---|---|---|
| Subscription name, refresh interval, quota/expiry | profile-title, profile-update-interval, subscription-userinfo | Reuse existing panel fields and computed statistics; do not duplicate them. |
| Account/site button | profile-web-page-url, s-siteurl, s-sitename | Keep the account action separate from Support. Leave unset unless configured. |
| Support and Telegram | support-url, support-email, s-tgbot | URL/email metadata; in-app support still needs an active issued Provider ID and provider-side support enabled. No automatic registration. |
| Provider ID | s-providerid | Optional issued ID, not arbitrary panel user ID. Clients retain provider authorization checks. |
| Announcement/banner | announce, announce-url, banner-text, banner-button-text, banner-button-url | Optional text/URL fields, not subscription-body injection. |
| Routing | routing, routing-update-url, routing-update-interval | Optional profile URL/value and refresh interval. Routing changes take effect at the next tunnel start; never force reconnect. |
| DNS / server address resolution | s-dns, s-resolve | Separate controls for tunneled DNS and bootstrap/server resolution; do not equate them. Preserve client precedence and provider gates. |
| Subscription appearance | s-fonts, s-layout, s-actions, s-appearance | Structured JSON inputs following the published schemas; preview optional. No global user-preference override. |
| App preferences | s-settings | Advanced, explicitly enabled, validated JSON version1/settings; requires active Provider ID. Omitted/null means no change. Explain that these persist user preferences. |
| Optional transport tuning | s-fragment, s-noise, s-reality-disable-pq | Advanced opt-in only, no guessed defaults; do not change unrelated protocols. |
| Import encryption | none / crypt2 | User choice; default none. Independent of header emission and provider settings. |

## Remnawave delivery today

Use existing subscription-settings customResponseHeaders for shared metadata or
response-rule responseModifications.headers for a specific SMProxy User-Agent.
Keep ordered administrator rules and explicit client-type overrides intact.
No database field or second header engine is needed merely to deliver these values.
A typed SMProxy form can be a frontend preset/editor over these existing fields.
The current PR contains backend import links and recognition, not that frontend form.

Example existing-rule header entries (illustrative, not a provider registration):

```json
{"headers":[{"key":"s-providerid","value":"YOUR_ISSUED_PROVIDER_ID"},{"key":"s-siteurl","value":"https://provider.example/account"},{"key":"support-url","value":"https://provider.example/support"}]}
```

## Marzban proposed follow-up

Reuse SUB_PROFILE_TITLE/SUB_SUPPORT_URL/SUB_UPDATE_INTERVAL and computed userinfo.
Add an optional administrator SMProxy metadata block merged into response_headers
at the common generation point, so all existing explicit output routes receive
consistent metadata. Empty configuration changes nothing. A corresponding optional
UI section should edit this block rather than overload user connection credentials.
This follow-up is a proposal, not already implemented or tested end to end.

## Validation and precedence

Validate header names, reject CR/LF, bound sizes, emit single-line JSON, and preserve
explicit false/0. Do not silently convert missing fields into defaults. Use each
field's documented text/Base64/JSON encoding. Headers may optionally carry crypt2
values only where the client contract permits; never encrypt everything implicitly.
HTTP metadata wins over same-name body comments; client provider gates stay intact.
Do not expose secrets or bypass OS permission prompts.

Public references: https://docs.smproxy.io/en/dev-docs/panel-setup/ and
https://docs.smproxy.io/assets/provider-settings-v1.schema.json . Refer to the current
provider documentation/schema for individual field limits and authorization.
