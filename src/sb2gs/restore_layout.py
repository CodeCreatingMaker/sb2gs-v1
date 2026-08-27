"""Restore Scratch layout and costume metadata after a Goboscript build."""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def _read_metadata(project: Path) -> dict[str, object]:
    path = project / "sb3_layout_metadata.json"
    if not path.is_file():
        raise FileNotFoundError(f"layout metadata not found: {path}")
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if data.get("format") not in {1, 2, 3, 4, 5, 6}:
        raise ValueError("unsupported sb3 layout metadata format")
    return data


def _remap_block_references(value: object, remap: dict[str, str]) -> object:
    if isinstance(value, dict):
        return {key: _remap_block_references(item, remap) for key, item in value.items()}
    if isinstance(value, list):
        return [_remap_block_references(item, remap) for item in value]
    if isinstance(value, str):
        return remap.get(value, value)
    return value


def _restore_orphan_blocks(target: dict[str, object], saved: dict[str, object]) -> int:
    orphan_blocks = saved.get("orphan_blocks", {})
    if not isinstance(orphan_blocks, dict) or not orphan_blocks:
        return 0
    compiled_blocks = target.get("blocks")
    if not isinstance(compiled_blocks, dict):
        raise ValueError(f"compiled target has no block dictionary: {target.get('name')}")
    remap: dict[str, str] = {}
    for index, block_id in enumerate(orphan_blocks):
        candidate = f"sb2gs_orphan_{index}"
        suffix = 2
        while candidate in compiled_blocks or candidate in remap.values():
            candidate = f"sb2gs_orphan_{index}_{suffix}"
            suffix += 1
        remap[block_id] = candidate
    for old_id, block in orphan_blocks.items():
        compiled_blocks[remap[old_id]] = _remap_block_references(block, remap)
    return len(orphan_blocks)


def _script_fingerprint(block_id: str, blocks: dict[str, object]) -> object:
    block = blocks[block_id]
    assert isinstance(block, dict)

    def value_fingerprint(value: object) -> object:
        if isinstance(value, str) and value in blocks:
            return {"block": _script_fingerprint(value, blocks)}
        if isinstance(value, dict):
            return {key: value_fingerprint(item) for key, item in value.items()}
        if isinstance(value, list):
            return [value_fingerprint(item) for item in value]
        return value

    next_id = block.get("next")
    return {
        "opcode": block.get("opcode"),
        "fields": {},
        "inputs": value_fingerprint(block.get("inputs", {})),
        "next": _script_fingerprint(next_id, blocks) if next_id in blocks else None,
    }


def _restore_script_layout(target: dict[str, object], saved: dict[str, object]) -> dict[str, int]:
    layouts = saved.get("script_layout", [])
    blocks = target.get("blocks")
    if not isinstance(layouts, list) or not isinstance(blocks, dict):
        return {}
    positions: dict[str, list[dict[str, object]]] = defaultdict(list)
    unused: list[dict[str, object]] = []
    for layout in layouts:
        if not isinstance(layout, dict) or "fingerprint" not in layout:
            continue
        positions[json.dumps(layout["fingerprint"], sort_keys=True, separators=(",", ":"))].append(layout)
        unused.append(layout)
    restored_orders: dict[str, int] = {}
    for block_id, block in blocks.items():
        if not isinstance(block, dict) or not block.get("topLevel"):
            continue
        key = json.dumps(_script_fingerprint(block_id, blocks), sort_keys=True, separators=(",", ":"))
        candidates = positions.get(key)
        position = candidates.pop(0) if candidates else None
        if position is None:
            # Compilers can normalize literal types (for example "-1" to -1),
            # which makes a strict fingerprint differ.  Script declaration
            # order is retained, so use it as a safe fallback within the same
            # event-hat opcode.
            position = next(
                (
                    layout for layout in unused
                    if isinstance(layout.get("fingerprint"), dict)
                    and layout["fingerprint"].get("opcode") == block.get("opcode")
                ),
                None,
            )
        if position is None:
            continue
        if position in unused:
            unused.remove(position)
        block["x"] = position["x"]
        block["y"] = position["y"]
        order = position.get("order")
        if isinstance(order, int):
            restored_orders[block_id] = order
    return restored_orders


def _restore_symbols(
    target: dict[str, object],
    saved: dict[str, object],
    stage_symbols: dict[str, dict[str, dict[str, str]]],
) -> None:
    """Restore original variable/list labels and IDs after identifier cleanup."""
    variables = saved.get("variables")
    lists = saved.get("lists")
    if isinstance(variables, dict):
        target["variables"] = variables
    if isinstance(lists, dict):
        target["lists"] = lists

    saved_symbols = saved.get("symbols", {})
    local_variables = saved_symbols.get("variables", {}) if isinstance(saved_symbols, dict) else {}
    local_lists = saved_symbols.get("lists", {}) if isinstance(saved_symbols, dict) else {}
    variable_map = {**stage_symbols["variables"], **local_variables}
    list_map = {**stage_symbols["lists"], **local_lists}
    blocks = target.get("blocks", {})
    if not isinstance(blocks, dict):
        return
    for block in blocks.values():
        if not isinstance(block, dict):
            continue
        fields = block.get("fields", {})
        if not isinstance(fields, dict):
            continue
        for field_name, mapping in (("VARIABLE", variable_map), ("LIST", list_map)):
            field = fields.get(field_name)
            if not isinstance(field, list) or not field or not isinstance(field[0], str):
                continue
            original = mapping.get(field[0])
            if isinstance(original, dict):
                fields[field_name] = [original["name"], original["id"]]


def _compiled_symbol_ids(
    compiled_target: dict[str, object], saved_target: dict[str, object]
) -> dict[str, str]:
    """Map original variable/list IDs to the IDs emitted by Goboscript.

    Identifier cleanup can rename a variable (for example a non-ASCII name to
    ``_``), and Goboscript uses that cleaned identifier as its generated ID.
    Blocks intentionally retain the generated IDs, but monitor records must
    be updated as well or they display a stale value after restoration.
    """
    result: dict[str, str] = {}
    saved_symbols = saved_target.get("symbols", {})
    if not isinstance(saved_symbols, dict):
        return result
    for kind in ("variables", "lists"):
        symbols = saved_symbols.get(kind, {})
        compiled = compiled_target.get(kind, {})
        if not isinstance(symbols, dict) or not isinstance(compiled, dict):
            continue
        for cleaned_name, original in symbols.items():
            if not isinstance(cleaned_name, str) or not isinstance(original, dict):
                continue
            original_id = original.get("id")
            if not isinstance(original_id, str):
                continue
            compiled_id = next(
                (
                    item_id for item_id, item in compiled.items()
                    if item_id == cleaned_name
                    or (isinstance(item, list) and item and item[0] == cleaned_name)
                ),
                None,
            )
            if isinstance(compiled_id, str):
                result[original_id] = compiled_id
    return result


def restore_layout(project: Path, sb3: Path) -> None:
    """Restore target properties, original costumes, and costume asset bytes."""
    metadata = _read_metadata(project)
    preserved_assets = project / ".sb3_original_assets"
    if not sb3.is_file():
        raise FileNotFoundError(f"compiled sb3 not found: {sb3}")

    with ZipFile(sb3) as source:
        entries = {
            info.filename: source.read(info.filename)
            for info in source.infolist()
            if info.filename != "project.json"
        }
        compiled = json.loads(source.read("project.json"))

    original_targets = metadata["targets"]
    assert isinstance(original_targets, list)
    by_key = {
        (item["isStage"], item["name"]): item
        for item in original_targets
        if isinstance(item, dict)
    }
    stage_saved = next((item for item in original_targets if isinstance(item, dict) and item.get("isStage")), {})
    stage_saved_symbols = stage_saved.get("symbols", {}) if isinstance(stage_saved, dict) else {}
    stage_symbols = {
        "variables": stage_saved_symbols.get("variables", {}) if isinstance(stage_saved_symbols, dict) else {},
        "lists": stage_saved_symbols.get("lists", {}) if isinstance(stage_saved_symbols, dict) else {},
    }
    restored = 0
    for target in compiled.get("targets", []):
        saved = by_key.get((target.get("isStage", False), target.get("name")))
        if saved is None:
            continue
        properties = saved["properties"]
        costumes = saved["costumes"]
        assert isinstance(properties, dict)
        assert isinstance(costumes, list)
        target.update(properties)
        target["costumes"] = costumes
        for costume in costumes:
            if not isinstance(costume, dict):
                continue
            md5ext = costume.get("md5ext")
            if not isinstance(md5ext, str):
                continue
            asset = preserved_assets / md5ext
            if not asset.is_file():
                raise FileNotFoundError(f"preserved costume asset missing: {asset}")
            entries[md5ext] = asset.read_bytes()
        # Do not replace the compiler's variable/list IDs here. Goboscript
        # embeds them in both block fields and reporter-input primitives.
        # Replacing only target maps makes compiled scripts read empty values,
        # breaking cross-sprite state such as scroll_speed, level and gravity.
        script_orders = _restore_script_layout(target, saved)
        blocks = target.get("blocks")
        if isinstance(blocks, dict) and script_orders:
            # Object key order determines startup order for same-hat scripts.
            target["blocks"] = dict(sorted(
                blocks.items(),
                key=lambda item: script_orders.get(item[0], len(blocks)),
            ))
        _restore_orphan_blocks(target, saved)
        restored += 1

    if restored != len(original_targets):
        raise ValueError(f"restored {restored} of {len(original_targets)} original targets")

    # The compiler uses source-file order; restore Scratch target order for
    # deterministic layering and event scheduling without restoring blocks.
    compiled_by_key = {
        (target.get("isStage", False), target.get("name")): target
        for target in compiled.get("targets", [])
        if isinstance(target, dict)
    }
    compiled["targets"] = [
        compiled_by_key[(saved["isStage"], saved["name"])]
        for saved in original_targets
        if isinstance(saved, dict) and (saved["isStage"], saved["name"]) in compiled_by_key
    ]

    monitors = metadata.get("monitors")
    if isinstance(monitors, list):
        symbol_ids: dict[str, str] = {}
        for saved in original_targets:
            if not isinstance(saved, dict):
                continue
            target = compiled_by_key.get((saved["isStage"], saved["name"]))
            if isinstance(target, dict):
                symbol_ids.update(_compiled_symbol_ids(target, saved))
        compiled["monitors"] = [
            {**monitor, "id": symbol_ids.get(monitor.get("id"), monitor.get("id"))}
            if isinstance(monitor, dict)
            else monitor
            for monitor in monitors
        ]

    # The compiler initially writes assets referenced by its generated
    # costumes. Restoring the original costume metadata can change those
    # md5ext names, leaving generated files orphaned in the archive. Keep
    # precisely the resources referenced by the final project instead.
    referenced_assets: set[str] = set()
    for target in compiled["targets"]:
        if not isinstance(target, dict):
            continue
        for asset in [*target.get("costumes", []), *target.get("sounds", [])]:
            if isinstance(asset, dict) and isinstance(asset.get("md5ext"), str):
                referenced_assets.add(asset["md5ext"])
    missing_assets = referenced_assets.difference(entries)
    if missing_assets:
        raise FileNotFoundError(f"restored asset missing from archive: {sorted(missing_assets)[0]}")
    entries = {name: content for name, content in entries.items() if name in referenced_assets}

    with tempfile.NamedTemporaryFile(delete=False, suffix=".sb3", dir=sb3.parent) as temp_file:
        temporary = Path(temp_file.name)
    try:
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as output:
            output.writestr("project.json", json.dumps(compiled, ensure_ascii=False, separators=(",", ":")))
            for filename, content in entries.items():
                output.writestr(filename, content)
        shutil.move(temporary, sb3)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="GS project directory")
    parser.add_argument("sb3", type=Path, help="compiled SB3 to repair")
    args = parser.parse_args()
    restore_layout(args.project, args.sb3)
    print(f"Restored layout and costumes: {args.sb3}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
