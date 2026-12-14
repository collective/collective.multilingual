from ..interfaces import getLanguageIndependent
from ..interfaces import ITranslationGraph
from ..testing import FUNCTIONAL_TESTING
from ..testing import INTEGRATION_TESTING
from ..testing import ITestingBehavior
from plone.app.dexterity.behaviors.metadata import IBasic
from plone.app.dexterity.behaviors.metadata import IOwnership
from plone.app.testing import setRoles
from plone.app.testing import SITE_OWNER_NAME
from plone.app.testing import SITE_OWNER_PASSWORD
from plone.app.testing import TEST_USER_ID
from plone.dexterity.utils import createContentInContainer
from plone.uuid.interfaces import IUUID
from zope.event import notify
from zope.lifecycleevent import ObjectModifiedEvent

import transaction
import unittest

LANGUAGE_INDEPENDENT = {"creators", "contributors", "rights", "code", "tags"}


class TestLanguageIndependentFields(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.page = self.portal["front-page"]
        self.forside = self.portal["da"]["forside"]

    def add_german_translation(self):
        return createContentInContainer(
            self.portal["de"],
            "Item",
            title="Startseite",
            translations=[IUUID(self.page)],
        )

    def edit(self, obj, **values):
        for name, value in values.items():
            iface = IOwnership if name in IOwnership else ITestingBehavior
            setattr(iface(obj), name, value)
        notify(ObjectModifiedEvent(obj))

    def test_marked_fields(self):
        # All fields of an interface can be marked, not only the last one.
        names = {field.__name__ for field in getLanguageIndependent(self.page)}
        self.assertEqual(names, LANGUAGE_INDEPENDENT)

    def test_is_language_independent(self):
        from ..browser.form import isLanguageIndependent

        self.assertTrue(isLanguageIndependent(IOwnership["creators"]))
        self.assertTrue(isLanguageIndependent(IOwnership["contributors"]))
        self.assertTrue(isLanguageIndependent(IOwnership["rights"]))
        self.assertTrue(isLanguageIndependent(ITestingBehavior["code"]))
        self.assertTrue(isLanguageIndependent(ITestingBehavior["tags"]))
        # Other fields of the same interfaces are not.
        self.assertFalse(isLanguageIndependent(ITestingBehavior["note"]))
        self.assertFalse(isLanguageIndependent(IBasic["title"]))

    def test_edit_propagates_to_translation(self):
        self.edit(
            self.page,
            creators=("alice",),
            contributors=("bob",),
            rights="CC-BY",
            code="X1",
            tags=["a", "b"],
            note="English note",
        )
        self.assertEqual(self.forside.creators, ("alice",))
        self.assertEqual(self.forside.contributors, ("bob",))
        self.assertEqual(self.forside.rights, "CC-BY")
        self.assertEqual(self.forside.code, "X1")
        self.assertEqual(self.forside.tags, ["a", "b"])
        # Language dependent fields are not propagated.
        self.assertIsNone(getattr(self.forside, "note", None))

    def test_edit_of_translation_propagates_to_whole_graph(self):
        german = self.add_german_translation()
        self.edit(self.forside, code="DA", rights="Dansk")
        for obj in (self.page, german):
            self.assertEqual(obj.code, "DA")
            self.assertEqual(obj.rights, "Dansk")

    def test_clearing_values_propagates(self):
        self.edit(self.page, code="X1", tags=["a"], rights="CC-BY")
        self.assertEqual(self.forside.code, "X1")
        self.edit(self.page, code=None, tags=[], rights="")
        self.assertIsNone(self.forside.code)
        self.assertEqual(self.forside.tags, [])
        self.assertEqual(self.forside.rights, "")

    def test_mutable_values_are_not_shared(self):
        self.edit(self.page, tags=["a"])
        self.assertEqual(self.forside.tags, ["a"])
        self.assertIsNot(self.forside.tags, self.page.tags)

    def test_translations_are_reindexed(self):
        self.edit(self.page, creators=("alice",))
        catalog = self.portal.portal_catalog
        brain = catalog.unrestrictedSearchResults(UID=IUUID(self.forside))[0]
        self.assertEqual(brain.Creator, "alice")

    def test_untranslated_content(self):
        item = self.portal["folder"]["item"]
        # Must not fail for content without translations.
        self.edit(item, code="X1")
        self.assertEqual(item.code, "X1")


class TestLanguageIndependentForms(unittest.TestCase):
    layer = FUNCTIONAL_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.page = self.portal["front-page"]
        self.forside = self.portal["da"]["forside"]

    def get_browser(self):
        from plone.testing.zope import Browser

        browser = Browser(self.layer["app"])
        browser.handleErrors = False
        browser.addHeader(
            "Authorization", f"Basic {SITE_OWNER_NAME}:{SITE_OWNER_PASSWORD}"
        )
        return browser

    def set_values(self, obj, **values):
        for name, value in values.items():
            setattr(obj, name, value)
        transaction.commit()

    def test_add_translation_prefills_language_independent_fields(self):
        self.set_values(
            self.page,
            code="X1",
            tags=["a", "b"],
            rights="CC-BY",
            note="English note",
        )
        browser = self.get_browser()
        browser.open(
            self.portal["de"].absolute_url()
            + f"/++add++Item?translation={IUUID(self.page)}&language=de"
        )
        form = browser.getForm(id="form")
        self.assertEqual(
            form.getControl(name="form.widgets.ITestingBehavior.code").value, "X1"
        )
        self.assertEqual(
            form.getControl(name="form.widgets.ITestingBehavior.tags").value.split(),
            ["a", "b"],
        )
        self.assertEqual(
            form.getControl(name="form.widgets.IOwnership.rights").value, "CC-BY"
        )
        # Language dependent fields are not prefilled.
        self.assertEqual(
            form.getControl(name="form.widgets.ITestingBehavior.note").value, ""
        )
        # Language independent fields are marked.
        self.assertIn("Code •", browser.contents)
        self.assertNotIn("Note •", browser.contents)

        form.getControl(name="form.widgets.IBasic.title").value = "Startseite"
        form.submit("Save")

        german = self.portal["de"]["startseite"]
        self.assertEqual(german.language, "de")
        self.assertEqual(german.code, "X1")
        self.assertEqual(german.tags, ["a", "b"])
        self.assertEqual(german.rights, "CC-BY")
        self.assertIsNone(getattr(german, "note", None))
        translations = dict(ITranslationGraph(self.page).getTranslations())
        self.assertEqual(translations["de"].getPhysicalPath(), german.getPhysicalPath())

    def test_normal_add_form_is_not_prefilled(self):
        self.set_values(self.page, code="X1")
        browser = self.get_browser()
        browser.open(self.portal["de"].absolute_url() + "/++add++Item")
        form = browser.getForm(id="form")
        self.assertEqual(
            form.getControl(name="form.widgets.ITestingBehavior.code").value, ""
        )
        form.getControl(name="form.widgets.IBasic.title").value = "Neu"
        form.submit("Save")
        new = self.portal["de"]["neu"]
        self.assertEqual(new.language, "de")
        self.assertFalse(getattr(new, "translations", None))
        self.assertEqual(ITranslationGraph(new).getTranslations(), [])

    def test_edit_form_clears_language_independent_field(self):
        self.set_values(self.page, code="X1")
        self.set_values(self.forside, code="X1")
        browser = self.get_browser()
        browser.open(self.page.absolute_url() + "/edit")
        form = browser.getForm(id="form")
        form.getControl(name="form.widgets.ITestingBehavior.code").value = ""
        form.submit("Save")
        self.assertIsNone(self.page.code)
        self.assertIsNone(self.forside.code)
