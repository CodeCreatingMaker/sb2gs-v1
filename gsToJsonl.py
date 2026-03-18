"""Convert GobosScript projects to JSONL format for LLM fine-tuning."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def extract_code_from_gs_files(project_dir: Path) -> list[dict[str, str]]:
    """
    Extract all .gs files from a GobosScript project.
    
    Args:
        project_dir: Path to the GobosScript project directory
        
    Returns:
        List of dictionaries with 'filename' and 'code' keys
    """
    code_items = []
    
    # Find all .gs files in the project
    for gs_file in sorted(project_dir.glob("*.gs")):
        try:
            with gs_file.open("r", encoding="utf-8") as f:
                code = f.read()
                code_items.append({
                    "filename": gs_file.name,
                    "code": code
                })
                logger.info(f"Extracted code from {gs_file.name}")
        except Exception as e:
            logger.error(f"Error reading {gs_file.name}: {e}")
    
    return code_items


def extract_config_info(project_dir: Path) -> dict[str, Any]:
    """
    Extract configuration from goboscript.toml.
    
    Args:
        project_dir: Path to the GobosScript project directory
        
    Returns:
        Dictionary with configuration info
    """
    config_file = project_dir / "goboscript.toml"
    config_info = {}
    
    if config_file.exists():
        try:
            with config_file.open("r", encoding="utf-8") as f:
                content = f.read()
                config_info["config"] = content
                logger.info(f"Extracted config from goboscript.toml")
        except Exception as e:
            logger.error(f"Error reading goboscript.toml: {e}")
    
    return config_info


def gs_project_to_jsonl(project_dir: Path, output_file: Path) -> int:
    """
    Convert a GobosScript project to JSONL format for LLM fine-tuning.
    
    Each line in the JSONL file contains:
    {
        "project_name": str,
        "file_type": str (e.g., "stage.gs", "sprite.gs"),
        "code": str,
        "config": str (optional)
    }
    
    Args:
        project_dir: Path to the GobosScript project directory
        output_file: Path to output JSONL file
        
    Returns:
        Number of JSONL entries written
    """
    project_name = project_dir.name
    code_items = extract_code_from_gs_files(project_dir)
    config_info = extract_config_info(project_dir)
    
    count = 0
    try:
        with output_file.open("w", encoding="utf-8") as f:
            # Write each code file as a JSONL entry
            for item in code_items:
                entry = {
                    "project_name": project_name,
                    "file_type": item["filename"],
                    "code": item["code"]
                }
                
                # Add config if available
                if config_info:
                    entry.update(config_info)
                
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
                count += 1
        
        logger.info(f"Wrote {count} entries to {output_file}")
    except Exception as e:
        logger.error(f"Error writing to {output_file}: {e}")
        raise
    
    return count


def main() -> None:
    """Command-line interface for gs-to-jsonl conversion."""
    import argparse
    import sys
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    parser = argparse.ArgumentParser(
        description="Convert GobosScript projects to JSONL format for LLM fine-tuning"
    )
    parser.add_argument("project_dir", type=Path, help="Path to GobosScript project directory")
    parser.add_argument("-o", "--output", type=Path, help="Output JSONL file path")
    
    args = parser.parse_args()
    
    project_dir = args.project_dir
    if not project_dir.is_dir():
        print(f"Error: {project_dir} is not a directory", file=sys.stderr)
        sys.exit(1)
    
    # Determine output file
    output_file = args.output or project_dir.parent / f"{project_dir.name}.jsonl"
    
    try:
        count = gs_project_to_jsonl(project_dir, output_file)
        print(f"Successfully converted {project_dir.name} to {output_file} ({count} entries)")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
