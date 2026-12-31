# SPDX-License-Identifier: AGPL-3.0-only
"""Bench tests of article_search.py: Helpdesk's own search functions, on a site whose Redis has no search module (P8-23).

`bench --site <suite site> run-tests --module sarathi_agpl_adapter.tests.test_article_search`
"""

import os

import frappe
from frappe.tests import IntegrationTestCase


def names(rows) -> list[str]:
	return [row["name"].split("#")[0] for row in rows]


class TestArticleSearch(IntegrationTestCase):
	def setUp(self):
		if "helpdesk" not in frappe.get_installed_apps():
			self.skipTest("Helpdesk is not installed")
		from helpdesk.test_utils import make_article_category

		frappe.set_user("Administrator")
		self.addCleanup(self.remove_index)
		self.addCleanup(frappe.db.rollback)
		self.addCleanup(frappe.set_user, "Administrator")
		for hook in frappe.get_hooks("before_request", app_name="sarathi_agpl_adapter"):
			frappe.call(hook)
		self.build()
		self.category = make_article_category(f"Search {frappe.generate_hash(length=6)}").name

	def remove_index(self):
		path = frappe.get_site_path("helpdesk_articles.db")
		if os.path.exists(path):
			os.unlink(path)

	def build(self):
		from helpdesk.search import build_index

		build_index()

	def article(
		self, title="Quagga care", content="<h2>Food</h2><p>Give the quagga fresh hay.</p>", **values
	):
		from helpdesk.test_utils import make_article

		return make_article(title=title, category=self.category, content=content, **values)

	def search(self, query):
		from helpdesk.api.knowledge_base import search_articles

		return search_articles(query)

	def test_an_article_is_found_by_a_word_in_its_text_with_the_word_marked(self):
		name = self.article()
		[row] = self.search("hay")
		self.assertEqual(row["name"], name)
		self.assertEqual(row["title"], "Quagga care")
		self.assertIn("<mark>hay</mark>", row["excerpt"])

	def test_an_edit_is_found_at_once_and_the_old_words_are_gone(self):
		name = self.article()
		doc = frappe.get_doc("HD Article", name)
		doc.content = "<p>Thylacine</p>"
		doc.save()
		self.assertEqual(names(self.search("thylacine")), [name])
		self.assertEqual(self.search("hay"), [])

	def test_a_draft_is_not_found_until_it_is_published(self):
		name = self.article(status="Draft")
		self.assertEqual(self.search("quagga"), [])
		doc = frappe.get_doc("HD Article", name)
		doc.status = "Published"
		doc.save()
		self.assertEqual(names(self.search("quagga")), [name])

	def test_a_deleted_article_is_not_found(self):
		name = self.article()
		other = self.article(title="Another quagga")
		frappe.delete_doc("HD Article", name)
		self.assertEqual(names(self.search("quagga")), [other])

	def test_a_visitor_finds_only_public_articles_even_behind_many_private_ones(self):
		frappe.db.set_single_value("HD Settings", "public_knowledge_base", 1)
		for number in range(6):
			self.article(title=f"Quagga {number}", content="<p>quagga quagga</p>", visibility="Private")
		public = self.article(title="Animals")
		frappe.set_user("Guest")
		self.assertEqual(names(self.search("quagga")), [public])

	def test_index_entries_of_articles_that_are_gone_do_not_hide_the_real_one(self):
		"""A cancelled save, or a restored backup, leaves such entries."""
		frappe.db.savepoint("before_the_ghosts")
		for number in range(6):
			self.article(title=f"Quagga {number}", content="<p>quagga quagga quagga</p>")
		frappe.db.rollback(save_point="before_the_ghosts")
		name = self.article(title="Animals")
		self.assertEqual(names(self.search("quagga")), [name])

	def test_a_question_is_matched_on_the_words_that_matter(self):
		name = self.article()
		self.assertEqual(names(self.search("How do I give the quagga hay?")), [name])

	def test_a_word_that_is_still_being_typed_is_found(self):
		name = self.article()
		self.assertEqual(names(self.search("quagga fre")), [name])

	def test_an_article_in_hindi_is_found(self):
		name = self.article(title="पासवर्ड कैसे बदलें", content="<p>सेटिंग्स खोलें</p>")
		self.assertEqual(names(self.search("पासवर्ड")), [name])
		self.assertEqual(names(self.search("सेटिंग्स खोलें")), [name])

	def test_a_plural_or_a_small_typing_error_still_finds_the_article(self):
		name = self.article()
		self.build()
		self.assertEqual(names(self.search("quaggas")), [name])
		self.assertEqual(names(self.search("quaga")), [name])

	def test_the_helpdesk_jobs_run_without_an_error(self):
		from helpdesk.search import build_index_if_not_exists, update_article_indexes

		name = self.article()
		build_index_if_not_exists()
		update_article_indexes([name])
		self.build()
		self.assertEqual(names(self.search("quagga")), [name])

	def test_related_articles_are_suggested_on_a_ticket(self):
		from helpdesk.api.article import get_related

		name = self.article()
		self.assertEqual(names(get_related("Quagga hay")), [name])

	def test_a_whole_sentence_falls_back_to_its_nouns(self):
		from nltk import data

		try:
			data.find("corpora/brown.zip")
		except LookupError:
			self.skipTest("Helpdesk has not downloaded its language data on this site")
		name = self.article()
		self.assertEqual(names(self.search("Yesterday my quagga refused every meal")), [name])

	def test_an_article_with_more_of_the_words_in_its_title_comes_first(self):
		self.article(title="Animals", content="<p>quagga hay</p>")
		best = self.article(title="Quagga hay")
		self.assertEqual(names(self.search("quagga hay"))[0], best)

	def test_text_that_looks_like_html_stays_text(self):
		self.article(content="<p>quagga &lt;img src=x onerror=alert(1)&gt;</p>")
		[row] = self.search("quagga")
		self.assertNotIn("<img", row["excerpt"])

	def test_before_the_first_build_nothing_is_found_and_nothing_breaks(self):
		self.article()
		self.remove_index()
		self.assertEqual(self.search("quagga"), [])
