# SB3 → GS → SB3 restoration optimizations

This document records the restoration fixes applied after compiling a
decompiled Goboscript project back to SB3.

## Scope

The changes are in `src/sb2gs/restore_layout.py`. They affect the final SB3
emitted by the build-and-restore workflow; they do not alter the source SB3
or the generated `.gs` program logic.

## 1. Preserve monitor updates after identifier cleanup

### Problem

Goboscript sanitizes some Scratch variable and list names into valid GS
identifiers, such as `_`, `_2`, and `_3`. Its compiled SB3 therefore uses new
variable/list IDs. The old restoration process copied the original monitor
records unchanged, leaving each monitor bound to the original ID instead of
the compiled one. A game could update a score variable correctly while its
on-stage monitor remained unchanged.

### Fix

The restorer now uses saved symbol metadata to map each original
variable/list ID to its Goboscript-emitted ID. It applies that mapping only to
monitor IDs. Compiled blocks and variable maps retain their generated IDs, so
the running program continues to use a consistent ID space. The monitor's
original display name and layout are retained.

## 2. Exclude orphaned generated assets

### Problem

The compiler writes assets referenced by generated costumes. The restorer
then replaces costume metadata and bytes with the original SB3 versions. If a
restored asset has a different `md5ext`, both versions were retained in the
archive, even though only one is referenced by `project.json`.

### Fix

After all target and costume restoration is complete, the restorer gathers
the `md5ext` values referenced by final costumes and sounds. It verifies that
every referenced asset is available, then writes only those resources to the
output SB3.

## Verification

For every output SB3, verify that:

- each resource in the archive is referenced by `project.json`;
- monitor IDs correspond to variables/lists in the compiled target; and
- initial target order, layer order, location, visibility, and current
  costume match the metadata captured from the source SB3.
