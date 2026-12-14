from ..testing import FUNCTIONAL_TESTING

import unittest


class TestEvents(unittest.TestCase):
    layer = FUNCTIONAL_TESTING

    def test_inherit_language(self):
        page = self.layer["portal"]["da"]["forside"]
        self.assertEqual(page.language, "da")

    def test_copy_into_language_folder(self):
        folder = self.layer["portal"]["folder"]
        paste = folder.manage_copyObjects(["item"])
        target = self.layer["portal"]["da"]["mappe"]
        result = target.manage_pasteObjects(paste)
        self.assertEqual(len(result), 1)
        new_id = result[0]["new_id"]
        new_obj = target[new_id]
        from collective.multilingual.interfaces import ITranslationGraph

        graph = ITranslationGraph(new_obj)
        items = graph.getTranslations()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0][0], "")
        self.assertEqual(items[0][1].getPhysicalPath(), ("", "plone", "folder", "item"))
        new_obj.aq_parent.setDefaultPage(new_id)

    def test_copy_into_folder_of_another_language(self):
        # The copy is registered as the translation in the language of
        # the folder it is pasted into, so it has to take that language.
        source = self.layer["portal"]["da"]
        paste = source.manage_copyObjects(["forside"])
        target = self.layer["portal"]["de"]
        result = target.manage_pasteObjects(paste)
        new_obj = target[result[0]["new_id"]]
        self.assertEqual(new_obj.language, "de")

    def test_copy_into_same_folder(self):
        folder = self.layer["portal"]["folder"]
        paste = folder.manage_copyObjects(["item"])
        target = folder
        result = target.manage_pasteObjects(paste)
        self.assertEqual(len(result), 1)
        new_id = result[0]["new_id"]
        new_obj = target[new_id]
        from collective.multilingual.interfaces import ITranslationGraph

        graph = ITranslationGraph(new_obj)
        items = graph.getTranslations()
        self.assertEqual(len(items), 0)
