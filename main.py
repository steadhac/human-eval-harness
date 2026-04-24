"""
human-eval-harness
------------------
Score LLM outputs side-by-side and compute evaluation metrics.

Usage:
    python main.py                  # score all responses interactively
    python main.py --report         # show summary report from saved scores
    python main.py --response R001  # score a specific response
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, IntPrompt
from rich import box

from metrics import cohen_kappa, kappa_interpretation, preference_stats, average_scores

console = Console()

DATA_PATH = Path("data/responses.json")
SCORES_PATH = Path("data/scores.json")


def load_responses() -> list[dict]:
    """Load response pairs from DATA_PATH."""
    with open(DATA_PATH) as f:
        return json.load(f)


def load_scores() -> list[dict]:
    """Load persisted scores, returning an empty list if none exist yet."""
    if not SCORES_PATH.exists():
        return []
    with open(SCORES_PATH) as f:
        return json.load(f)


def save_scores(scores: list[dict]):
    """Persist the full scores list to SCORES_PATH (overwrites previous file)."""
    SCORES_PATH.parent.mkdir(exist_ok=True)
    with open(SCORES_PATH, "w") as f:
        json.dump(scores, f, indent=2)


def score_response(response: dict, existing_scores: list[dict], rescore: bool = False) -> dict | None:
    """Interactively score one response pair. Returns score dict or None if skipped."""
    response_id = response["id"]

    already = next((s for s in existing_scores if s["id"] == response_id), None)
    if already and not rescore:
        console.print(f"\n[dim]Already scored {response_id} — skipping. Use --rescore to override.[/dim]")
        return None

    console.print(f"\n[bold cyan]─── Response {response_id} ───[/bold cyan]")
    console.print(Panel(response["question"], title="[bold]Question[/bold]", border_style="blue"))

    console.print(Panel(response["model_a"], title="[bold green]Model A[/bold green]", border_style="green"))
    console.print(Panel(response["model_b"], title="[bold yellow]Model B[/bold yellow]", border_style="yellow"))

    console.print("\n[bold]Rate each response on quality (1–5):[/bold]")
    console.print("  1 = Poor  2 = Fair  3 = Acceptable  4 = Good  5 = Excellent\n")

    quality_a = IntPrompt.ask("  Quality score for Model A", default=3)
    quality_a = max(1, min(5, quality_a))

    quality_b = IntPrompt.ask("  Quality score for Model B", default=3)
    quality_b = max(1, min(5, quality_b))

    console.print("\n[bold]Which response is better overall?[/bold]")
    preferred = Prompt.ask("  Preferred", choices=["A", "B", "TIE"], default="TIE")

    notes = Prompt.ask("  Notes (optional)", default="")

    return {
        "id": response_id,
        "quality_a": quality_a,
        "quality_b": quality_b,
        "preferred": preferred,
        "notes": notes,
        "scored_at": datetime.now().isoformat(),
    }


def show_report(scores: list[dict]):
    """Print the per-item score table and aggregate statistics to the console."""
    if not scores:
        console.print("[yellow]No scores found. Run without --report to start scoring.[/yellow]")
        return

    console.print("\n[bold blue]Evaluation Report[/bold blue]\n")

    # Per-item table
    table = Table(box=box.SIMPLE_HEAD)
    table.add_column("ID", style="dim")
    table.add_column("Q(A)", justify="center")
    table.add_column("Q(B)", justify="center")
    table.add_column("Preferred", justify="center")
    table.add_column("Notes")

    pref_colors = {"A": "green", "B": "yellow", "TIE": "dim"}

    for s in scores:
        preferred = s.get("preferred", "?")
        table.add_row(
            s["id"],
            str(s.get("quality_a", "?")),
            str(s.get("quality_b", "?")),
            f"[{pref_colors.get(preferred, 'white')}]{preferred}[/]",
            s.get("notes", "")[:40],
        )
    console.print(table)

    # Aggregate stats
    prefs = preference_stats(scores)
    avgs = average_scores(scores)

    console.print("[bold]Aggregate Statistics[/bold]")
    stats_table = Table(box=box.SIMPLE, show_header=False)
    stats_table.add_column("Metric", style="dim")
    stats_table.add_column("Value")
    stats_table.add_row("Total scored", str(prefs["total"]))
    stats_table.add_row("Model A wins", f"{prefs['wins_a']} ({prefs['win_rate_a']*100:.0f}%)")
    stats_table.add_row("Model B wins", f"{prefs['wins_b']} ({prefs['win_rate_b']*100:.0f}%)")
    stats_table.add_row("Ties", str(prefs["ties"]))
    stats_table.add_row("Avg quality A", str(avgs["avg_quality_a"]))
    stats_table.add_row("Avg quality B", str(avgs["avg_quality_b"]))

    # Cohen's kappa between quality scores (treated as two raters on scale 1-5)
    if len(scores) >= 2:
        a_q = [s["quality_a"] for s in scores]
        b_q = [s["quality_b"] for s in scores]
        kappa = cohen_kappa(a_q, b_q)
        interp = kappa_interpretation(kappa)
        stats_table.add_row("Cohen's κ (quality)", f"{kappa:.2f} — {interp}")

    console.print(stats_table)


def main():
    """Entry point: parse CLI args, run interactive scoring, and display the report."""
    parser = argparse.ArgumentParser(description="Human evaluation harness for LLM outputs.")
    parser.add_argument("--report", "-r", action="store_true", help="Show report from saved scores")
    parser.add_argument("--response", help="Score a specific response by ID")
    parser.add_argument("--rescore", action="store_true", help="Re-score items that were already scored")
    args = parser.parse_args()

    if not DATA_PATH.exists():
        console.print(f"[red]Responses file not found: {DATA_PATH}[/red]")
        sys.exit(1)

    responses = load_responses()
    scores = load_scores()

    if args.report:
        show_report(scores)
        return

    console.print("\n[bold blue]Human Evaluation Harness[/bold blue]")
    console.print("Score LLM responses side-by-side. Scores are saved after each item.\n")

    if args.response:
        target = next((r for r in responses if r["id"] == args.response), None)
        if not target:
            console.print(f"[red]Response ID not found: {args.response}[/red]")
            sys.exit(1)
        responses = [target]

    scored_count = 0
    for response in responses:
        result = score_response(response, scores, rescore=args.rescore)
        if result:
            scores = [s for s in scores if s["id"] != result["id"]]
            scores.append(result)
            save_scores(scores)
            scored_count += 1
            console.print(f"  [green]Saved score for {response['id']}[/green]")

    if scored_count > 0:
        console.print(f"\n[bold green]Scored {scored_count} response(s). Run --report to see summary.[/bold green]")
    else:
        console.print("\n[dim]Nothing new to score.[/dim]")

    show_report(scores)


if __name__ == "__main__":
    main()
