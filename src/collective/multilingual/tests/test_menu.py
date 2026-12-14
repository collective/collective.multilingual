from ..testing import INTEGRATION_TESTING

import unittest


def extract_langs(items):
    """Extract the language identifiers of the "translate into" actions.

    The titles contain the (localized) language name and additional
    text, e.g. to inform a user that the language folder has not yet
    been set up. So we use the action ids instead.
    """
    prefix = "translate_into_"
    ids = [item["extra"]["id"] for item in items]
    return {id_[len(prefix) :] for id_ in ids if id_.startswith(prefix)}


def extract_actions(items):
    return {item["extra"]["id"]: item["action"] for item in items}


class TestMenu(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def make_one(self, context):
        from collective.multilingual.browser.menu import TranslateMenu

        return TranslateMenu(context, self.layer["request"])

    def make_items(self, context):
        menu = self.make_one(context)
        return menu.getMenuItems(context, self.layer["request"])

    def test_portal(self):
        items = self.make_items(self.layer["portal"])
        self.assertEqual(items, [])

    def test_page_in_neutral_language(self):
        items = self.make_items(self.layer["portal"]["front-page"])
        self.assertEqual(extract_langs(items), {"de", "da", "es"})

    def test_page_in_other_language(self):
        items = self.make_items(self.layer["portal"]["da"]["forside"])
        self.assertEqual(extract_langs(items), {"de", "en", "es"})

    def test_default_page_in_folder_with_translation(self):
        page = self.layer["portal"]["folder"]["default-item"]
        items = self.make_items(page)
        actions = extract_actions(items)
        self.assertTrue("/mappe/++add++Item" in actions["translate_into_da"])
        from plone.uuid.interfaces import IUUID

        self.assertTrue(IUUID(page) in actions["translate_into_da"])

    def test_default_page_in_folder_without_translation(self):
        # A default page is translated itself, not its parent folder
        # (see the "Always show Clear..." change in 1.0.1). Without a
        # translation of the parent folder, the translation is added to
        # the language folder.
        from collective.multilingual.interfaces import ITranslationGraph

        folder = self.layer["portal"]["folder"]
        ITranslationGraph(folder).clear()
        folder.reindexObject()
        page = folder["default-item"]
        items = self.make_items(page)
        actions = extract_actions(items)
        self.assertIn("/plone/da/++add++Item?", actions["translate_into_da"])
        from plone.uuid.interfaces import IUUID

        self.assertIn(IUUID(page), actions["translate_into_da"])

    def test_translation_as_default_page_in_folder_with_translation(self):
        page = self.layer["portal"]["da"]["forside"]
        items = self.make_items(page)
        actions = extract_actions(items)
        self.assertTrue("translate_into_da" not in actions)
        self.assertTrue("/plone/front-page" in actions["translate_into_en"])
        self.assertTrue("/plone/de/++add++Item" in actions["translate_into_de"])
        from plone.uuid.interfaces import IUUID

        self.assertTrue(IUUID(page) in actions["translate_into_de"])
