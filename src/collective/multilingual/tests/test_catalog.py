from ..testing import INTEGRATION_TESTING
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.dexterity.utils import createContentInContainer
from plone.uuid.interfaces import IUUID
from Products.CMFCore.utils import getToolByName

import unittest


class TestCatalogIndexing(unittest.TestCase):
    """Language and translations indexing.

    These tests do not use the browser layer, so the catalog patch which
    filters on the current language is not active.
    """

    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.catalog = getToolByName(self.portal, "portal_catalog")
        setRoles(self.portal, TEST_USER_ID, ["Manager"])

    def brain(self, obj):
        result = self.catalog.unrestrictedSearchResults(UID=IUUID(obj))
        self.assertEqual(len(result), 1)
        return result[0]

    def test_language_index_and_column(self):
        self.assertIn("Language", self.catalog.indexes())
        self.assertEqual(self.catalog.Indexes["Language"].meta_type, "FieldIndex")
        self.assertIn("Language", self.catalog.schema())
        self.assertIn("translations", self.catalog.indexes())
        self.assertIn("translations", self.catalog.schema())
        # The lowercase index and column of 1.0.x are not used anymore.
        self.assertNotIn("language", self.catalog.indexes())
        self.assertNotIn("language", self.catalog.schema())

    def test_language_metadata(self):
        self.assertEqual(self.brain(self.portal["da"]["forside"]).Language, "da")
        self.assertEqual(self.brain(self.portal["de"]).Language, "de")
        self.assertEqual(self.brain(self.portal["front-page"]).Language, "")

    def test_language_index(self):
        forside = self.portal["da"]["forside"]
        uids = [b.UID for b in self.catalog.unrestrictedSearchResults(Language="da")]
        self.assertIn(IUUID(forside), uids)
        uids = [b.UID for b in self.catalog.unrestrictedSearchResults(Language="de")]
        self.assertNotIn(IUUID(forside), uids)
        uids = [b.UID for b in self.catalog.unrestrictedSearchResults(Language="")]
        self.assertIn(IUUID(self.portal["front-page"]), uids)

    def test_new_content_inherits_and_indexes_language(self):
        obj = createContentInContainer(self.portal["da"], "Item", title="Ny side")
        self.assertEqual(obj.language, "da")
        self.assertEqual(self.brain(obj).Language, "da")

    def test_reindex_after_language_change(self):
        page = self.portal["front-page"]
        page.language = "de"
        page.reindexObject()
        brain = self.brain(page)
        self.assertEqual(brain.Language, "de")
        uids = [b.UID for b in self.catalog.unrestrictedSearchResults(Language="de")]
        self.assertIn(IUUID(page), uids)
        uids = [b.UID for b in self.catalog.unrestrictedSearchResults(Language="")]
        self.assertNotIn(IUUID(page), uids)

    def test_reindex_language_index_only(self):
        # Reindexing only the Language index must update the index, too.
        page = self.portal["front-page"]
        page.language = "da"
        page.reindexObject(idxs=["Language"])
        uids = [b.UID for b in self.catalog.unrestrictedSearchResults(Language="da")]
        self.assertIn(IUUID(page), uids)

    def test_translations_index(self):
        page = self.portal["front-page"]
        forside = self.portal["da"]["forside"]
        result = self.catalog.unrestrictedSearchResults(translations=IUUID(forside))
        self.assertEqual([b.UID for b in result], [IUUID(page)])
        self.assertEqual(set(self.brain(page).translations), {IUUID(forside)})


class TestUpgradeAndUninstall(unittest.TestCase):
    layer = INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.catalog = getToolByName(self.portal, "portal_catalog")
        self.setup = getToolByName(self.portal, "portal_setup")

    def simulate_legacy_catalog(self):
        """Set up the catalog like collective.multilingual 1.0.x did."""
        self.catalog.delIndex("Language")
        self.catalog.delColumn("Language")
        self.catalog.addIndex("language", "FieldIndex")
        self.catalog.addColumn("language")

    def test_profile_version(self):
        self.assertEqual(
            self.setup.getLastVersionForProfile("collective.multilingual:default"),
            ("1002",),
        )

    def test_upgrade_from_1001(self):
        from collective.multilingual.upgrades.v1002 import migrate_language_index

        self.simulate_legacy_catalog()
        # Upgrade step 1001 only added the index and column, empty.
        self.catalog.addIndex("Language", "FieldIndex")
        self.catalog.addColumn("Language")
        self.assertEqual(len(self.catalog.unrestrictedSearchResults(Language="da")), 0)

        migrate_language_index(self.portal)
        self.assert_migrated()

    def test_upgrade_from_1_0(self):
        # Run all upgrade steps like the add-ons control panel does.
        self.simulate_legacy_catalog()
        profile_id = "collective.multilingual:default"
        self.setup.setLastVersionForProfile(profile_id, "1.0")
        self.setup.upgradeProfile(profile_id)
        self.assertEqual(self.setup.getLastVersionForProfile(profile_id), ("1002",))
        self.assert_migrated()

    def assert_migrated(self):
        self.assertNotIn("language", self.catalog.indexes())
        self.assertNotIn("language", self.catalog.schema())
        self.assertIn("Language", self.catalog.indexes())
        self.assertIn("Language", self.catalog.schema())

        forside = self.portal["da"]["forside"]
        result = self.catalog.unrestrictedSearchResults(Language="da")
        self.assertIn(IUUID(forside), [b.UID for b in result])
        self.assertEqual({b.Language for b in result}, {"da"})
        result = self.catalog.unrestrictedSearchResults(UID=IUUID(forside))
        self.assertEqual(result[0].Language, "da")

    def test_upgrade_is_repeatable(self):
        from collective.multilingual.upgrades.v1002 import migrate_language_index

        migrate_language_index(self.portal)
        migrate_language_index(self.portal)
        self.assert_migrated()

    def test_uninstall_removes_indexes(self):
        self.setup.runAllImportStepsFromProfile(
            "profile-collective.multilingual:uninstall"
        )
        for name in ("Language", "translations"):
            self.assertNotIn(name, self.catalog.indexes())
            self.assertNotIn(name, self.catalog.schema())
