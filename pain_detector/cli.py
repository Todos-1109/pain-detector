"""
pain_detector/cli.py
CLI entry point using Typer.
"""
import typer
from rich.console import Console
from rich.table import Table
from pathlib import Path

app = typer.Typer(
    name="pain-detector",
    help="Find unmet pain points in niches by analyzing Reddit discussions."
)
console = Console()


@app.command()
def collect(
    subreddit: str = typer.Argument(..., help="Subreddit name without r/"),
    limit: int = typer.Option(500, "--limit", "-l", help="Maximum posts to collect"),
    include_comments: bool = typer.Option(True, "--comments/--no-comments", help="Also collect comments")
):
    """Collect posts and comments from a subreddit."""
    from .collector import get_posts, get_comments
    from .db import init_db, save_signals, get_signal_count
    
    init_db()
    
    with console.status(f"[bold green]Collecting from r/{subreddit}..."):
        signals = get_posts(subreddit, limit)
        console.print(f"  Collected {len(signals)} posts")
        
        if include_comments:
            comments = get_comments(subreddit, limit)
            signals.extend(comments)
            console.print(f"  Collected {len(comments)} comments")
        
        saved = save_signals(signals)
    
    total = get_signal_count()
    console.print(f"\n[bold green]✓[/] Saved {saved} new signals. Total in database: {total}")


@app.command()
def filter(
    min_markers: int = typer.Option(1, "--min-markers", "-m", help="Minimum pain markers required")
):
    """Filter signals by pain markers."""
    from .filter import filter_signals
    from .db import get_signals, save_filtered_signals, get_filtered_count
    
    signals = get_signals()
    if not signals:
        console.print("[red]No signals in database. Run 'collect' first.[/]")
        raise typer.Exit(1)
    
    with console.status("[bold green]Filtering signals..."):
        filtered = filter_signals(signals, min_markers)
        saved = save_filtered_signals(filtered)
    
    total = get_filtered_count()
    pct = (len(filtered) / len(signals)) * 100 if signals else 0
    console.print(f"\n[bold green]✓[/] Found {len(filtered)} signals with pain markers ({pct:.1f}%)")
    console.print(f"  Total filtered signals in database: {total}")


@app.command()
def extract(
    batch_size: int = typer.Option(20, "--batch-size", "-b", help="Signals per API batch")
):
    """Extract structured pain points using Claude."""
    from .extractor import extract_batch
    from .db import get_filtered_signals, save_pain_points, get_pain_count
    
    signals = get_filtered_signals()
    if not signals:
        console.print("[red]No filtered signals. Run 'filter' first.[/]")
        raise typer.Exit(1)
    
    console.print(f"Extracting pain points from {len(signals)} signals...")
    
    all_pains = []
    for i in range(0, len(signals), batch_size):
        batch = signals[i:i+batch_size]
        with console.status(f"[bold green]Processing batch {i//batch_size + 1}..."):
            pains = extract_batch(batch)
            all_pains.extend(pains)
            console.print(f"  Batch {i//batch_size + 1}: {len(pains)} pain points extracted")
    
    valid_pains = [p for p in all_pains if p.valid]
    save_pain_points(valid_pains)
    
    console.print(f"\n[bold green]✓[/] Extracted {len(valid_pains)} valid pain points")
    console.print(f"  Total pain points in database: {get_pain_count()}")


@app.command()
def group(
    threshold: float = typer.Option(0.75, "--threshold", "-t", help="Similarity threshold (0-1)")
):
    """Group similar pain points into clusters."""
    from .grouper import group_pains
    from .db import get_pain_points
    
    pains = get_pain_points()
    if not pains:
        console.print("[red]No pain points. Run 'extract' first.[/]")
        raise typer.Exit(1)
    
    with console.status("[bold green]Grouping pain points..."):
        clusters = group_pains(pains, threshold)
    
    console.print(f"\n[bold green]✓[/] Created {len(clusters)} clusters from {len(pains)} pain points")
    
    table = Table(title="Top 5 Pain Clusters")
    table.add_column("#", style="cyan")
    table.add_column("Frequency", style="magenta")
    table.add_column("Problem", style="green")
    
    for i, cluster in enumerate(clusters[:5]):
        table.add_row(
            str(i + 1),
            str(cluster.frequency),
            cluster.representative.problem[:80] + "..." if len(cluster.representative.problem) > 80 else cluster.representative.problem
        )
    
    console.print(table)


@app.command()
def report(
    top: int = typer.Option(10, "--top", "-n", help="Number of top pain points"),
    output: str = typer.Option("report.md", "--output", "-o", help="Output filename")
):
    """Generate Markdown report."""
    from .reporter import generate_report
    from .grouper import group_pains
    from .db import get_pain_points, get_signal_count, get_filtered_count
    from .config import settings
    
    pains = get_pain_points()
    if not pains:
        console.print("[red]No pain points. Run 'extract' first.[/]")
        raise typer.Exit(1)
    
    with console.status("[bold green]Generating report..."):
        clusters = group_pains(pains)
        stats = {
            "signals_analyzed": get_signal_count(),
            "filtered": get_filtered_count(),
            "pains_found": len(pains)
        }
        report_content = generate_report(clusters[:top], stats)
        
        output_path = settings.output_dir / output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report_content)
    
    console.print(f"\n[bold green]✓[/] Report saved to {output_path}")


@app.command()
def analyze(
    subreddit: str = typer.Argument(..., help="Subreddit name without r/"),
    limit: int = typer.Option(500, "--limit", "-l", help="Maximum posts to collect"),
    top: int = typer.Option(10, "--top", "-n", help="Number of top pain points in report"),
    output: str = typer.Option(None, "--output", "-o", help="Output filename")
):
    """Full pipeline: collect -> filter -> extract -> group -> report."""
    from .collector import collect_all
    from .filter import filter_signals
    from .extractor import extract_batch
    from .grouper import group_pains
    from .reporter import generate_report
    from .db import init_db, save_signals, save_filtered_signals, save_pain_points
    from .config import settings
    
    if output is None:
        output = f"{subreddit}_report.md"
    
    init_db()
    
    console.print(f"\n[bold cyan]Step 1/5:[/] Collecting from r/{subreddit}")
    with console.status("[green]Collecting..."):
        signals = collect_all(subreddit, limit, limit // 2)
        save_signals(signals)
    console.print(f"  ✓ Collected {len(signals)} signals")
    
    console.print(f"\n[bold cyan]Step 2/5:[/] Filtering by pain markers")
    with console.status("[green]Filtering..."):
        filtered = filter_signals(signals)
        save_filtered_signals(filtered)
    console.print(f"  ✓ Found {len(filtered)} signals with pain markers")
    
    console.print(f"\n[bold cyan]Step 3/5:[/] Extracting pain points")
    all_pains = []
    batch_size = settings.extraction_batch_size
    for i in range(0, len(filtered), batch_size):
        batch = filtered[i:i+batch_size]
        with console.status(f"[green]Processing batch {i//batch_size + 1}/{(len(filtered)-1)//batch_size + 1}..."):
            pains = extract_batch(batch)
            all_pains.extend(pains)
    valid_pains = [p for p in all_pains if p.valid]
    save_pain_points(valid_pains)
    console.print(f"  ✓ Extracted {len(valid_pains)} pain points")
    
    console.print(f"\n[bold cyan]Step 4/5:[/] Grouping similar pains")
    with console.status("[green]Grouping..."):
        clusters = group_pains(valid_pains)
    console.print(f"  ✓ Created {len(clusters)} clusters")
    
    console.print(f"\n[bold cyan]Step 5/5:[/] Generating report")
    with console.status("[green]Writing report..."):
        stats = {
            "signals_analyzed": len(signals),
            "filtered": len(filtered),
            "pains_found": len(valid_pains)
        }
        report_content = generate_report(clusters[:top], stats, subreddit)
        
        output_path = settings.output_dir / output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report_content)
    
    console.print(f"\n[bold green]✓ Done![/] Report saved to {output_path}")
    
    table = Table()
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Signals collected", str(len(signals)))
    table.add_row("With pain markers", str(len(filtered)))
    table.add_row("Pain points extracted", str(len(valid_pains)))
    table.add_row("Clusters found", str(len(clusters)))
    console.print(table)


@app.command()
def status():
    """Show database status."""
    from .db import init_db, get_signal_count, get_filtered_count, get_pain_count
    
    init_db()
    
    table = Table(title="Pain Detector Status")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", style="green")
    
    table.add_row("Raw signals", str(get_signal_count()))
    table.add_row("Filtered signals", str(get_filtered_count()))
    table.add_row("Pain points", str(get_pain_count()))
    
    console.print(table)


if __name__ == "__main__":
    app()
