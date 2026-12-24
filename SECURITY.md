<p align="center">
  <a href="SECURITY.pt-BR.md"><img src="docs/images/lang/pt.svg" alt="Português" height="32"></a>
  <a href="SECURITY.md"><img src="docs/images/lang/en-on.svg" alt="English" height="32"></a>
</p>

# Security Policy

## Supported versions
Only the latest release receives fixes.

## Reporting a vulnerability
Please **do not open a public issue** for a security problem.

Use GitHub's private reporting: **Security → Report a vulnerability** on this repository. If that option is not available, open an issue titled "Security contact request" *without any details* and a maintainer will reach out privately.

Please include what you found, how to reproduce it and the impact. You can expect an acknowledgement within a few days.

## What the visual does (and does not do)
- Runs inside the Power BI visual sandbox; no network calls of its own, no telemetry, no data leaves the report.
- Renders text from your data as plain text (never HTML).
- Can save one file only when you click **Export team**: a CSV built from data the report already gave the visual, saved through Power BI's download service (`ExportContent` privilege, optional). Cells that start with `=`, `+`, `-` or `@` are prefixed with a quote to prevent spreadsheet formula injection.
- Accepts only `https://` links and PNG/JPEG/GIF/WebP data as images. The browser requests image links, as it does for any image.

## For contributors
Never commit real employee data, credentials or screenshots of real reports. Automated dependency updates are handled by Dependabot; the build workflow runs with read-only permissions.
