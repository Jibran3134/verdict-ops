# Use RFC-compatible robots URL matching

Status: accepted after live source-refresh verification.

Context: The deployed Hacker News API returns rules that allow JSON URLs with `*.json$` and `*.json?*$`, followed by a general disallow. Python's basic RobotFileParser did not interpret those wildcard/end-anchor rules, so the connector incorrectly denied permitted API calls.

Decision: Use Protego 0.7.0 for matching, preserving HTTPS allow-lists, source pacing, policy caching and fail-closed handling of verification failures. Honor supported crawl delays within the request window. Return a structured 403 for genuine policy denials. Tests use the observed policy and verify that JSON URLs pass while HTML/private paths remain blocked.

References: [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html), [Protego API](https://github.com/scrapy/protego). This change implements the source's rules; it does not exempt APIs from checking them.

Cost: One small pinned dependency. Review its updates alongside other dependencies.

AI use: Diagnosed, drafted and implemented by Codex; student review pending.
