# SPDX-License-Identifier: AGPL-3.0-only
"""The optional apps this adapter serves, and the guard that keeps every other site safe (story P5-13, architecture section 4.4).

CRM, Helpdesk, Telephony and Raven are AGPL-3.0 apps that live in the suite image only. Every Sarathi change for them lives here, in this one
public AGPL adapter, so the GPL adapter (sarathi_erp_adapter) never names them and stays correct on a site that has only the
lite apps.

The rule for any code in this repository that touches an optional app:

1. ask `installed("crm")` first, and do nothing when it is False;
2. import the app's own modules inside the function that needs them, never at the top of a file.

`tests/test_import_guard.py` fails the build if a top-level import of one of them appears.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps

# Where to read the source of the running image. The pins are in the platform repo's release.yaml; the release page lists
# every app at its exact tag (AGPL section 13 and the source offer, architecture section 8.2).
GITHUB = "https://github.com"


@dataclass(frozen=True)
class OptionalApp:
	name: str  # the Frappe app name
	title: str  # what the user sees
	repo: str  # source repository
	owner: str = "frappe"
	licence: str = "AGPL-3.0"
	branding_doctype: str = ""  # the Single DocType that holds the brand name, if the app has one
	branding_field: str = "brand_name"
	brand_name: str = ""

	@property
	def source_url(self) -> str:
		return f"{GITHUB}/{self.owner}/{self.repo}"


APPS: dict[str, OptionalApp] = {
	"crm": OptionalApp(
		name="crm",
		title="Sarathi CRM",
		repo="crm",
		branding_doctype="FCRM Settings",
		brand_name="Sarathi CRM",
	),
	"helpdesk": OptionalApp(
		name="helpdesk",
		title="Sarathi Helpdesk",
		repo="helpdesk",
		branding_doctype="HD Settings",
		brand_name="Sarathi Helpdesk",
	),
	"telephony": OptionalApp(name="telephony", title="Calling", repo="telephony", owner="Sarathi-AI-Labs"),
	"raven": OptionalApp(name="raven", title="Raven", repo="raven"),
}


def installed_apps() -> list[str]:
	import frappe

	return list(frappe.get_installed_apps())


def installed(name: str, get_installed: Callable[[], list[str]] | None = None) -> bool:
	"""True when the optional app `name` is installed on the current site. An unknown name is always False."""
	if name not in APPS:
		return False
	return name in (get_installed or installed_apps)()


def installed_optional(get_installed: Callable[[], list[str]] | None = None) -> list[OptionalApp]:
	"""The optional apps installed on the current site, in a fixed order."""
	have = (get_installed or installed_apps)()
	return [app for name, app in APPS.items() if name in have]


def only_if_installed(name: str):
	"""Decorator: call the function only when the app is installed, otherwise return None without touching anything."""
	if name not in APPS:
		raise ValueError(f"{name!r} is not an optional app of this adapter")

	def wrap(fn):
		@wraps(fn)
		def inner(*args, **kwargs):
			if not installed(name):
				return None
			return fn(*args, **kwargs)

		return inner

	return wrap
