# @quartz-community/short-permalinks

Short links for Quartz pages: every note also gets an address like `/s/k3x9a2bq` that redirects to it. Handy where a page's own address is long, such as notes with non-Latin names (`/日本語/c言語を学びたての人のための電卓自作` becomes `%E6%97%A5%E6%9C%AC…` when shared), and for QR codes, slides, posts with character limits or reading a link aloud.

- **Stable**: a note's ID is a hash of its file's path, so it stays the same across builds and edits. Moving or renaming the note changes it, unless you [keep it in the frontmatter](#keeping-a-short-link-when-a-note-moves).
- **Static**: the redirects are plain HTML pages, written by [alias-redirects](https://github.com/quartz-community/alias-redirects). No server or database involved.
- **Easy to find**: a "Copy short link" button on each page, a `<link rel="shortlink">` in its `<head>`, and a `shortPermalink` field in `static/contentIndex.json`.

## Installation

```bash
npx quartz plugin add @quartz-community/short-permalinks
```

It needs `@quartz-community/alias-redirects`, which is enabled in Quartz's default configuration, and Quartz 5.1 or later.

## Usage

```yaml title="quartz.config.yaml"
plugins:
  - source: "@quartz-community/short-permalinks"
    enabled: true
    options:
      prefix: s
      idLength: 8
    layout:
      position: beforeBody
      priority: 25
```

One plugin entry provides the transformer that gives each note its short link, the component with the copy button, and a check that warns about problems (see below). `options` takes the options of all three, and `layout` places the button: by default it sits below the date and reading time.

Set `baseUrl` in your configuration so the button copies the full address (`https://example.com/s/k3x9a2bq`) and `<link rel="shortlink">` is absolute.

## Configuration

| Option     | Type      | Default       | Description                                                                                                                        |
| ---------- | --------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `prefix`   | `string`  | `"s"`         | Folder the short links are in: `s` gives `/s/<id>`, `go/to` gives `/go/to/<id>`.                                                   |
| `idLength` | `number`  | `8`           | Length of the generated IDs, from `4` to `32`. Changing it changes every generated ID, so pick it before you share links.          |
| `property` | `string`  | `"shortlink"` | The property (frontmatter key) that turns a note's short link on or off, or sets its ID (see below). `""` ignores the frontmatter. |
| `optIn`    | `boolean` | `false`       | Only notes with `shortlink: true` (or an ID) in their frontmatter get a short link. Needs a `property`.                            |
| `showUrl`  | `boolean` | `false`       | Show the short link itself next to the copy button.                                                                                |

Before 1.2.0, `idLength` was called `hashLength` and `property` `frontmatterKey`. The old names still work.

## Which notes get one

By default every note gets a short link. To leave one out, set its `shortlink` property to `false`:

```yaml
---
shortlink: false
---
```

With `optIn: true`, it's the other way around: only notes that ask for a short link get one, with `shortlink: true` (a checkbox property in Obsidian) or with an ID of their own (see below). Any other value gives a warning and no short link, so a `shortlink` property your notes already use for something else (such as a URL) doesn't create short links. Use this when you only want to share a few notes by short link.

So there are three ways to use the plugin: disabled, every note (the default), or only the notes you choose (`optIn`).

## How IDs work

A note's ID is the SHA-256 hash of its path inside the content folder (e.g. `notes/My Note.md`), written with lowercase letters and digits. The path is Unicode-normalized first, so a name typed on macOS (which stores accents as separate characters) gives the same ID as on Windows or Linux. Lowercase only means an ID can't be mistyped by case, reads aloud well, and can't clash with another one on a case-insensitive file system or host.

Only notes get short links: folder pages, tag pages and pages generated from other files (`.canvas`, `.base`) don't, and neither do drafts or other notes your filters don't publish.

To look up a short link without the button, read `<link rel="shortlink">` in a page's source, or the `shortPermalink` field of its entry in `static/contentIndex.json`. In code, `shortPermalinkId(path, length)` from this package computes an ID.

### Keeping a short link when a note moves

Moving or renaming a note gives it a new ID, and the old short link stops working. To keep it, copy the old ID into the note's frontmatter before you move it:

```yaml
---
shortlink: k3x9a2bq
---
```

An ID in the frontmatter also gives the note a short link with `optIn`. You can also choose an ID yourself this way (`shortlink: my-talk` gives `/s/my-talk`): letters, digits, `-` and `_`. Quote an ID made of digits only (`shortlink: "0123"`), as YAML reads it as a number otherwise.

### Collisions

Two notes can get the same ID, though it's unlikely: with 8 characters there are 2.8 trillion IDs, and the chance that any two notes collide is about 1 in 50,000 for a site of 10,000 notes (1 in 500 for 100,000). The build warns when it happens, naming both notes; give one of them another ID in its frontmatter, or raise `idLength`. The build also warns when a short link is the address of a page, which keeps its page.

## Notes

- **Hosting**: `/s/<id>` is served from `s/<id>.html`, like every other page of a Quartz site.
- **While serving** (`quartz build --serve`), a short link a note no longer has (it moved, was renamed, deleted, or became a draft) is removed on the next rebuild.
- The short link is added to the note's aliases in `file.data.aliases`, which is how alias-redirects writes the redirect. It isn't added to the `aliases` frontmatter, so it doesn't show in the properties view or anywhere else frontmatter is shown.

## License

MIT
