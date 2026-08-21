from __future__ import annotations

import json
import logging
import re
import shutil
from typing import TYPE_CHECKING
from zipfile import ZipFile

from sb2gs.decompile_config import decompile_config

from . import costumes, syntax
from .decompile_sprite import Ctx, decompile_sprite
from .errors import Error
from .json_object import JSONObject

if TYPE_CHECKING:
    from pathlib import Path


logger = logging.getLogger(__name__)

_LAYOUT_PROPERTIES = (
    "x", "y", "size", "direction", "visible", "draggable",
    "rotationStyle", "currentCostume", "layerOrder", "volume",
)
_SCRIPT_HAT_OPCODES = {
    "event_whenflagclicked", "event_whenkeypressed", "event_whenthisspriteclicked",
    "event_whenbackdropswitchesto", "event_whengreaterthan", "event_whenbroadcastreceived",
    "control_start_as_clone", "procedures_definition",
}

_WINDOWS_INVALID_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1F]')
_WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
}


def _sanitize_windows_filename(name: str) -> str:
    sanitized = _WINDOWS_INVALID_CHARS_RE.sub("_", name).strip(" .")
    if not sanitized:
        sanitized = "sprite"
    if sanitized.upper() in _WINDOWS_RESERVED_NAMES:
        sanitized = f"_{sanitized}"
    return sanitized


def _make_unique_name(base_name: str, used_names: set[str]) -> str:
    candidate = base_name
    counter = 2
    while candidate in used_names:
        candidate = f"{base_name}_{counter}"
        counter += 1
    used_names.add(candidate)
    return candidate


def _plain(value: object) -> object:
    """Convert the parser's JSONObject tree back into JSON-compatible data."""
    if isinstance(value, JSONObject):
        return {key: _plain(item) for key, item in value._.items()}
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


def _block_references(value: object, block_ids: set[str]) -> set[str]:
    if isinstance(value, JSONObject):
        return _block_references(value._, block_ids)
    if isinstance(value, dict):
        return set().union(*(_block_references(item, block_ids) for item in value.values()), set())
    if isinstance(value, list):
        return set().union(*(_block_references(item, block_ids) for item in value), set())
    return {value} if isinstance(value, str) and value in block_ids else set()


def _orphan_blocks(target: JSONObject) -> dict[str, object]:
    """Keep loose editor stacks which Goboscript cannot represent as source."""
    blocks = target.blocks._
    block_ids = set(blocks)
    roots = [
        block_id for block_id, block in blocks.items()
        if isinstance(block, JSONObject)
        and block._.get("topLevel")
        and block._.get("parent") is None
        and block.opcode not in _SCRIPT_HAT_OPCODES
    ]
    required: set[str] = set()
    pending = roots[:]
    while pending:
        block_id = pending.pop()
        if block_id in required or block_id not in blocks or not isinstance(blocks[block_id], JSONObject):
            continue
        required.add(block_id)
        pending.extend(_block_references(blocks[block_id], block_ids) - required)
    return {block_id: _plain(blocks[block_id]) for block_id in required}


def _script_fingerprint(block_id: str, blocks: dict[str, object]) -> object:
    """Return an ID-independent representation of a Scratch script."""
    block = blocks[block_id]
    assert isinstance(block, JSONObject)

    def value_fingerprint(value: object) -> object:
        if isinstance(value, str) and value in blocks:
            return {"block": _script_fingerprint(value, blocks)}
        if isinstance(value, JSONObject):
            return {key: value_fingerprint(item) for key, item in value._.items()}
        if isinstance(value, dict):
            return {key: value_fingerprint(item) for key, item in value.items()}
        if isinstance(value, list):
            return [value_fingerprint(item) for item in value]
        return value

    return {
        "opcode": block.opcode,
        # Names and IDs are normalized by Goboscript; they are not needed to
        # distinguish the visual placement of two otherwise different stacks.
        "fields": {},
        "inputs": value_fingerprint(block.inputs),
        "next": _script_fingerprint(block.next, blocks) if block.next in blocks else None,
    }


def _script_layout(target: JSONObject) -> list[dict[str, object]]:
    blocks = target.blocks._
    layouts: list[dict[str, object]] = []
    for order, (block_id, block) in enumerate(blocks.items()):
        if not isinstance(block, JSONObject) or not block._.get("topLevel"):
            continue
        layouts.append({
            "fingerprint": _script_fingerprint(block_id, blocks),
            "x": block._.get("x", 0),
            "y": block._.get("y", 0),
            "order": order,
        })
    return layouts


def _write_sb3_metadata(
    project: JSONObject,
    assets_path: Path,
    output: Path,
    asset_names: list[str],
) -> None:
    """Preserve Scratch-only layout and costume data lost by Goboscript.

    Goboscript source has no representation for costume rotation centres.  Keep
    the original costume files and the target properties next to the GS files
    so a post-build step can faithfully restore them.
    """
    preserved_assets = output.joinpath(".sb3_original_assets")
    preserved_assets.mkdir(exist_ok=True)
    targets: list[dict[str, object]] = []
    for target in project.targets:
        properties = {
            key: _plain(target._[key])
            for key in _LAYOUT_PROPERTIES
            if key in target._
        }
        costumes_data = _plain(target.costumes)
        assert isinstance(costumes_data, list)
        symbols = {
            "variables": {
                syntax.identifier(value[0]): {"name": value[0], "id": symbol_id}
                for symbol_id, value in target.variables._.items()
            },
            "lists": {
                syntax.identifier(value[0]): {"name": value[0], "id": symbol_id}
                for symbol_id, value in target.lists._.items()
            },
        }
        targets.append({
            "name": target.name,
            "isStage": target.isStage,
            "properties": properties,
            "costumes": costumes_data,
            "variables": _plain(target.variables),
            "lists": _plain(target.lists),
            "symbols": symbols,
            "orphan_blocks": _orphan_blocks(target),
            "script_layout": _script_layout(target),
        })
    metadata = {
        "format": 6,
        "original_project": _plain(project),
        "original_asset_names": asset_names,
        "targets": targets,
        # Variable/list monitor placement and appearance are project-level
        # Scratch metadata and have no Goboscript equivalent.
        "monitors": _plain(project.monitors),
    }
    for asset_name in asset_names:
        source = assets_path.joinpath(asset_name)
        destination = preserved_assets.joinpath(asset_name)
        if source.is_file():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    with output.joinpath("sb3_layout_metadata.json").open("w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=2)


def decompile(input: Path, output: Path) -> None:
    assets_path = output.joinpath("assets")
    shutil.rmtree(output, ignore_errors=True)
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(input) as zf, zf.open("project.json") as f:
        project = json.load(f, object_hook=JSONObject)
        asset_names = [file.filename for file in zf.filelist if file.filename != "project.json"]
        for file in zf.filelist:
            if file.filename != "project.json":
                zf.extract(file, assets_path)
    stage = next(target for target in project.targets if target.isStage)
    sprites = [target for target in project.targets if not target.isStage]
    _write_sb3_metadata(project, assets_path, output, asset_names)

    ctx = Ctx(stage)
    with output.joinpath("stage.gs").open("w") as file:
        decompile_sprite(ctx)
        file.write(str(ctx))

    used_sprite_filenames: set[str] = {"stage"}
    fixed = set()
    for target in sprites:
        ctx = Ctx(target)
        for costume in target.costumes:
            costumes.fix_center(costume, assets_path.joinpath(costume.md5ext), fixed)

        sanitized_name = _sanitize_windows_filename(target.name)
        unique_name = _make_unique_name(sanitized_name, used_sprite_filenames)
        if unique_name != target.name:
            logger.info("Sanitized sprite filename '%s' -> '%s.gs'", target.name, unique_name)

        with output.joinpath(f"{unique_name}.gs").open("w") as file:
            decompile_sprite(ctx)
            file.write(str(ctx))
    decompile_config(project, output)
