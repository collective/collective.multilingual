Plone 6: Fix runtime compatibility issues.
Do not show the translate menu on the Plone site root, which is a Dexterity item since Plone 6 but has no translation graph. Link the supported languages notice to the language control panel instead of the removed portal_languages ZMI form. Use urllib.parse instead of six. [thet]
