# SPDX-License-Identifier: AGPL-3.0-only
"""Helpdesk's help-article search without RediSearch (P8-23).

Helpdesk keeps its article index in RediSearch, a Redis module that Valkey does not have: every build failed with "unknown command
FT.CREATE", and a search found nothing. Its ticket search already uses the SQLite search that is part of Frappe, so the articles do
too. Frappe builds `ArticleIndex` after a migrate and updates it whenever an article is saved or deleted (`sqlite_search` hook).

Helpdesk has no hook for its search engine. Its functions look up `helpdesk.search.HelpdeskSearch` each time they run, so
`use_sqlite` puts a subclass there before each request and job. Nothing upstream is edited, and Helpdesk still decides who may read
what, which words are ignored and what the pages show.
"""

import re
from typing import ClassVar

from frappe.search.sqlite_search import SQLiteSearch

from sarathi_agpl_adapter.optional_apps import installed


class ArticleIndex(SQLiteSearch):
	INDEX_NAME = "helpdesk_articles.db"
	INDEX_SCHEMA: ClassVar = {"metadata_fields": ["status", "visibility", "modified"]}
	# Drafts are in the index too, and left out by get_search_filters: publishing one is then an ordinary update.
	INDEXABLE_DOCTYPES: ClassVar = {
		"HD Article": {"fields": ["name", "title", "content", "status", "visibility", "modified"]}
	}

	any_word = False
	correct_spelling = False

	def is_search_enabled(self) -> bool:
		return installed("helpdesk")

	def get_search_filters(self) -> dict:
		"""Helpdesk's own rule for what the user may read."""
		from helpdesk.helpdesk.doctype.hd_article.hd_article import make_article_filters

		filters = make_article_filters()
		if "visibility" in filters:
			filters["visibility"] = filters["visibility"][1]  # ["in", [...]]
		return filters

	def find(self, words: list[str], any_word: bool = False) -> list[dict]:
		"""Articles with all the words (or any of them), best first. Spelling is corrected only when nothing matches as typed."""
		if not words or not self.index_exists():
			return []
		self.any_word = any_word
		for self.correct_spelling in (False, True):
			if found := self._still_readable(self.search(" ".join(words))["results"]):
				return found
		return []

	def _still_readable(self, rows: list[dict]) -> list[dict]:
		"""A cancelled save or a restored backup leaves entries of articles that are gone. Helpdesk drops them too, but only after
		it has taken the best few, where they would hide the real ones."""
		if not rows:
			return []
		import frappe
		from helpdesk.helpdesk.doctype.hd_article.hd_article import make_article_filters

		filters = make_article_filters(name=("in", [row["name"] for row in rows]))
		readable = set(frappe.get_all("HD Article", filters=filters, pluck="name"))
		return [row for row in rows if row["name"] in readable]

	def _expand_query_with_corrections(self, query):
		return super()._expand_query_with_corrections(query) if self.correct_spelling else (query, None)

	def _prepare_fts_query(self, query):
		# Every word may still be half typed, short ones too.
		return (" OR " if self.any_word else " ").join(f'"{word}"*' for word in query.split())


def _sqlite_helpdesk_search(upstream):
	"""Helpdesk's search class with the three methods that need RediSearch replaced."""
	import frappe
	from frappe.search.sqlite_search import build_index

	class SarathiHelpdeskSearch(upstream):
		# Helpdesk drops every letter that is not A to Z. Drop the signs instead, so that Hindi and other scripts can be searched.
		unsafe_chars = re.compile(r"[\x00-\x2f\x3a-\x40\x5b-\x60\x7b-\xbf\u0964\u0965\u2010-\u206f]")

		def index_exists(self):
			return (
				True  # Frappe builds and repairs the index, so Helpdesk's own scheduled job has nothing to do
			)

		def build_index(self):
			build_index(ArticleIndex, force=True)

		def search(self, query, start=0, page_length=5, highlight=False):
			"""`query` is what helpdesk.search.search made of the words: `(%reset%|reset*) pass*`, or joined by `|` for any word."""
			words = list(dict.fromkeys(re.findall(r"[^\s()%|*]+", query)))
			found = ArticleIndex().find(words, any_word=" " not in query)
			docs = [
				frappe._dict(id=row["id"], subject=_bold(row["title"]), description=_bold(row["content"]))
				for row in found[start : start + page_length]
			]
			return frappe._dict(docs=docs, total=len(found), duration=0)

	return SarathiHelpdeskSearch


def _bold(text: str) -> str:
	"""Helpdesk expects RediSearch's <b> around a match."""
	return text.replace("<mark>", "<b>").replace("</mark>", "</b>")


def use_sqlite() -> None:
	"""before_request and before_job hook."""
	if not installed("helpdesk"):
		return
	import helpdesk.search as upstream

	if upstream.HelpdeskSearch.__name__ != "SarathiHelpdeskSearch":
		upstream.HelpdeskSearch = _sqlite_helpdesk_search(upstream.HelpdeskSearch)
