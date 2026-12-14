from ..interfaces import IMultilingual
from ..interfaces import isLanguageIndependent
from ..utils import copyValue
from plone.app.dexterity.behaviors.metadata import IDublinCore
from Products.CMFCore.utils import getToolByName
from z3c.form.interfaces import IValue
from z3c.form.interfaces import NO_VALUE
from zope.component import queryMultiAdapter
from zope.i18n import Message
from zope.i18nmessageid import MessageFactory
from zope.interface import implementer


@implementer(IValue)
def adaptGroupFormWidgetValue(context, request, form, field, widget):
    return queryMultiAdapter(
        (context, request, form.parentForm, field, widget), IValue, name="default"
    )


@implementer(IValue)
class ValueBase:
    def __init__(self, context, request, form, field, widget):
        self.context = context
        self.request = request
        self.field = field
        self.form = form
        self.widget = widget

    @property
    def catalog(self):
        return getToolByName(self.context, "portal_catalog")


class AddingLanguageIndependentValue(ValueBase):
    """Default values for add forms of translations.

    When a translation is added (with the ``translation`` and
    ``language`` request parameters), the translation reference, the
    language and the values of the language independent fields of the
    translation source are used as defaults.
    """

    def getTranslationUuid(self):
        return self.request.form.get("translation")

    def getLanguageId(self):
        return self.request.form.get("language")

    def getSource(self):
        uuid = self.getTranslationUuid()
        if not uuid:
            return None
        result = self.catalog.unrestrictedSearchResults(UID=uuid)
        if len(result) != 1:
            return None
        return result[0]._unrestrictedGetObject()

    def getDefault(self):
        # Like z3c.form does without this adapter.
        default = self.field.bind(self.context).default
        if default is None:
            return NO_VALUE
        return default

    def get(self):
        uuid = self.getTranslationUuid()
        if not uuid:
            return self.getDefault()

        if self.field is IMultilingual["translations"]:
            return [uuid]

        if self.field is IDublinCore["language"]:
            return self.getLanguageId() or self.getDefault()

        if isLanguageIndependent(self.field):
            source = self.getSource()
            adapter = None
            if source is not None:
                adapter = self.field.interface(source, None)
            if adapter is not None:
                try:
                    value = getattr(adapter, self.field.__name__)
                except AttributeError:
                    pass
                else:
                    return copyValue(value)

        return self.getDefault()


class LanguageIndependentWidgetLabel(ValueBase):
    """Mark the labels of language independent fields."""

    msgid = "${label} \u2022"
    marker = " \u2022"

    def get(self):
        label = self.widget.label

        if not isLanguageIndependent(self.field):
            return label

        if isinstance(label, Message):
            if label != self.msgid:
                label = MessageFactory(label.domain)(
                    self.msgid, mapping={"label": label}
                )
        elif isinstance(label, str) and not label.endswith(self.marker):
            label = label + self.marker

        return label
