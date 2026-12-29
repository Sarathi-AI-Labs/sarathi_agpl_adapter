# SPDX-License-Identifier: AGPL-3.0-only
"""Source code and notices for the optional apps (story P5-13, architecture sections 8.2 and 8.3).

AGPL-3.0 section 13 says: a user who talks to the program over a network must be offered its source. Every site that has one
of these apps therefore shows, in the desk About dialog and in the website footer:

- the licence of each optional app that is installed (AGPL-3.0) and a link to its upstream source;
- **Source code** and **Open-source notices** for the running release, the same release page the GPL adapter links to,
  whose assets list every app in the image, the optional apps included, at its exact tag, with the build recipe.

A site with only the lite apps shows nothing from this module: it is not installed there, and `links()` returns no apps.
The running release comes from the image (`SARATHI_RELEASE`), never from the database.
"""

import os
import re
from html import escape

from sarathi_agpl_adapter.optional_apps import installed_optional

# The platform's public release pages live with the GPL adapter (see sarathi_erp_adapter/notices.py).
REPO = "https://github.com/Sarathi-AI-Labs/sarathi_erp_adapter"
ADAPTER_REPO = "https://github.com/Sarathi-AI-Labs/sarathi_agpl_adapter"
DEVELOPMENT = "development"
NOTICES_FILE = "THIRD-PARTY-NOTICES.md"
_RELEASE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def release() -> str:
	value = os.environ.get("SARATHI_RELEASE", "").strip()
	return value if _RELEASE.fullmatch(value) else DEVELOPMENT


def links(get_installed=None) -> dict:
	current = release()
	if current == DEVELOPMENT:
		source, notices = f"{REPO}/tree/develop", f"{REPO}/releases"
	else:
		source, notices = (
			f"{REPO}/releases/tag/{current}",
			f"{REPO}/releases/download/{current}/{NOTICES_FILE}",
		)
	apps = [
		{"name": a.name, "title": a.title, "licence": a.licence, "source_url": a.source_url}
		for a in installed_optional(get_installed)
	]
	return {
		"release": current,
		"source_url": source,
		"notices_url": notices,
		"adapter_source_url": ADAPTER_REPO,
		"apps": apps,
	}


def footer_html(get_installed=None) -> str:
	"""The footer fragment, or an empty string when no optional app is installed."""
	data = links(get_installed)
	if not data["apps"]:
		return ""
	names = ", ".join(escape(a["title"]) for a in data["apps"])
	return (
		'<span class="sarathi-agpl-notice">'
		f"{names}: AGPL-3.0, "
		f'<a href="{escape(data["source_url"], quote=True)}" rel="noopener" target="_blank">source code</a> · '
		f'<a href="{escape(data["notices_url"], quote=True)}" rel="noopener" target="_blank">open-source notices</a>'
		"</span>"
	)


def boot_session(bootinfo) -> None:
	"""Desk boot: the About dialog reads `frappe.boot.sarathi_optional_apps`."""
	bootinfo.sarathi_optional_apps = links()["apps"]


def update_website_context(context) -> dict:
	"""Website pages (login included): add the AGPL notice to the footer, only when an optional app is installed."""
	fragment = footer_html()
	if not fragment:
		return {}
	footer = context.get("footer_powered") or ""
	return {"footer_powered": f"{footer} {fragment}".strip()}
