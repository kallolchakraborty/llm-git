import json
import shutil
from pathlib import Path
from typing import List, Dict, Optional
from .models import Commit
from .exceptions import FileAccessError

class StorageManager:
    """
    Handles all disk I/O for LLM-Git.
    Following the Single Responsibility Principle, this class is purely concerned with 
    reading from and writing to the .lgit directory.
    """
    
    def __init__(self, lgit_dir: Path):
        """Initialize paths for objects, commits, and references."""
        self.lgit_dir = lgit_dir
        self.objects_dir = lgit_dir / "objects"
        self.commits_path = lgit_dir / "commits.json"
        self.heads_dir = lgit_dir / "refs" / "heads"
        self.tags_dir = lgit_dir / "refs" / "tags"
        self.head_path = lgit_dir / "HEAD"
        self.index_path = lgit_dir / "index.json"

    def init_storage(self):
        """
        Creates the initial directory structure for a new repository.
        Sets up the default 'main' branch logic.
        """
        try:
            self.lgit_dir.mkdir(parents=True, exist_ok=True)
            self.objects_dir.mkdir(parents=True, exist_ok=True)
            self.heads_dir.mkdir(parents=True, exist_ok=True)
            
            if not self.commits_path.exists():
                with open(self.commits_path, "w") as f:
                    json.dump([], f)
            
            # Default to main branch if HEAD doesn't exist
            if not self.head_path.exists():
                self.set_head("main")
        except Exception as e:
            raise FileAccessError(f"Failed to create storage: {e}")

    def load_commits(self) -> List[dict]:
        """Reads the raw commit history from the commits.json file."""
        if not self.commits_path.exists():
            return []
        try:
            with open(self.commits_path, "r") as f:
                return json.load(f)
        except Exception as e:
            raise FileAccessError(f"Failed to load commits: {e}")

    def save_commits(self, commits_data: List[dict]):
        """Serializes and saves the entire commit history to disk."""
        try:
            with open(self.commits_path, "w") as f:
                json.dump(commits_data, f, indent=4)
        except Exception as e:
            raise FileAccessError(f"Failed to save commits: {e}")

    def store_object(self, source_path: Path, object_hash: str):
        """
        Stores a file in the content-addressable objects directory.
        Uses the file hash as the filename to avoid duplicates.
        """
        dest_path = self.objects_dir / object_hash
        if not dest_path.exists():
            try:
                shutil.copy2(source_path, dest_path)
            except Exception as e:
                raise FileAccessError(f"Failed to store object {object_hash}: {e}")

    def get_object_path(self, object_hash: str) -> Path:
        """Returns the absolute path to a stored snapshot object."""
        return self.objects_dir / object_hash

    # --- Reference Management (Heads & Branches) ---
    
    def get_head(self) -> str:
        """
        Returns the current HEAD ref.
        This could be a branch name (e.g., 'main') or a direct commit hash.
        """
        if not self.head_path.exists():
            return "main"
        return self.head_path.read_text().strip()

    def set_head(self, ref: str):
        """Updates the HEAD reference to point to a branch or commit hash."""
        self.head_path.write_text(ref)

    def get_branch_head(self, branch_name: str) -> Optional[str]:
        """Retrieves the latest commit hash for a specific branch."""
        branch_file = self.heads_dir / branch_name
        if branch_file.exists():
            return branch_file.read_text().strip()
        return None

    def set_branch_head(self, branch_name: str, commit_id: str):
        """
        Updates a branch reference to point to a new commit.
        Ensures the branch directory exists before writing.
        """
        self.heads_dir.mkdir(parents=True, exist_ok=True)
        branch_file = self.heads_dir / branch_name
        branch_file.write_text(commit_id)

    def list_branches(self) -> List[str]:
        """Lists all existing branches by scanning the refs/heads directory."""
        if not self.heads_dir.exists():
            return []
        return [f.name for f in self.heads_dir.iterdir() if f.is_file()]

    # Tag Management

    def set_tag(self, tag_name: str, commit_id: str):
        """Creates a tag pointing to a specific commit."""
        self.tags_dir.mkdir(parents=True, exist_ok=True)
        tag_file = self.tags_dir / tag_name
        tag_file.write_text(commit_id)

    def get_tag_commit(self, tag_name: str) -> Optional[str]:
        """Returns the commit hash for a given tag."""
        tag_file = self.tags_dir / tag_name
        if tag_file.exists():
            return tag_file.read_text().strip()
        return None

    def list_tags(self) -> List[str]:
        """Lists all existing tags."""
        if not self.tags_dir.exists():
            return []
        return [f.name for f in self.tags_dir.iterdir() if f.is_file()]

    # Index (Staging Area) Management

    def load_index(self) -> Dict[str, str]:
        """Loads the current index (staged files)."""
        if not self.index_path.exists():
            return {}
        try:
            return json.loads(self.index_path.read_text())
        except:
            return {}

    def save_index(self, index_data: Dict[str, str]):
        """Saves the current index to disk."""
        self.index_path.write_text(json.dumps(index_data, indent=4))

    def clear_index(self):
        """Clears the staging area."""
        if self.index_path.exists():
            self.index_path.unlink()
