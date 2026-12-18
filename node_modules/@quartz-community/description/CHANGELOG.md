# Changelog

## 1.0.4

### Patch Changes

- 421bdeb: Words in raw HTML tables and around `<br>` no longer run together in the search index and descriptions: `<td>one</td><td>two</td>` and `one<br>two` used to become "onetwo", which search couldn't find. A line break now separates block elements and `<br>` from their neighbours where nothing did. Markdown tables were already indexed cell by cell.

## 1.0.3

### Patch Changes

- 1e3dde8: A frontmatter `description` that YAML reads as a number, date or list (`description: 2024`, `description: [a, b]`) is now used as text ("2024", "a, b") instead of failing the page.

## 1.0.2

### Patch Changes

- c611c38: Bundles `@quartz-community/utils` 1.1.0: a short wikilink to an Obsidian folder note (`[[Topic]]` for `Topic/Topic.md`) reaches the folder page, and anchors to headings use the same slug as heading ids. `github-slugger` is no longer a dependency of this plugin.

## 1.0.1

### Patch Changes

- 0182762: The manifest declares what the plugin provides and uses (`quartz.capabilities`): it provides page descriptions and text, and optionally uses parsed frontmatter (for `description` / `socialDescription`). Quartz 5.1+ uses this to report missing providers at build time; older versions ignore the field.

## 1.0.0

### Major Changes

- Stable 1.0 release. All `@quartz-community/*` dependencies now use `^1.0.0` ranges.

  Pre-1.0 caret ranges pinned the minor version (`^0.2.1` means `>=0.2.1 <0.3.0`), so
  published fixes to shared packages could never be resolved by dependents. Moving the
  ecosystem to 1.0 makes caret ranges behave conventionally.

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial Quartz community plugin template.
