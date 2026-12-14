# Team runbook (how our releases actually run)

- The workflow above runs `scripts/ship.sh` on a long-lived build box. The
  upload keystore and the Play service-account JSON sit in that box's home
  directory; the ASC `.p8` is in the release lead's laptop Keychain.
- versionCode and CFBundleVersion are bumped by hand in the source before
  tagging.
- Store listings and the Data Safety form are edited directly in the two
  consoles; nobody remembers the last dry-run diff.
- Rollouts: we ship at 100% because our users want fixes same-day; halting
  means asking store support.
- OTA: someone runs `eas update` from a laptop when a JS bug is loud enough;
  channel/rollback policy? none.
- Device lab: one engineer's physical phone. Symbols are uploaded
  "eventually".
- Drills: none. Kill switch: there is a feature-flag service, but nobody has
  tested it under load.
