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
	assert not oa.installed("raven", lambda: ["raven"])


def test_installed_optional_is_in_a_fixed_order_whatever_the_site_order():
	names = [a.name for a in oa.installed_optional(lambda: ["helpdesk", "crm"])]
	assert names == ["crm", "helpdesk"]


def test_every_optional_app_is_agpl_with_an_upstream_source_link():
	for app in oa.APPS.values():
		assert app.licence == "AGPL-3.0" and app.source_url == f"https://github.com/frappe/{app.repo}"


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
