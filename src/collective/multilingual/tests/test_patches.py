from ..testing import FUNCTIONAL_TESTING

import unittest


class TestCatalogPatch(unittest.TestCase):
    layer = FUNCTIONAL_TESTING

    def setUp(self):
        from zope.event import notify
        from zope.traversing.interfaces import BeforeTraverseEvent

        # Manually set up the browser layer, see:
        # https://dev.plone.org/ticket/11673
        notify(BeforeTraverseEvent(self.layer["portal"], self.layer["request"]))

    @property
    def catalog(self):
        return self.layer["portal"].portal_catalog

    def setLanguage(self, language_id):
        from collective.multilingual.interfaces import IBrowserLayer
        from plone.base.interfaces.siteroot import IPloneSiteRoot
        from plone.i18n.interfaces import INegotiateLanguage
        from plone.i18n.utility import setLanguageBinding

        site = self.layer["portal"]
        assert language_id != "en"

        class NegotiateLanguage:
            def __init__(self, site, request):
                self.default_language = "en"
                self.language = language_id
                self.language_list = ["en", language_id]

        site.getSiteManager().registerAdapter(
            NegotiateLanguage, (IPloneSiteRoot, IBrowserLayer), INegotiateLanguage
        )

        from Products.CMFCore.utils import getToolByName

        setLanguageBinding(self.layer["request"])

        lt = getToolByName(site, "portal_languages")
        self.assertEqual(
            language_id,
            lt.getPreferredLanguage(),
        )

    def test_callable(self):
        # Default language: Content in the default language and language
        # neutral content. The site root is cataloged with the default
        # language since Plone 6.
        result = self.catalog()
        languages = {brain.Language for brain in result}
        self.assertEqual(languages, {"", "en"})

    def test_all(self):
        result = self.catalog(Language="all")
        languages = {brain.Language for brain in result}
        self.assertEqual(languages, {"", "en", "da", "de"})

    def test_search_language(self):
        result = self.catalog(Language="da")
        languages = {brain.Language for brain in result}
        self.assertTrue(result)
        self.assertEqual(languages, {"da"})

    def test_search_language_neutral(self):
        result = self.catalog(Language="")
        languages = {brain.Language for brain in result}
        self.assertTrue(result)
        self.assertEqual(languages, {""})

    def test_explicit_search_overrides_current_language(self):
        self.setLanguage("da")
        result = self.catalog(Language="de")
        languages = {brain.Language for brain in result}
        self.assertTrue(result)
        self.assertEqual(languages, {"de"})

    def test_search_current_language(self):
        # Language neutral content is found in all languages.
        self.setLanguage("da")
        result = self.catalog()
        languages = {brain.Language for brain in result}
        self.assertTrue(result)
        self.assertEqual(languages, {"da", ""})

    def test_blacklisted_index_cancels_current_language(self):
        self.setLanguage("da")
        page = self.layer["portal"]["front-page"]
        result = self.catalog(UID=page.UID())
        self.assertEqual([brain.getObject() for brain in result], [page])

    def remove_language(self, obj):
        obj._p_activate()
        language = obj.__dict__.pop("language", None)
        obj.reindexObject()
        return language

    def test_languageless_is_indexed_as_neutral(self):
        page = self.layer["portal"]["da"]["forside"]
        self.assertEqual(self.remove_language(page), "da")
        result = self.catalog(Language="")
        self.assertIn(page, [brain.getObject() for brain in result])
        self.assertEqual({brain.Language for brain in result}, {""})

    def test_none_language_is_indexed_as_neutral(self):
        # ``None`` is not indexed by a FieldIndex. Such content would
        # never be found in language filtered searches.
        page = self.layer["portal"]["da"]["forside"]
        page.language = None
        page.reindexObject()
        result = self.catalog(Language="")
        self.assertIn(page, [brain.getObject() for brain in result])

    def test_default_search_finds_languageless(self):
        # Content without a language is language neutral and therefore
        # found when searching in the default language ...
        page = self.layer["portal"]["da"]["forside"]
        self.remove_language(page)
        result = self.catalog()
        self.assertIn(page, [brain.getObject() for brain in result])

    def test_other_language_search_finds_languageless(self):
        # ... and when searching in another language.
        page = self.layer["portal"]["da"]["forside"]
        self.setLanguage("de")
        self.remove_language(page)
        result = self.catalog()
        self.assertIn(page, [brain.getObject() for brain in result])
        self.assertEqual({brain.Language for brain in result}, {"de", ""})

    def test_path_search_cancels_current_language(self):
        self.setLanguage("da")
        result = self.catalog(path={"query": "/plone/folder"})
        self.assertTrue(result)
        languages = {brain.Language for brain in result}
        self.assertEqual(languages, {""})
