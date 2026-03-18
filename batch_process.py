"""Batch process multiple .sb3 files to GobosScript projects and convert to JSONL."""

from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path
from typing import Optional
from sb2gs.decompile import decompile

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False) -> None:
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


def find_sb3_files(directory: Path) -> list[Path]:
    """
    Find all .sb3 files in a directory (recursively).
    
    Args:
        directory: Directory to search
        
    Returns:
        List of paths to .sb3 files
    """
    if not directory.is_dir():
        raise ValueError(f"{directory} is not a directory")
    
    # Search recursively
    sb3_files = list(directory.rglob("*.sb3"))
    logger.info(f"Found {len(sb3_files)} .sb3 files in {directory}")
    
    return sorted(sb3_files)


def convert_sb3_to_gs(sb3_file: Path, output_dir: Optional[Path] = None, overwrite: bool = False, verify: bool = False) -> Optional[Path]:
    """
    Convert a single .sb3 file to GobosScript project using sb2gs.
    
    Args:
        sb3_file: Path to .sb3 file
        output_dir: Output directory (defaults to same as input)
        overwrite: Whether to overwrite existing output
        verify: Whether to verify the output using goboscript
        
    Returns:
        Path to the generated GobosScript project directory, or None if failed
    """
    if not sb3_file.exists() or not sb3_file.suffix == ".sb3":
        logger.error(f"Invalid sb3 file: {sb3_file}")
        return None
    
    # Determine output path
    if output_dir is None:
        output_dir = sb3_file.parent
    
    gs_dir = output_dir / sb3_file.stem
    
    logger.info(f"Converting {sb3_file.name} to GobosScript...")
    
    try:
        # Check if output exists
        if gs_dir.exists():
            if not overwrite:
                logger.error(f"Output directory already exists: {gs_dir}")
                logger.error("Use -overwrite flag to overwrite existing files")
                return None
            else:
                # Remove existing directory
                import shutil
                shutil.rmtree(gs_dir)
                logger.info(f"Removed existing directory: {gs_dir}")
        
        # Directly call decompile function
        decompile(sb3_file, gs_dir)
        
        if verify:
            from sb2gs.verify import verify as verify_gs
            verify_gs(gs_dir)
        
        logger.info(f"Successfully converted {sb3_file.name} to {gs_dir.name}")
        return gs_dir
            
    except Exception as e:
        logger.error(f"Error converting {sb3_file.name}: {e}")
        return None


def convert_gs_to_jsonl(gs_dir: Path, output_file: Optional[Path] = None) -> Optional[Path]:
    """
    Convert a GobosScript project to JSONL format using gsToJsonl.
    
    Args:
        gs_dir: Path to GobosScript project directory
        output_file: Output JSONL file path (defaults to gs_dir.name.jsonl in parent)
        
    Returns:
        Path to the generated JSONL file, or None if failed
    """
    if not gs_dir.is_dir():
        logger.error(f"Invalid GobosScript directory: {gs_dir}")
        return None
    
    # Determine output path
    if output_file is None:
        output_file = gs_dir.parent / f"{gs_dir.name}.jsonl"
    
    logger.info(f"Converting {gs_dir.name} to JSONL format...")
    
    try:
        cmd = ["python", "gsToJsonl.py", str(gs_dir), "-o", str(output_file)]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        
        if result.returncode == 0:
            logger.info(f"Successfully converted {gs_dir.name} to {output_file.name}")
            return output_file
        else:
            logger.error(f"Failed to convert {gs_dir.name}:")
            logger.error(result.stderr)
            return None
            
    except Exception as e:
        logger.error(f"Error converting {gs_dir.name}: {e}")
        return None


def batch_process(
    input_dir: Path,
    output_base_dir: Optional[Path] = None,
    jsonl_output_dir: Optional[Path] = None,
    overwrite: bool = False,
    verify: bool = False,
    skip_gs: bool = False,
    skip_jsonl: bool = False
) -> dict[str, list[Path]]:
    """
    Batch process all .sb3 files in a directory.
    
    Args:
        input_dir: Directory containing .sb3 files
        output_base_dir: Base directory for GobosScript output
        jsonl_output_dir: Directory for JSONL output
        overwrite: Whether to overwrite existing outputs
        verify: Whether to verify outputs
        skip_gs: Skip GobosScript conversion (assume already converted)
        skip_jsonl: Skip JSONL conversion
        
    Returns:
        Dictionary with keys 'success' and 'failed', each containing lists of Paths
    """
    # Setup paths
    input_dir = Path(input_dir)
    output_base_dir = output_base_dir or input_dir
    jsonl_output_dir = jsonl_output_dir or output_base_dir
    
    output_base_dir.mkdir(parents=True, exist_ok=True)
    jsonl_output_dir.mkdir(parents=True, exist_ok=True)
    
    # Find sb3 files
    sb3_files = find_sb3_files(input_dir)
    if not sb3_files:
        logger.warning("No .sb3 files found")
        return {"success": [], "failed": []}
    
    results = {"success": [], "failed": []}
    
    for i, sb3_file in enumerate(sb3_files, 1):
        logger.info(f"\n[{i}/{len(sb3_files)}] Processing {sb3_file.name}")
        print(f"\n{'='*60}")
        print(f"Processing {i}/{len(sb3_files)}: {sb3_file.name}")
        print(f"{'='*60}")
        
        try:
            # Step 1: Convert sb3 to GobosScript
            if skip_gs:
                gs_dir = output_base_dir / sb3_file.stem
                if not gs_dir.exists():
                    logger.warning(f"GobosScript directory not found: {gs_dir}")
                    results["failed"].append(sb3_file)
                    continue
            else:
                gs_dir = convert_sb3_to_gs(sb3_file, output_base_dir, overwrite, verify)
                if gs_dir is None:
                    results["failed"].append(sb3_file)
                    continue
            
            # Step 2: Convert GobosScript to JSONL (if not skipped)
            if not skip_jsonl:
                jsonl_file = convert_gs_to_jsonl(gs_dir, None)  # Uses default output path
                if jsonl_file is None:
                    results["failed"].append(sb3_file)
                    continue
                logger.info(f"Complete pipeline for {sb3_file.name}: {jsonl_file}")
            else:
                logger.info(f"GobosScript conversion complete for {sb3_file.name}: {gs_dir}")
            
            results["success"].append(sb3_file)
            
        except Exception as e:
            logger.error(f"Unexpected error processing {sb3_file.name}: {e}")
            results["failed"].append(sb3_file)
    
    return results


def main() -> None:
    """Command-line interface."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Batch process .sb3 files to GobosScript and JSONL format"
    )
    parser.add_argument(
        "input_dir",
        type=Path,
        help="Directory containing .sb3 files"
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        help="Output directory for GobosScript projects (default: input_dir)"
    )
    parser.add_argument(
        "-j", "--jsonl-output",
        type=Path,
        help="Output directory for JSONL files (default: same as --output)"
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing outputs"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify GobosScript output using goboscript compiler"
    )
    parser.add_argument(
        "--skip-gs",
        action="store_true",
        help="Skip GobosScript conversion (assume already converted)"
    )
    parser.add_argument(
        "--skip-jsonl",
        action="store_true",
        help="Skip JSONL conversion"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    setup_logging(args.verbose)
    
    if not args.input_dir.is_dir():
        print(f"Error: {args.input_dir} is not a directory", file=sys.stderr)
        sys.exit(1)
    
    logger.info(f"Starting batch processing from {args.input_dir}")
    
    try:
        results = batch_process(
            args.input_dir,
            args.output,
            args.jsonl_output,
            args.overwrite,
            args.verify,
            args.skip_gs,
            args.skip_jsonl
        )
        
        # Summary
        print(f"\n{'='*60}")
        print("BATCH PROCESSING SUMMARY")
        print(f"{'='*60}")
        print(f"Successful: {len(results['success'])}")
        for path in results['success']:
            print(f"  [OK] {path.name}")
        
        if results['failed']:
            print(f"\nFailed: {len(results['failed'])}")
            for path in results['failed']:
                print(f"  [FAIL] {path.name}")
            sys.exit(1)
        else:
            print("\nAll files processed successfully!")
            
    except Exception as e:
        logger.error(f"Batch processing failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
