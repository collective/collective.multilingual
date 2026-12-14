Changes
=======

.. You should *NOT* be adding new change log entries to this file.
   You should create a file in the news directory instead.
   For helpful instructions, please see:
   https://github.com/plone/plone.releaser/blob/master/ADD-A-NEWS-ITEM.rst

.. towncrier release notes start

1.0.1 (2016-03-30)
------------------

- Fix issue where a widget that was updated multiple times would
  result in a circular translation reference.
  [malthe]

- Fix issue where translating _into_ the default language would ignore translated parents
  and place the new translation in the site root.
  [tmog]

- Always show "Clear..." and "This is a translation of..." menu items for context, even if context is a default page.
  [tmog]

- check to make sure we do not add multiple translations for one language. Even if one is neutral and the other is not.
  [tmog]

- Initial public release.
