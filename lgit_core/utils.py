import hashlib
from pathlib import Path
from typing import List

def calculate_file_hash(file_path: Path) -> str:
    """
    Computes the SHA-256 hash of a file's content.
    Used for content-addressable storage (blob identification).
    
    Args:
        file_path (Path): Absolute path to the file.
        
    Returns:
        str: Hexadecimal SHA-256 hash of the content, or an error string.
    """
    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            # Read file in chunks to handle large files efficiently
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception as e:
        return f"ERROR: {str(e)}"

def should_ignore(path: Path, root_dir: Path, ignore_list: List[str]) -> bool:
    """
    Determines if a given path should be excluded from snapshots.
    Checks against a provided list of directory names or file suffixes.
    
    Args:
        path (Path): The file/directory path to check.
        root_dir (Path): The repository root.
        ignore_list (List[str]): List of patterns to ignore (e.g., ['.lgit', '.git']).
        
    Returns:
        bool: True if the path matches an ignore pattern, False otherwise.
    """
    try:
        relative_path = path.relative_to(root_dir)
        parts = relative_path.parts
        
        # Check if any part of the path matches the ignore list
        # (e.g., if any parent directory is '.lgit')
        for part in parts:
            if part in ignore_list:
                return True
        return False
    except ValueError:
        # Path is not under root_dir
        return True
