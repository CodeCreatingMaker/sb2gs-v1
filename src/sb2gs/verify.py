from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .errors import Error


def verify(project: Path) -> None:
    # First try to find goboscript in system PATH
    exec_path = shutil.which("goboscript")
    
    # Fall back to hardcoded paths if not in PATH
    if exec_path is None:
        exec_path = Path("/usr/bin/goboscript")
        if not exec_path.is_file():
            exec_path = Path("~/.cargo/bin/goboscript").expanduser()
        if not exec_path.is_file():
            exec_path = Path("~/.cargo/bin/goboscript.exe").expanduser()
        if not exec_path.is_file():
            exec_path = Path("C:/Windows/System32/goboscript.exe")
        if not exec_path.is_file():
            msg = "goboscript executable not found. Installation instructions: https://aspizu.github.io/goboscript/install"
            raise Error(msg)
    
    # Change to project directory and run goboscript build
    import os
    original_cwd = os.getcwd()
    try:
        os.chdir(project)
        proc = subprocess.run(  # noqa: S603
            [exec_path, "build"], check=False
        )
    finally:
        os.chdir(original_cwd)
    
    if proc.returncode != 0:
        msg = "goboscript verification failed. The decompiled code is not valid."
        raise Error(msg)
