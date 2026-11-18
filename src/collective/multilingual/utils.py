from .interfaces import ISettings
from BTrees.Length import Length
from plone.registry.interfaces import IRegistry
from Products.CMFCore.utils import getToolByName
from zope.annotation.interfaces import IAnnotations
from zope.component import ComponentLookupError

import copy
import logging

logger = logging.getLogger("multilingual")

COUNTER = "collective.multilingual.counter"


def copyValue(value):
    """Copy mutable builtin containers.

    Values which are copied to other content items must not share
    mutable containers, otherwise changing one would change all.
    """
    if isinstance(value, (list, dict, set)):
        return copy.copy(value)
    return value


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
