from collective.multilingual.interfaces import setLanguageIndependent
from collective.multilingual.utils import dottedName
from plone.app.testing import FunctionalTesting
from plone.app.testing import IntegrationTesting
from plone.app.testing import PloneSandboxLayer
from plone.autoform.interfaces import IFormFieldProvider
from zope import schema
from zope.configuration import xmlconfig
from zope.interface import Interface
from zope.interface import provider


@provider(IFormFieldProvider)
class ITestingBehavior(Interface):
    """A behavior with language independent and dependent fields."""

    code = schema.TextLine(title="Code", required=False)
    tags = schema.List(
        title="Tags",
        value_type=schema.TextLine(),
        required=False,
    )
    note = schema.TextLine(title="Note", required=False)


setLanguageIndependent(ITestingBehavior["code"], ITestingBehavior["tags"])

TESTING_BEHAVIOR_ZCML = """
<configure
    xmlns="http://namespaces.zope.org/zope"
    xmlns:plone="http://namespaces.plone.org/plone">
  <include package="plone.behavior" file="meta.zcml" />
  <plone:behavior
      name="collective.multilingual.testing"
      title="Multilingual testing behavior"
      provides="collective.multilingual.testing.ITestingBehavior"
      />
</configure>
"""


class Fixture(PloneSandboxLayer):
    def setUpZope(self, app, configurationContext):
        import collective.multilingual

        self.loadZCML(package=collective.multilingual)
        xmlconfig.string(TESTING_BEHAVIOR_ZCML, context=configurationContext)

    def setUpPloneSite(self, portal):
        self.applyProfile(portal, "collective.multilingual:default")

        # Make test user a content contributor.
        from plone.app.testing import setRoles
        from plone.app.testing import TEST_USER_ID

        setRoles(portal, TEST_USER_ID, ["Member", "Contributor"])

        self.setUpContentTypes(portal)
        self.setUpLanguages(portal)
        self.setUpContent(portal)

    def setUpContent(self, portal):
        from plone.dexterity.utils import createContentInContainer
        from plone.uuid.interfaces import IUUID

        # 1. Create front page:
        page = createContentInContainer(
            portal, "Item", id="front-page", title="Front page"
        )

        # 2. Create language folders /da and /de:
        danish = createContentInContainer(
            portal,
            "Container",
            id="da",
            language="da",
        )

        german = createContentInContainer(
            portal,
            "Container",
            id="de",
            language="de",
        )

        from plone.base.interfaces.siteroot import INavigationRoot
        from zope.interface import alsoProvides

        for site in (danish, german):
            alsoProvides(site, INavigationRoot)

        # 3. Create a Danish translation of the front page:
        createContentInContainer(
            danish,
            "Item",
            id="forside",
            title="Forside",
            translations=[str(IUUID(page))],
        )

        # 4. Create a folder in neutral language and a translation in
        #    Danish.
        folder1 = createContentInContainer(
            portal,
            "Container",
            id="folder",
        )

        # Note that there's something potentially confusing here (and
        # in (3) above): the ``translations`` relationship is actually
        # inverted in the object added event handler.
        createContentInContainer(
            danish,
            "Container",
            id="mappe",
            language="da",
            translations=[str(IUUID(folder1))],
        )

        # 5. Create a nested item (untranslated).
        createContentInContainer(
            folder1,
            "Item",
            id="item",
        )

        # 6. Create a nested, default item (untranslated).
        createContentInContainer(
            folder1,
            "Item",
            id="default-item",
        )

        # 7. Set default pages
        portal.setDefaultPage("front-page")
        danish.setDefaultPage("forside")
        folder1.setDefaultPage("default-item")

    def setUpLanguages(self, portal):
        # Add "Danish", "German" and "Spanish" as supported languages,
        # next to the default language "English".
        import plone.api

        plone.api.portal.set_registry_record(
            name="plone.available_languages", value=["en", "da", "de", "es"]
        )

    def setUpContentTypes(self, portal):
        from collective.multilingual.interfaces import IMultilingual
        from plone.app.content.interfaces import INameFromTitle
        from plone.app.dexterity.behaviors.metadata import IBasic
        from plone.app.dexterity.behaviors.metadata import IOwnership
        from plone.dexterity.fti import DexterityFTI

        bs = (
            dottedName(IBasic),
            dottedName(IMultilingual),
            dottedName(IOwnership),
            dottedName(INameFromTitle),
            dottedName(ITestingBehavior),
        )

        content_types = [
            ("Item", "Item", (), bs),
            ("Container", "Container", ("Item", "Container"), bs),
        ]

        # Set up Dexterity-based content types.
        for portal_type, klass, allowed_content_types, bs in content_types:
            fti = DexterityFTI(portal_type)
            fti.allowed_content_types = allowed_content_types
            fti.behaviors = bs
            fti.klass = "plone.dexterity.content." + klass
            # Adding the FTI to portal_types also registers it as local
            # IDexterityFTI utility (see plone.dexterity.fti.ftiAdded).
            portal.portal_types._setObject(portal_type, fti)


FIXTURE = Fixture()

INTEGRATION_TESTING = IntegrationTesting(
    bases=(FIXTURE,), name="MultilingualFixture:Integration"
)


FUNCTIONAL_TESTING = FunctionalTesting(
    bases=(FIXTURE,), name="MultilingualFixture:Functional"
)
