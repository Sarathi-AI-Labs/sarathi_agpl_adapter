# SPDX-License-Identifier: AGPL-3.0-only
import importlib

import pytest
from conftest import install_fake_frappe

FIELDS = {"FCRM Settings": ["brand_name"], "HD Settings": ["brand_name"]}


def load(installed, doctypes=FIELDS, values=None):
	install_fake_frappe(installed, doctypes, values)
	import sarathi_agpl_adapter.branding as branding

	return importlib.reload(branding)


def test_the_brand_name_is_set_on_each_installed_app():
	b = load(["crm", "helpdesk"])
	result = b.apply()
	assert result["crm"] == result["helpdesk"] == "set"
	import frappe

	assert ("FCRM Settings", "brand_name", "Sarathi CRM") in frappe.db.writes
	assert ("HD Settings", "brand_name", "Sarathi Helpdesk") in frappe.db.writes


def test_running_it_twice_changes_nothing_the_second_time():
	b = load(["crm"])
	b.apply()
	import frappe

	writes = len(frappe.db.writes)
	assert b.apply()["crm"] == "unchanged" and len(frappe.db.writes) == writes


def test_an_app_that_is_not_installed_is_never_touched():
	b = load(["crm"])
	result = b.apply()
	import frappe

	assert result["helpdesk"] == "skipped: app not installed"
	assert all(w[0] != "HD Settings" for w in frappe.db.writes)


def test_a_site_with_no_optional_app_writes_nothing():
	b = load(["frappe", "erpnext"])
	import frappe

	assert set(b.apply().values()) == {"skipped: app not installed"} and frappe.db.writes == []


def test_a_field_renamed_upstream_is_skipped_and_verify_fails_loudly():
	b = load(["crm"], doctypes={"FCRM Settings": ["something_else"]})
	assert b.apply()["crm"] == "skipped: FCRM Settings has no field brand_name"
	with pytest.raises(RuntimeError, match="crm"):
		b.verify()


def test_verify_passes_on_a_lite_site_and_after_a_good_install():
	load(["frappe"]).verify()
	load(["crm", "helpdesk"]).verify()


def test_an_app_without_a_brand_setting_is_left_alone_and_is_no_failure():
	b = load(["telephony", "raven"])
	result = b.apply()
	import frappe

	assert result["telephony"] == result["raven"] == "has no brand setting" and frappe.db.writes == []
	b.verify()
