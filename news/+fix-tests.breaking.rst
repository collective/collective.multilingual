Packaging: Switch to PEP 420 native namespace packages.
Replace the pkg_resources-style namespace declaration of the collective namespace with a PEP 420 native namespace. The pkg_resources-based namespace no longer works with current setuptools and shadowed other PEP 420 collective.* packages like collective.monkeypatcher, which prevented the add-on from loading at all on Plone 6.2. [thet]
