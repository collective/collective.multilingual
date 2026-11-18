Packaging: Move package metadata to pyproject.toml and support only Plone 6.2.
Move the package metadata from setup.py to pyproject.toml (done with plone.meta setup-to-pyproject). Require Products.CMFPlone 6.2 and Python 3.11 or newer, list all directly used dependencies explicitly, register the add-on via plone.autoinclude and run the tests in CI against the Plone 6.2 constraints. [thet]
