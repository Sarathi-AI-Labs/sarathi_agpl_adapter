# SPDX-License-Identifier: AGPL-3.0-only
"""What can be proven without a bench: a site without Helpdesk is left alone. The search itself is tested on a bench
(sarathi_agpl_adapter/tests/test_article_search.py)."""

import importlib
import re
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


def asked_for(text, any_word=False):
	"""The words that reach the index when Helpdesk cleans `text` with our class and writes its query the way it does."""
	module = load(["frappe", "helpdesk"])
	sys.modules["frappe.search.sqlite_search"].build_index = None
	sys.modules["frappe"]._dict = dict
	got = []
	module.ArticleIndex.find = lambda self, words, any_word=False: got.append((words, any_word)) or []

	class Upstream:
		unsafe_chars = re.compile(r"[^a-zA-Z0-9\s]")

	search = module._sqlite_helpdesk_search(Upstream)()
	parts = search.unsafe_chars.sub(" ", text).lower().split()
	query = ("|" if any_word else " ").join(
		[f"(%{p}%|{p}*)" for p in parts[:-1]] + [f"{p}*" for p in parts[-1:]]
	)
	search.search(query)
	return got[0][0]


def test_words_in_indian_scripts_and_with_accents_reach_the_index_whole():
	assert asked_for("पासवर्ड कैसे बदलें?") == ["पासवर्ड", "कैसे", "बदलें"]
	assert asked_for("கடவுச்சொல்") == ["கடவுச்சொல்"]
	assert asked_for("résumé") == ["résumé"]


def test_signs_with_a_meaning_in_a_search_never_reach_the_index():
	assert asked_for('reset "pass-word"* (a|b) %x% — “मदद”।') == [
		"reset",
		"pass",
		"word",
		"a",
		"b",
		"x",
		"मदद",
	]
