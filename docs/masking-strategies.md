# Masking strategies

Text strategies use `*` repeated three times by default. Set `maskChar` to one Unicode scalar, or `maskLength` to a positive fixed count. Set `preserveLength: true` to repeat for each hidden code point. `maskLength` and `preserveLength: true` are mutually exclusive. Configurable visibility counts accept zero and are measured in code points.

| Strategy | Default behavior | Example |
| --- | --- | --- |
| `redact` | Return `[REDACTED]` or the configured string `replacement` | `true → "[REDACTED]"` |
| `remove` | Drop the field or array slot | `{key: 7} → {}` |
| `replace` | Return the required JSON `replacement` | `4 → null` |
| `partial` | Keep the last four. Supports both visibility counts | `ABC1234 → ***1234` |
| `prefix` | Mask the prefix and keep the last four. Supports `visibleSuffix` | `ABC1234 → ***1234` |
| `suffix` | Mask the suffix and keep the first four. Supports `visiblePrefix` | `ABC1234 → ABC1***` |
| `full` | Mask all code points | `ABC → ***` |
| `email` | Keep first local-part code point and the domain | `demo@example.test → d***@example.test` |
| `phone` | Keep the last four code points | `000-000-1234 → ***1234` |
| `card` | Keep the last four code points | `0000000000001234 → ***1234` |
| `name` | Keep the first code point | `李小明 → 李***` |
| `identifier`, `account` | Keep the last four code points | `AC-01234 → ***1234` |
| `ip` | Fully mask an IPv4 or unscoped IPv6 address | `192.0.2.1 → ***` |
| `aadhaar`, `ssn`, `iban` | Keep the last four code points | `XX00TEST1234 → ***1234` |
| `pan` | Keep the last two code points | `AAAAA0000Z → ***0Z` |
| `sin`, `passport` | Keep the last three code points | `PASS0001 → ***001` |

Text strategies accept `invalidInput: "redact"` (default) or `"error"` to raise `INVALID_VALUE`. This applies to empty strings, null and non-string JSON input. JavaScript scalar helpers apply it to undefined as well. Values too short to hide at least one code point, or whose computed mask would exactly reproduce the original text, become `[REDACTED]`. Use `visiblePrefix` and `visibleSuffix` on partial, name, identifier, account, phone, card and regional strategies. Email excludes ASCII control characters and spaces, and requires a single `@` with two nonempty parts. Email also falls back to full redaction when its local part has only one code point. Phone accepts 7–15 ASCII digits with spaces, parentheses, hyphens and a single optional leading plus. Card accepts 12–19 ASCII digits with spaces and hyphens. Visible positions include formatting characters. IP validates syntax and fully masks the address.

Regional presets mask strings without validating identification numbers. Card uses a display-oriented shape check. Use `remove` or `redact` for passwords, API keys, access and refresh tokens, authorization headers and session IDs. Prefer full removal when a consumer does not need the field.
