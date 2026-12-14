from .interfaces import IMultilingual
from Acquisition import aq_base
from plone.indexer import indexer


@indexer(IMultilingual)
def TranslationsIndexer(obj):
    unwrapped = aq_base(obj)
    return set(getattr(unwrapped, "translations", ()) or ())


@indexer(IMultilingual)
def LanguageIndexer(obj):
    """Index the content language.

    Content without a language is indexed as language neutral (an empty
    string). ``None`` would not be indexed at all and such content would
    then never be found by language filtered catalog queries.
    """
    unwrapped = aq_base(obj)
    return getattr(unwrapped, "language", None) or ""
