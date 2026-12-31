# SPDX-License-Identifier: AGPL-3.0-only
"""What can be proven without a bench: a site without Helpdesk is left alone. The search itself is tested on a bench
(sarathi_agpl_adapter/tests/test_article_search.py)."""

import importlib
import sys

from conftest import install_fake_frappe


def load(installed):
	install_fake_frappe(installed)
	sys.modules.pop("sarathi_agpl_adapter.article_search", None)
	return importlib.import_module("sarathi_agpl_adapter.article_search")


def test_the_search_is_swapped_before_every_request_and_every_job_and_the_index_is_registered():
	install_fake_frappe(["frappe"])
	hooks = importlib.reload(importlib.import_module("sarathi_agpl_adapter.hooks"))
	swap = "sarathi_agpl_adapter.article_search.use_sqlite"
	assert hooks.before_request == [swap] and hooks.before_job == [swap]
	assert hooks.sqlite_search == ["sarathi_agpl_adapter.article_search.ArticleIndex"]


def test_a_site_without_helpdesk_builds_no_index_and_imports_nothing_of_it():
	module = load(["frappe", "crm"])
	assert module.ArticleIndex().is_search_enabled() is False
	module.use_sqlite()
	assert "helpdesk" not in sys.modules


def test_a_site_with_helpdesk_has_the_index():
	assert load(["frappe", "helpdesk"]).ArticleIndex().is_search_enabled() is True
