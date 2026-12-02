# Security policy

## Reporting

Report suspected vulnerabilities privately to the repository maintainer. If GitHub private vulnerability reporting is enabled, use the repository Security tab. Otherwise request a private reporting channel without posting exploit details or secrets in a public issue. Include affected versions, reproduction steps and impact.

The project is in prerelease development; no security support window or response-time guarantee has been established.

## Development requirements

- Never commit API credentials, tokens, private corpora or environment files containing secrets.
- Treat ingested text, model outputs and imported graph JSON as untrusted data. Validate schema, size limits, references and source offsets.
- Extracted claims are not independently verified facts. Preserve source evidence and distinguish model confidence from factual certainty.
- Escape graph labels and evidence in rendered HTML; do not inject untrusted HTML or executable content.
- Document what information is sent to external model providers. Keep ordinary graph operations local and usable offline.
- Avoid unsafe deserialization. Add regression tests for security fixes.
