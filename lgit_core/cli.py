import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
import os
import json
import http.server
import socketserver
import webbrowser
import threading

from .engine import LGitEngine
from .dashboard_template import DASHBOARD_HTML
from .exceptions import LGitError

console = Console()
engine = LGitEngine(os.getcwd())

@click.group()
def cli():
    """LLM-Git: A Source Control System for AI-driven development."""
    pass

@cli.command()
def init():
    """Initialize a new LLM-Git repository."""
    try:
        result = engine.init()
        console.print(Panel(result, title="[bold blue]Init[/]", border_style="blue"))
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("paths", nargs=-1)
def add(paths):
    """Add files to the staging area."""
    try:
        result = engine.add(paths)
        console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.option("-m", "--message", required=True, help="Commit message")
@click.option("-i", "--intent", help="The intent behind the changes")
@click.option("-p", "--prompt", help="The prompt that generated these changes")
@click.option("--model", default="GPT-4", help="Model name")
def commit(message, intent, prompt, model):
    """Commit the current state or staged files."""
    try:
        with console.status("[bold green]Capturing semantic snapshot...[/]"):
            result = engine.commit(message, intent, prompt, model)
        console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("name", required=False)
@click.argument("commit_id", required=False)
def tag(name, commit_id):
    """List or create tags."""
    try:
        result = engine.tag(name, commit_id)
        if not name:
            console.print("[bold yellow]Tags:[/]")
        console.print(result)
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("commit_id")
@click.option("--hard", is_flag=True, help="Update working directory")
def reset(commit_id, hard):
    """Move HEAD to a specific commit."""
    try:
        result = engine.reset(commit_id, hard)
        console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("commit_id")
def restore(commit_id):
    """Restore files to match a specific commit."""
    try:
        commit = engine.get_commit(commit_id)
        engine.restore_snapshot(commit.snapshot)
        console.print(f"[bold green]✓[/] Restored files to match {commit_id[:8]}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
def status():
    """Show the current status of the repository."""
    try:
        result = engine.get_current_status()
        console.print(Panel(result, title="[bold cyan]Status[/]", border_style="cyan"))
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("name", required=False)
def branch(name):
    """List or create branches."""
    try:
        result = engine.branch(name)
        if not name:
            console.print("[bold magenta]Branches:[/]")
            console.print(result)
        else:
            console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("source")
@click.option("-m", "--message", help="Merge commit message")
def merge(source, message):
    """Merge another branch into the current one."""
    try:
        result = engine.merge(source, message)
        console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("name")
def checkout(name):
    """Switch to a branch or commit."""
    try:
        result = engine.checkout(name)
        console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("upstream")
def rebase(upstream):
    """Rebase the current branch onto another commit/branch."""
    try:
        result = engine.rebase(upstream)
        console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("commit_id", required=False)
def tree(commit_id):
    """View the snapshot tree (file structure)."""
    try:
        tree_lines = engine.get_tree(commit_id)
        console.print(Panel("\n".join(tree_lines), title=f"Tree: {commit_id or 'HEAD'}", border_style="cyan"))
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
def log():
    """Show the commit history with AI context."""
    try:
        history = engine.get_history()
        if not history:
            console.print("[yellow]No history found in this repository.[/]")
            return

        table = Table(title="LLM-Git History", show_header=True, header_style="bold magenta")
        table.add_column("ID", style="dim", width=10)
        table.add_column("Timestamp", width=20)
        table.add_column("Message", style="bold white")
        table.add_column("Model", style="cyan")
        table.add_column("Intent", style="italic yellow")

        for commit in reversed(history):
            table.add_row(
                commit.id,
                commit.timestamp.replace("T", " ")[:16],
                commit.message,
                commit.model,
                commit.intent or "N/A"
            )

        console.print(table)
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("commit_id")
def show(commit_id):
    """Show detailed context of a specific commit."""
    try:
        commit = engine.get_commit(commit_id)
        
        content = (f"[bold blue]Timestamp:[/] {commit.timestamp}\n"
                   f"[bold blue]Model:[/] {commit.model}\n"
                   f"[bold blue]Intent:[/] {commit.intent or 'N/A'}\n"
                   f"[bold blue]Prompt:[/] [italic]{commit.prompt or 'N/A'}[/]\n\n"
                   f"[bold green]Affected Files:[/]\n")
        
        for file in commit.snapshot.keys():
            content += f"- {file}\n"

        console.print(Panel(content, 
                            title=f"Commit: {commit.id} - {commit.message}",
                            border_style="green"))
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("id_a")
@click.argument("id_b")
def diff(id_a, id_b):
    """Compare two semantic snapshots."""
    try:
        result = engine.diff_commits(id_a, id_b)
        console.print(Panel(result, title=f"Semantic Diff: {id_a} -> {id_b}", border_style="yellow"))
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.argument("remote")
def push(remote):
    """Push commits and data to an AI Colab Server."""
    try:
        with console.status(f"[bold green]Pushing to {remote}...[/]"):
            result = engine.push(remote)
        console.print(f"[bold green]✓[/] {result}")
    except LGitError as e:
        console.print(f"[bold red]Error:[/] {e}")

@cli.command()
@click.option("--port", default=8000, help="Port to serve the dashboard on")
def dashboard(port):
    """Launch the reactive visual dashboard."""
    if not engine.is_initialized():
        console.print("[bold red]Error:[/] Not an lgit repository.")
        return

    console.print(f"[bold green]Starting dashboard server at http://localhost:{port}...[/]")
    
    class DashboardHandler(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/data":
                self.send_response(200)
                self.send_header("Content-type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                
                # Assemble full state
                history = [c.to_dict() for c in engine.get_history()]
                branches = {b: engine.storage.get_branch_head(b) for b in engine.storage.list_branches()}
                tags = {t: engine.storage.get_tag_commit(t) for t in engine.storage.list_tags()}
                current_branch = engine.storage.get_head()
                
                state = {
                    "commits": history,
                    "branches": branches,
                    "tags": tags,
                    "currentBranch": current_branch
                }
                self.wfile.write(json.dumps(state).encode())
            elif self.path in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(DASHBOARD_HTML.encode())
            else:
                super().do_GET()

    # Disable logging to keep terminal clean
    DashboardHandler.log_message = lambda *args: None

    try:
        with socketserver.TCPServer(("", port), DashboardHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        console.print("\n[yellow]Dashboard stopped.[/]")
    except Exception as e:
        console.print(f"[bold red]Failed to start server:[/] {e}")

if __name__ == "__main__":
    cli()
