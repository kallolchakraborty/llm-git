# LLM-Git (lgit) 🤖📦
> **The Semantic Source Control System for the AI Era.**

## 🌟 Overview
Traditional Git tracks **what** changed at the character level. **LLM-Git** tracks **why** it changed at the conceptual level. Designed specifically for AI-driven development, `lgit` captures the exact prompts, intents, and models behind every code evolution, turning your repository into a searchable knowledge base of AI interactions.

---

## 📸 Real Testing Screenshots

### 🖥️ Tested Dashboard UI
![LLM-Git Dashboard](lgit_dashboard.png)
*A live capture of the LLM-Git dashboard showing active branches (`dev`), version tags (`v0.1-alpha`), and chronological semantic commits with intent and prompt metadata.*

### ⌨️ Terminal Experience
![Terminal Experience](lgit_terminal_mockup_1771799879414.png)
*High-fidelity terminal output featuring Rich-formatted history and status panels.*

---

## 🧠 Why LLM-Git?
In a world where 90% of code is assisted by AI, standard commit messages like "fix bug" are no longer sufficient. You need to know:
- **Which prompt** led to this specific logic?
- **What was the intent** defined by the user?
- **Which model** (GPT-4o, Claude 3.5, etc.) was used?
- **How did the prompt evolve** over branches?

`lgit` answers these questions by treating AI metadata as a first-class citizen in the version control DAG.

---

## 🚀 Getting Started

### 1. Installation & Environment
LLM-Git is a lightweight Python tool with zero complex dependencies.
```bash
# Clone and install dependencies
pip install rich click
chmod +x lgit
```

### 2. The Core Workflow
Initialize your project and start tracking AI snapshots:
```bash
./lgit init
./lgit add .
./lgit commit -m "Implement Auth" \
             --intent "Add JWT security" \
             --prompt "Write a Python login script using JWT" \
             --model "GPT-4"
```

### 3. Parallel Prompting (Branching)
Test different prompts in parallel realities:
```bash
./lgit branch experimental-prompt
./lgit checkout experimental-prompt
# ... run new prompt ...
./lgit commit -m "Attempt recursive approach"
```

---

## 🛠 Command Deep Dive

### 🗂 Staging & Lifecycle
| Command | Usage | Description |
| :--- | :--- | :--- |
| `init` | `lgit init` | Creates `.lgit/` folder with internal reference system. |
| `add` | `lgit add <pattern>` | Stages files in the `index.json` area. |
| `status` | `lgit status` | Shows current branch, head hash, and pending changes. |

### 🌿 History & Structure
| Command | Usage | Description |
| :--- | :--- | :--- |
| `log` | `lgit log` | Displays a Rich-styled table of semantic history. |
| `tree` | `lgit tree` | Displays a hierarchical view of the captured snapshot. |
| `tag` | `lgit tag <name>` | Creates an immutable milestone (e.g. `v1.0-gold`). |

### ⏪ Time Travel & Restructuring
| Command | Usage | Description |
| :--- | :--- | :--- |
| `checkout` | `lgit checkout <ref>` | Switches branch or jumps to a specific hash/tag. |
| `reset` | `lgit reset <id> --hard` | Rewinds the working directory to a past state. |
| `rebase` | `lgit rebase <upstream>` | Restructures the DAG by moving a branch to a new base. |

---

## 🏗 Technical Architecture

### 1. Content-Addressable Storage (CAS)
Like Git, `lgit` stores files in a `.lgit/objects` directory hashed with **SHA-256**. This ensures that if ten different commits have the same version of a file, it's only stored once on disk.

### 2. Semantic DAG (Directed Acyclic Graph)
Every commit points to its parent(s). Merges create special nodes with two parents, allowing LLM-Git to visualize how different AI contexts merged into a single solution.

### 3. The Index (Staging Area)
LLM-Git implements a "Phase-2" logic. When you `add` a file, its hash is recorded in a temporary index. When you `commit`, LLM-Git combines the current parent's snapshot with your staged changes to create a new unique state.

---

## 🏗 System Design & Architecture

LLM-Git follows a **Decoupled Architecture** based on the **Observer** and **Strategy** patterns to ensure scalability and data integrity.

### 📐 High-Level Architecture
```text
┌────────────────┐     ┌────────────────┐     ┌─────────────────────┐
│      CLI       │────>│     ENGINE     │────>│   STORAGE MANAGER   │
│ (lgit_core/cli)│     │(lgit_core/eng) │     │ (lgit_core/storage) │
└────────────────┘     └────────────────┘     └──────────┬──────────┘
        │                      │                         │
        ▼                      ▼                         ▼
┌────────────────┐     ┌────────────────┐     ┌─────────────────────┐
│   DASHBOARD    │     │  DATA MODELS   │     │   PHYSICAL DISK     │
│  (React/Tail)  │     │ (Commit/Snap)  │     │ (.lgit/objects/...) │
└────────────────┘     └────────────────┘     └─────────────────────┘
```

### 🗝 Core Components
1.  **Orchestration Layer (Engine)**: Manages the Directed Acyclic Graph (DAG) of commits. It handles complex transitions like `merge`, `rebase`, and `checkout` without direct knowledge of the disk.
2.  **Persistence Layer (Storage Manager)**: An abstraction for Content-Addressable Storage (CAS). It maps content SHA-256 hashes to blob files and manages the "Refs" (branches and tags).
3.  **Semantic Schema (Models)**: Defines the structured metadata (Prompt, Intent, Model) using Python Dataclasses with built-in serialization.
4.  **UI Engine (Dashboard)**: A self-contained React application that consumes a JSON API provided by the CLI to visualize the semantic lineage.
5.  **Network Synchronization**: Support for pushing the entire semantic graph and associated CAS blobs to a remote FastAPI-based AI Colab Server.

---

## 📁 File Structure

```text
lgit/                       # Executable entry point
lgit_core/                  # Core package
├── __init__.py             # Package marker
├── cli.py                  # CLI command definitions & Dash Server
├── engine.py               # SCM transition logic & DAG management
├── storage.py              # I/O, CAS, and Reference management
├── models.py               # Typed Data Models (Commit, Snapshot)
├── exceptions.py           # Custom Error Hierarchy
├── utils.py                # Hashing & Ignore Logic utilities
└── dashboard_template.py   # React/Tailwind frontend source
.lgit/                      # INTERNAL DATA (Generated on init)
├── objects/                # Content-addressable blobs (hashed)
├── refs/                   # Reference pointers
│   ├── heads/              # Branch tips
│   └── tags/               # Immutable milestones
├── commits.json            # Flat history log (The Ledger)
├── index.json              # Staging area state
└── HEAD                    # Pointer to current branch/ref
```

---

## 📊 LLM-Git vs. Traditional Git

| Feature | Git | LLM-Git |
| :--- | :--- | :--- |
| **Primary Unit** | Line Diffs | Semantic Snapshots |
| **Context** | Message only | Prompt + Intent + Model + Message |
| **Storage** | Delta-based (Packed) | Content-Addressable (Objects) |
| **Visualization** | Textual logs | Visual Semantic Dashboard |
| **Primary User** | Software Engineer | AI-Augmented Developer |

---

## 🗺 Roadmap
- [ ] **Full 3-Way Merge**: Intelligent conflict resolution for parallel AI outputs.
- [ ] **Context Search**: Search history by Prompt keywords or Intent.
- [ ] **Model Comparison**: Automated diffing between outputs of different models.
- [x] **Remote Sync**: Pushing semantic history to specialized AI-collab servers.

---

## 📁 File Structure
- `lgit`: The main CLI entry point.
- `lgit_core/engine.py`: Core logic for DAG transitions.
- `lgit_core/storage.py`: Disk I/O and reference management.
- `lgit_core/models.py`: Typed data structures.
- `lgit_core/dashboard_template.py`: The React-based visual engine.

---
*Developed with ❤️ for the future of AI-assisted engineering.*

## 👨‍💻 Author
**Kallol Chakraborty**
- GitHub: [@kallolchakraborty](https://github.com/kallolchakraborty)

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
