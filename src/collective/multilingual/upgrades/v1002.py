from ..patches import LANGUAGE_INDEX_NAME
from Products.CMFCore.utils import getToolByName

import logging


logger = logging.getLogger("collective.multilingual.upgrades")

# Index and metadata column used by collective.multilingual 1.0.x.
LEGACY_LANGUAGE_INDEX_NAME = "language"


def migrate_language_index(context):
    """Migrate to the ``Language`` catalog index and metadata column.

    collective.multilingual 1.0.x indexed the content language in a
    lowercase ``language`` index and metadata column. The upgrade step
    to 1001 added the ``Language`` index and column, but did not remove
    the old ones and did not index the existing content. So the new index
    and column stayed empty until the content was reindexed.

    This step can be run multiple times.
    """
    catalog = getToolByName(context, "portal_catalog")

    if LEGACY_LANGUAGE_INDEX_NAME in catalog.indexes():
        catalog.delIndex(LEGACY_LANGUAGE_INDEX_NAME)
        logger.info("Removed legacy %r index.", LEGACY_LANGUAGE_INDEX_NAME)

    if LEGACY_LANGUAGE_INDEX_NAME in catalog.schema():
        catalog.delColumn(LEGACY_LANGUAGE_INDEX_NAME)
        logger.info("Removed legacy %r metadata column.", LEGACY_LANGUAGE_INDEX_NAME)

    if LANGUAGE_INDEX_NAME not in catalog.indexes():
        catalog.addIndex(LANGUAGE_INDEX_NAME, "FieldIndex")
        logger.info("Added %r index.", LANGUAGE_INDEX_NAME)

    if LANGUAGE_INDEX_NAME not in catalog.schema():
        catalog.addColumn(LANGUAGE_INDEX_NAME)
        logger.info("Added %r metadata column.", LANGUAGE_INDEX_NAME)

    # Index the language and update the metadata of all content. Note:
    # Plone returns no results for empty catalog queries, so we need to
    # get all cataloged paths from the catalog itself.
    portal = getToolByName(context, "portal_url").getPortalObject()
    paths = [brain.getPath() for brain in catalog.getAllBrains()]
    total = len(paths)
    logger.info("Reindexing the %r index of %d items.", LANGUAGE_INDEX_NAME, total)
    for num, path in enumerate(paths, 1):
        obj = portal.unrestrictedTraverse(path, None)
        if obj is None:
            logger.warning("Could not get object at %s.", path)
            continue
        catalog.catalog_object(
            obj, path, idxs=[LANGUAGE_INDEX_NAME], update_metadata=True
        )
        if num % 1000 == 0:
            logger.info("Reindexed %d of %d items.", num, total)
    logger.info("Reindexed the %r index.", LANGUAGE_INDEX_NAME)
