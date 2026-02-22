class LGitError(Exception):
    """Base exception class for all LLM-Git related errors."""
    pass

class RepositoryNotFoundError(LGitError):
    """Raised when an operation is performed outside of an initialized lgit repository."""
    pass

class RepositoryAlreadyExistsError(LGitError):
    """Raised when attempting to initialize an already existing lgit repository."""
    pass

class CommitNotFoundError(LGitError):
    """Raised when a specified commit hash, tag, or branch cannot be resolved."""
    pass

class FileAccessError(LGitError):
    """Raised when there is a hardware or OS-level failure during file snapshotting or ref writing."""
    pass
