# SPDX-License-Identifier: AGPL-3.0-only
from types import SimpleNamespace

import pytest

from sarathi_agpl_adapter import notices

BOTH = lambda: ["frappe", "crm", "helpdesk"]  # noqa: E731
LITE = lambda: ["frappe", "erpnext"]  # noqa: E731


@pytest.fixture(autouse=True)
def _no_release(monkeypatch):
	monkeypatch.delenv("SARATHI_RELEASE", raising=False)


def test_without_a_release_the_links_point_at_the_development_branch():
	data = notices.links(BOTH)
	assert data["release"] == "development" and data["source_url"].endswith("/tree/develop")


def test_a_release_gives_its_own_source_and_notices_links(monkeypatch):
	monkeypatch.setenv("SARATHI_RELEASE", "v2026.12.0")
	data = notices.links(BOTH)
	assert data["source_url"].endswith("/releases/tag/v2026.12.0")
	assert data["notices_url"].endswith("/releases/download/v2026.12.0/THIRD-PARTY-NOTICES.md")


@pytest.mark.parametrize("bad", ['v1"><script>', "../x", "", "  "])
def test_a_strange_release_value_is_ignored_not_put_into_a_link(monkeypatch, bad):
	monkeypatch.setenv("SARATHI_RELEASE", bad)
	assert notices.release() == "development"


def test_each_installed_optional_app_is_listed_with_licence_and_upstream_source():
	apps = {a["name"]: a for a in notices.links(BOTH)["apps"]}
	assert set(apps) == {"crm", "helpdesk"}
	assert (
		apps["crm"]["licence"] == "AGPL-3.0" and apps["crm"]["source_url"] == "https://github.com/frappe/crm"
	)


def test_a_lite_site_shows_nothing_at_all():
	assert notices.links(LITE)["apps"] == []
	assert notices.footer_html(LITE) == ""


def test_the_footer_names_the_apps_and_links_the_source():
	html = notices.footer_html(lambda: ["crm"])
	assert "Sarathi CRM" in html and "Helpdesk" not in html
	assert "AGPL-3.0" in html and "source code" in html and "open-source notices" in html


def test_website_context_appends_to_the_existing_footer(monkeypatch):
	monkeypatch.setattr(notices, "footer_html", lambda get_installed=None: "<span>X</span>")
	assert notices.update_website_context({"footer_powered": "Sarathi"}) == {
		"footer_powered": "Sarathi <span>X</span>"
	}


def test_website_context_is_untouched_when_there_is_nothing_to_add(monkeypatch):
	monkeypatch.setattr(notices, "footer_html", lambda get_installed=None: "")
	assert notices.update_website_context({"footer_powered": "Sarathi"}) == {}


def test_boot_session_hands_the_apps_to_the_about_dialog(monkeypatch):
	monkeypatch.setattr(notices, "links", lambda get_installed=None: {"apps": [{"name": "crm"}]})
	boot = SimpleNamespace()
	notices.boot_session(boot)
	assert boot.sarathi_optional_apps == [{"name": "crm"}]
