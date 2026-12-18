# Changelog

## 1.2.0

### Minor Changes

- 990fc62: Options renamed to the names other Quartz plugins use: `frontmatterKey` is now `property` (Obsidian's name for a frontmatter key), and `hashLength` is now `idLength` (the length of the IDs in short links). The old names still work.

## 1.1.0

### Minor Changes

- cabfbde: Short links only for the notes you choose: with the new `optIn` option, only notes with `shortlink: true` (or an ID of their own) in their frontmatter get a short link; any other value gives a warning and no short link. Without it, `shortlink: false` now leaves a note out (it used to warn and keep the generated ID).

## 1.0.0

### Major Changes

- 56a040b: First release: a short link (`/s/<id>`) for every note. The ID is a hash of the note's source path in lowercase letters and digits, or set in its frontmatter (`shortlink:`). The redirects are written by alias-redirects. Each page gets a "Copy short link" button, a `<link rel="shortlink">` and a `shortPermalink` field in the content index. The build warns about colliding IDs, and while serving, redirects a note no longer has are removed.
