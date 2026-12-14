from .interfaces import getLanguageIndependent
from .interfaces import ITranslationGraph
from .utils import copyValue
from .utils import getPersistentTranslationCounter
from .utils import logger
from Acquisition import aq_base
from plone.base.defaultpage import check_default_page_via_view
from plone.base.defaultpage import get_default_page
from plone.base.interfaces.siteroot import IPloneSiteRoot
from plone.uuid.interfaces import IUUID
from Products.CMFCore.utils import getToolByName
from zope.globalrequest import getRequest
from zope.lifecycleevent import modified
from zope.schema.interfaces import ValidationError


def objectAddedEvent(context, event):
    """Handle event that translation was added.

    By convention, when a translation is created, its ``translations``
    attribute is set to a list with a single item, which is the
    translation source.

    In this event handler, we simply reverse that relationship.
    """

    container = event.newParent

    # If we're copying an item, than we can expect a volatile
    # attribute to contain a reference to the original item. This
    # information is turned into a translation reference below.
    try:
        uuid, language = context._v_multilingual_copy
    except AttributeError:
        is_copy = False
        translations = getattr(aq_base(context), "translations", None)
        if translations:
            uuid = list(translations)[0]
            del context.translations
        else:
            uuid = None
    else:
        # The Plone site root is a special case, because it always has
        # a language setting, so the check below won't work.
        if IPloneSiteRoot.providedBy(container):
            return

        # If we're copying the item into the same language, then we do
        # nothing.
        if language == getattr(aq_base(container), "language"):
            return

        is_copy = True

    # Inherit the language of the container to which the item is
    # added. A copy pasted into a folder of another language is
    # registered below as the translation in that language, so it
    # takes that language instead of keeping the one of its source.
    if not IPloneSiteRoot.providedBy(container):
        container_language = aq_base(container).language
        if not context.language or (is_copy and container_language):
            context.language = container_language

    catalog = getToolByName(container, "portal_catalog")
    result = catalog(UID=uuid)
    if len(result) != 1:
        return

    parent = result[0].getObject()
    if not is_copy and parent.creation_date >= context.creation_date:
        logger.warn(
            "parent {!r} is newer than translation {!r}.".format(
                uuid, str(IUUID(context))
            )
        )

    # If the item being copied or translated was a default page, apply
    # the same setting to this item, relative to its container.
    if get_default_page(container) is None:
        if check_default_page_via_view(parent, getRequest()):
            objectId = context.getId()
            container.setDefaultPage(objectId)
            modified(container)

    # If this item is being copied into a language folder, make sure
    # we unregister an existing translation.
    if is_copy:
        for language, obj in ITranslationGraph(parent).getTranslations():
            if language == container.language:
                ITranslationGraph(obj).unregisterTranslation(parent)

    # Now, append the translation to the source item's list.
    wrapped = context.__of__(container)
    ITranslationGraph(wrapped).registerTranslation(parent)
    modified(parent)

    # For technical reasons, we need to invalidate the counter
    # explicitly because the item being added might not yet be
    # catalogued.
    getPersistentTranslationCounter(parent).change(1)


def objectModifiedEvent(context, event):
    """Handle event that content was modified.

    We need to copy language-independent fields to other content items
    in the translation graph.
    """

    translations = ITranslationGraph(context).getTranslations()
    items = [record[1] for record in translations if record[1] is not None]
    if not items:
        return

    for item in items:
        if context.portal_type != item.portal_type:
            logger.warning(
                "Target item (%s) is not the same type as the source item (%s). "
                "Copying language independent fields might fail.",
                item.portal_type,
                context.portal_type,
            )

    modified_items = set()
    for field in getLanguageIndependent(context):
        name = field.__name__
        adapter = field.interface(context, None)
        if adapter is None:
            continue

        try:
            value = getattr(adapter, name)
        except AttributeError:
            continue

        for item in items:
            target = field.interface(item, None)
            if target is None:
                # Do not break, if adapter cannot be found.
                # This can happen when the target item is not the same type
                # like the source item.
                continue
            try:
                setattr(target, name, copyValue(value))
            except ValidationError as exc:
                logger.warning(exc)
            else:
                modified_items.add(item)

    # Update the catalog. We do not notify modified events for the
    # translations, as these would copy the values again.
    for item in modified_items:
        item.reindexObject()


def objectRemovedEvent(context, event):
    """Handle event that content was removed.

    We need to remove the translation from its translation graph (if
    applicable).
    """

    container = event.oldParent
    wrapped = context.__of__(container)
    obj = ITranslationGraph(wrapped).detach()
    if obj is not None:
        modified(obj)


def objectCopiedEvent(context, event):
    """Handle event that content was copied."""

    context._v_multilingual_copy = (
        IUUID(event.original),
        getattr(
            aq_base(event.original),
            "language",
        ),
    )

    # Copies never have translations!
    context.__dict__.pop("translations", None)
