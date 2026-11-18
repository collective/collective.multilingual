from .interfaces import ISettings
from BTrees.Length import Length
from plone.registry.interfaces import IRegistry
from Products.CMFCore.utils import getToolByName
from zope.annotation.interfaces import IAnnotations
from zope.component import ComponentLookupError

import logging


logger = logging.getLogger("multilingual")

COUNTER = "collective.multilingual.counter"


def dottedName(interface):
    return f"{interface.__module__}.{interface.__name__}"


def getObjectByuuid(context, uuid):
    catalog = getToolByName(context, "portal_catalog")
    result = catalog(UID=uuid)

    if len(result) != 1:
        return

    return result[0].getObject()


def getPersistentTranslationCounter(self):
    site = getToolByName(self, "portal_url").getPortalObject()
    annotations = IAnnotations(site)
    try:
        length = annotations[COUNTER]
    except KeyError:
        length = annotations[COUNTER] = Length()

    return length


def getSettings(site):
    registry = site.getSiteManager().getUtility(IRegistry)

    try:
        return registry.forInterface(ISettings)
    except Exception:
        logger.exception("Could not get the collective.multilingual settings.")
        raise ComponentLookupError(ISettings)
