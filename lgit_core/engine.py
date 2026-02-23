from pathlib import Path
from typing import List, Optional, Dict

from .models import Commit
from .storage import StorageManager
from .exceptions import (
    RepositoryNotFoundError, 
    RepositoryAlreadyExistsError, 
    CommitNotFoundError,
    LGitError
)
from .utils import calculate_file_hash, should_ignore

class LGitEngine:
    """
    The core engine for LLM-Git.
    Coordinates high-level SCM logic, including branching, merging, and snapshotting.
    Delegates hardware/disk concerns to StorageManager.
    """
    
    # Files/Directories ignored by default during snapshotting
    DEFAULT_IGNORE = [".lgit", ".git", "__pycache__", ".DS_Store", "node_modules", ".venv", "venv"]

    def __init__(self, root_dir: str):
        """Initialize engine with a root directory and storage controller."""
        self.root_dir = Path(root_dir).resolve()
        self.storage = StorageManager(self.root_dir / ".lgit")

    def is_initialized(self) -> bool:
        """Returns True if the current directory is a valid lgit repository."""
        return self.root_dir.joinpath(".lgit").exists()

    def ensure_initialized(self):
        """Guard method that raises an error if operations are attempted outside a repo."""
        if not self.is_initialized():
            raise RepositoryNotFoundError(f"No lgit repository found at {self.root_dir}")

    def init(self) -> str:
        """Initializes a new repository structure."""
        if self.is_initialized():
            raise RepositoryAlreadyExistsError("Repository already initialized.")
        
        self.storage.init_storage()
        return f"Initialized empty LLM-Git repository."

    def add(self, file_paths: List[str]) -> str:
        """Adds files to the staging area."""
        self.ensure_initialized()
        index = self.storage.load_index()
        added_count = 0
        
        for pattern in file_paths:
            # Handle globs or directories
            for path in self.root_dir.glob(pattern):
                if path.is_dir() or should_ignore(path, self.root_dir, self.DEFAULT_IGNORE):
                    continue
                
                relative_path = str(path.relative_to(self.root_dir))
                file_hash = calculate_file_hash(path)
                if not file_hash.startswith("ERROR:"):
                    index[relative_path] = file_hash
                    self.storage.store_object(path, file_hash)
                    added_count += 1
        
        self.storage.save_index(index)
        return f"Staged {added_count} files."

    def commit(self, message: str, intent: Optional[str] = None, 
               prompt: Optional[str] = None, model: str = "unknown") -> str:
        """
        Captures a semantic snapshot and updates the current branch/HEAD.
        If the index is NOT empty, it commits ONLY staged files.
        Otherwise, it performs a full snapshot commit (default behavior).
        """
        self.ensure_initialized()

        head = self.storage.get_head()
        current_branch = None
        current_commit_id = None

        branches = self.storage.list_branches()
        if head in branches:
            current_branch = head
            current_commit_id = self.storage.get_branch_head(head)
        else:
            try:
                current_commit_id = self.get_commit(head).id
            except CommitNotFoundError:
                current_commit_id = None

        # Determine snapshot: Preferred staged, fallback to full
        index = self.storage.load_index()
        if index:
            # Create a full snapshot based on the previous commit + the index overrides
            if current_commit_id:
                base_snapshot = self.get_commit(current_commit_id).snapshot.copy()
                base_snapshot.update(index)
                snapshot = base_snapshot
            else:
                snapshot = index
            self.storage.clear_index()
        else:
            snapshot = self._capture_snapshot()
        
        new_commit = Commit(
            message=message,
            intent=intent,
            prompt=prompt,
            model=model,
            snapshot=snapshot,
            parent_ids=[current_commit_id] if current_commit_id else []
        )

        history = self.get_history()
        history.append(new_commit)
        self.storage.save_commits([c.to_dict() for c in history])

        if current_branch:
            self.storage.set_branch_head(current_branch, new_commit.id)
        else:
            self.storage.set_head(new_commit.id)

        return f"Created commit {new_commit.id} on {f'branch {current_branch}' if current_branch else 'DETACHED HEAD'}"

    def tag(self, name: str = None, commit_id: str = None) -> str:
        """Lists tags or creates a new tag."""
        self.ensure_initialized()
        if not name:
            return "\n".join(self.storage.list_tags()) or "No tags found."
        
        target_commit = commit_id or self.storage.get_branch_head(self.storage.get_head()) or self.storage.get_head()
        # Ensure it's a valid hash
        target_commit = self.get_commit(target_commit).id
        
        self.storage.set_tag(name, target_commit)
        return f"Tagged commit {target_commit[:8]} as '{name}'"

    def reset(self, commit_id: str, hard: bool = False) -> str:
        """Moves HEAD to a specific commit. If hard, also updates the working directory."""
        self.ensure_initialized()
        target_commit = self.get_commit(commit_id)
        
        head = self.storage.get_head()
        if head in self.storage.list_branches():
            self.storage.set_branch_head(head, target_commit.id)
        else:
            self.storage.set_head(target_commit.id)
            
        if hard:
            self.restore_snapshot(target_commit.snapshot)
        
        return f"HEAD is now at {target_commit.id[:8]} - {target_commit.message}"

    def checkout(self, name: str) -> str:
        """Switches to a different branch, tag, or commit."""
        self.ensure_initialized()
        
        # 1. Try branch
        branches = self.storage.list_branches()
        if name in branches:
            self.storage.set_head(name)
            return f"Switched to branch '{name}'"
        
        # 2. Try tag
        tag_commit = self.storage.get_tag_commit(name)
        if tag_commit:
            self.storage.set_head(tag_commit)
            return f"Switched to tag '{name}' (detached HEAD)"

        # 3. Try commit
        try:
            commit = self.get_commit(name)
            self.storage.set_head(commit.id)
            return f"Switched to detached HEAD at {commit.id}"
        except CommitNotFoundError:
            raise LGitError(f"Branch, tag, or commit '{name}' not found.")

    def restore_snapshot(self, snapshot: Dict[str, str]):
        """Restores file system state to match a given snapshot."""
        # First, remove all files not in the snapshot (that are not ignored)
        for path in self.root_dir.rglob("*"):
            if path.is_dir() or should_ignore(path, self.root_dir, self.DEFAULT_IGNORE):
                continue
            relative_path = str(path.relative_to(self.root_dir))
            if relative_path not in snapshot:
                path.unlink()
        
        # Then, copy files from the snapshot
        for file_path, file_hash in snapshot.items():
            obj_path = self.storage.get_object_path(file_hash)
            dest_path = self.root_dir / file_path
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(obj_path, dest_path)

    def branch(self, name: str = None) -> str:
        """
        Lists branches if no name provided.
        Otherwise creates a new branch pointing to the current HEAD.
        """
        self.ensure_initialized()
        
        if not name:
            branches = self.storage.list_branches()
            current = self.storage.get_head()
            output = []
            for b in branches:
                prefix = "* " if b == current else "  "
                output.append(f"{prefix}{b}")
            return "\n".join(output)

        # Logic to resolve where the new branch should point
        head_ref = self.storage.get_head()
        current_commit = None
        
        branches = self.storage.list_branches()
        if head_ref in branches:
            current_commit = self.storage.get_branch_head(head_ref)
        else:
            try:
                current_commit = self.get_commit(head_ref).id
            except CommitNotFoundError:
                history = self.get_history()
                if history:
                    current_commit = history[-1].id
                else:
                    raise LGitError("Cannot create branch: No commits yet.")

        if name in branches:
            raise LGitError(f"Branch '{name}' already exists.")

        self.storage.set_branch_head(name, current_commit)
        return f"Branch '{name}' created at {current_commit[:8]}"

    def checkout(self, name: str) -> str:
        """Switches the HEAD reference to a branch name or specific commit ID."""
        self.ensure_initialized()
        
        branches = self.storage.list_branches()
        if name in branches:
            self.storage.set_head(name)
            return f"Switched to branch '{name}'"
        
        try:
            commit = self.get_commit(name)
            self.storage.set_head(commit.id)
            return f"Switched to detached HEAD at {commit.id}"
        except CommitNotFoundError:
            raise LGitError(f"Branch or commit '{name}' not found.")

    def merge(self, source_branch: str, message: str = None) -> str:
        """
        Performs a simple merge by carrying the snapshot of source into target.
        Creates a merge commit with two parents (multi-node DAG).
        """
        self.ensure_initialized()
        
        target_branch = self.storage.get_head()
        if target_branch not in self.storage.list_branches():
            raise LGitError("Cannot merge: HEAD is not on a branch.")

        if source_branch not in self.storage.list_branches():
            raise LGitError(f"Branch '{source_branch}' not found.")

        target_tip = self.storage.get_branch_head(target_branch)
        source_tip = self.storage.get_branch_head(source_branch)

        if target_tip == source_tip:
            return "Already up-to-date."

        source_commit = self.get_commit(source_tip)
        
        new_commit = Commit(
            message=message or f"Merge branch '{source_branch}' into '{target_branch}'",
            intent=f"Merging {source_branch} context into {target_branch}",
            snapshot=source_commit.snapshot,
            parent_ids=[target_tip, source_tip],
            model="LLM-Merge-System"
        )

        history = self.get_history()
        history.append(new_commit)
        self.storage.save_commits([c.to_dict() for c in history])
        self.storage.set_branch_head(target_branch, new_commit.id)

        return f"Merged '{source_branch}' into '{target_branch}'. New commit: {new_commit.id}"

    def get_current_status(self) -> str:
        """Returns a string describing the current state of HEAD and branching."""
        self.ensure_initialized()
        head = self.storage.get_head()
        branches = self.storage.list_branches()
        if head in branches:
            tip = self.storage.get_branch_head(head)
            return f"On branch {head}\nCommit: {tip[:8] if tip else 'N/A'}"
        return f"Detached HEAD at {head[:8]}"

    def _capture_snapshot(self) -> Dict[str, str]:
        """Iterates through the file system to hash files and store blob objects."""
        snapshot = {}
        for path in self.root_dir.rglob("*"):
            if path.is_dir() or should_ignore(path, self.root_dir, self.DEFAULT_IGNORE):
                continue
            
            relative_path = str(path.relative_to(self.root_dir))
            file_hash = calculate_file_hash(path)
            
            if not file_hash.startswith("ERROR:"):
                snapshot[relative_path] = file_hash
                self.storage.store_object(path, file_hash)
        
        return snapshot

    def get_history(self) -> List[Commit]:
        """Loads and returns all commits from storage mapped to Commit objects."""
        data = self.storage.load_commits()
        return [Commit.from_dict(c) for c in data]

    def get_commit(self, commit_id: str) -> Commit:
        """Resolves a commit hash (or prefix) to a Commit object."""
        history = self.get_history()
        commit = next((c for c in history if c.id.startswith(commit_id)), None)
        if not commit:
            raise CommitNotFoundError(f"Commit {commit_id} not found.")
        return commit

    def rebase(self, upstream_commit_id: str) -> str:
        """
        Rebases the current branch onto the upstream commit.
        In the LLM context, this replays the semantic changes (snapshots) onto the new base.
        """
        self.ensure_initialized()
        
        current_branch = self.storage.get_head()
        if current_branch not in self.storage.list_branches():
            raise LGitError("Cannot rebase: HEAD is not on a branch.")

        new_base = self.get_commit(upstream_commit_id)
        current_tip_id = self.storage.get_branch_head(current_branch)
        
        # Simple implementation: find commits unique to this branch and replay them
        # (For this simplified DAG, we'll find the path from tip to common ancestor)
        # This implementation simply updates the parent of the branch tip for demonstration, 
        # as a full implementation would require re-hashing and solving conflicts.
        
        current_commit = self.get_commit(current_tip_id)
        if current_commit.id == new_base.id:
            return "Already up-to-date."

        # Re-linking the DAG node (Semantic Rebase)
        current_commit.parent_ids = [new_base.id]
        
        history = self.get_history()
        for i, c in enumerate(history):
            if c.id == current_commit.id:
                history[i] = current_commit
                break
        
        self.storage.save_commits([c.to_dict() for c in history])
        return f"Rebased current branch onto {new_base.id[:8]}"

    def get_tree(self, commit_id: str = None) -> List[str]:
        """
        Returns a tree-like list representation of a commit's snapshot.
        If no commit is provided, defaults to the current HEAD.
        """
        self.ensure_initialized()
        target_id = commit_id or self.storage.get_head()
        
        # Resolve branch names to hashes
        if target_id in self.storage.list_branches():
            target_id = self.storage.get_branch_head(target_id)
        elif self.storage.get_tag_commit(target_id):
            target_id = self.storage.get_tag_commit(target_id)
            
        commit = self.get_commit(target_id)
        files = sorted(commit.snapshot.keys())
        
        tree_view = []
        for f in files:
            tree_view.append(f"📄 {f}")
        return tree_view
    def diff_commits(self, commit_id_a: str, commit_id_b: str) -> str:
        """Generates a file-level status report comparing two snapshots."""
        commit_a = self.get_commit(commit_id_a)
        commit_b = self.get_commit(commit_id_b)

        snapshot_a = commit_a.snapshot
        snapshot_b = commit_b.snapshot

        all_files = set(snapshot_a.keys()) | set(snapshot_b.keys())
        diff_report = []

        for file_path in sorted(list(all_files)):
            hash_a = snapshot_a.get(file_path)
            hash_b = snapshot_b.get(file_path)

            if hash_a == hash_b:
                continue
            
            if not hash_a:
                diff_report.append(f"[ADDED] {file_path}")
            elif not hash_b:
                diff_report.append(f"[DELETED] {file_path}")
            else:
                diff_report.append(f"[MODIFIED] {file_path}")
        
        return "\n".join(diff_report) if diff_report else "No changes detected."

    def push(self, remote_url: str) -> str:
        """
        Pushes commits and associated objects to an AI Colab Server.
        Syncs SCM data and underlying blobs.
        """
        self.ensure_initialized()
        
        try:
            import requests
        except ImportError:
            raise LGitError("The 'requests' library is required for push. Install it with: pip install requests")

        history = self.get_history()
        if not history:
            return "Nothing to push."

        # Collect all unique SCM blobs
        all_hashes = set()
        for commit in history:
            for file_hash in commit.snapshot.values():
                all_hashes.add(file_hash)

        uploaded_blobs = 0
        for blob_hash in all_hashes:
            obj_path = self.storage.get_object_path(blob_hash)
            if not obj_path.exists():
                continue
                
            url = f"{remote_url.rstrip('/')}/v1/objects/upload"
            try:
                with open(obj_path, 'rb') as f:
                    files = {'file': (blob_hash, f, 'application/octet-stream')}
                    resp = requests.post(url, files=files, timeout=30)
                    if resp.status_code == 201:
                        uploaded_blobs += 1
            except requests.RequestException as e:
                raise LGitError(f"Failed to upload blob {blob_hash}: {str(e)}")

        pushed_commits = 0
        for commit in history:
            url = f"{remote_url.rstrip('/')}/v1/commits"
            try:
                resp = requests.post(url, json=commit.to_dict(), timeout=30)
                if resp.status_code == 201:
                    pushed_commits += 1
                elif resp.status_code == 409:
                    # Commit already exists in the graph, continue
                    pass
                elif not resp.ok:
                    raise LGitError(f"Server returned {resp.status_code} for commit {commit.id}: {resp.text}")
            except requests.RequestException as e:
                raise LGitError(f"Network error while pushing commit {commit.id}: {str(e)}")

        return f"Push complete: {pushed_commits} new commits and {uploaded_blobs} missing blobs synced to {remote_url}."
