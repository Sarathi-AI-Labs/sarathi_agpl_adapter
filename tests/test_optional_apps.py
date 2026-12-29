# SPDX-License-Identifier: AGPL-3.0-only
import pytest

from sarathi_agpl_adapter import optional_apps as oa


def test_an_app_is_installed_only_when_the_site_lists_it():
	assert oa.installed("crm", lambda: ["frappe", "erpnext", "crm"])
	assert not oa.installed("helpdesk", lambda: ["frappe", "erpnext", "crm"])


def test_a_site_with_only_the_lite_apps_has_no_optional_app():
	lite = ["frappe", "erpnext", "india_compliance", "whatsapp", "sarathi_erp_adapter"]
	assert oa.installed_optional(lambda: lite) == []
	assert not oa.installed("crm", lambda: lite) and not oa.installed("helpdesk", lambda: lite)


def test_an_unknown_name_is_never_installed_even_if_the_site_has_it():
	assert not oa.installed("erpnext", lambda: ["erpnext"])
	assert not oa.installed("made_up", lambda: ["made_up"])


def test_installed_optional_is_in_a_fixed_order_whatever_the_site_order():
	names = [a.name for a in oa.installed_optional(lambda: ["raven", "telephony", "helpdesk", "crm"])]
	assert names == ["crm", "helpdesk", "telephony", "raven"]


def test_every_optional_app_is_agpl_and_links_the_source_that_is_really_in_the_build():
	assert {a.licence for a in oa.APPS.values()} == {"AGPL-3.0"}
	assert {a.name: a.source_url for a in oa.APPS.values()} == {
		"crm": "https://github.com/frappe/crm",
		"helpdesk": "https://github.com/frappe/helpdesk",
		"telephony": "https://github.com/Sarathi-AI-Labs/telephony",  # our fork, not Frappe's
		"raven": "https://github.com/frappe/raven",
	}


def test_a_guarded_function_does_nothing_when_the_app_is_missing(monkeypatch):
	calls = []

	@oa.only_if_installed("crm")
	def touch_crm():
		calls.append("touched")
		return "done"

	monkeypatch.setattr(oa, "installed_apps", lambda: ["frappe"])
	assert touch_crm() is None and calls == []
	monkeypatch.setattr(oa, "installed_apps", lambda: ["frappe", "crm"])
	assert touch_crm() == "done" and calls == ["touched"]


def test_guarding_an_app_that_is_not_optional_is_a_programming_error():
	with pytest.raises(ValueError):
		oa.only_if_installed("erpnext")
