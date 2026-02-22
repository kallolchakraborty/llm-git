from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
import uuid

@dataclass
class Snapshot:
    """
    Represents a point-in-time state of the repository files.
    Maps file relative paths to their SHA-256 hashes.
    """
    files: Dict[str, str]  # relative_path -> sha256_hash

@dataclass
class Commit:
    """
    Represents a semantic commit in LLM-Git.
    Stores standard SCM data alongside AI-specific context (prompt, intent, model).
    """
    message: str
    snapshot: Dict[str, str]
    parent_ids: List[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    intent: Optional[str] = None
    prompt: Optional[str] = None
    model: str = "unknown"

    @classmethod
    def from_dict(cls, data: dict) -> "Commit":
        """
        Creates a Commit object from a dictionary, ensuring backward compatibility.
        Handles missing fields by providing sensible defaults.
        """
        return cls(
            message=data["message"],
            snapshot=data["snapshot"],
            parent_ids=data.get("parent_ids", []),
            id=data.get("id"),
            timestamp=data.get("timestamp"),
            intent=data.get("intent"),
            prompt=data.get("prompt"),
            model=data.get("model", "unknown")
        )

    def to_dict(self) -> dict:
        """
        Serializes the Commit object to a dictionary for JSON storage.
        """
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "message": self.message,
            "intent": self.intent,
            "prompt": self.prompt,
            "model": self.model,
            "snapshot": self.snapshot,
            "parent_ids": self.parent_ids
        }
