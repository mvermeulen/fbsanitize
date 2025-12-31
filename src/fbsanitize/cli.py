"""Command-line interface for fbsanitize."""

import json
import logging
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from fbsanitize.analyzer import FacebookAnalyzer
from fbsanitize.config import Config
from fbsanitize.extractor import FacebookDataExtractor
from fbsanitize.sanitizer import FacebookSanitizer

console = Console()
logger = logging.getLogger(__name__)


@click.group()
@click.version_option(version="0.1.0")
def main():
    """Facebook Content Sanitizer - Analyze and sanitize Facebook data using Ollama AI."""
    pass


@main.command()
@click.argument("archive", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    default="analysis_report.json",
    help="Output file for analysis report",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    help="Custom configuration file",
)
def analyze(archive: Path, output: Path, config: Optional[Path]):
    """Analyze a Facebook archive and generate sanitization suggestions.

    ARCHIVE: Path to the Facebook ZIP archive
    """
    try:
        # Load configuration
        cfg = Config.load(config)
        cfg.setup_logging()

        console.print(f"\n[bold blue]Analyzing Facebook archive:[/bold blue] {archive}")

        # Extract and parse data
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Extracting archive...", total=None)

            extractor = FacebookDataExtractor(archive)
            posts, messages = extractor.extract_and_parse()

            progress.update(
                task,
                description=f"Extracted {len(posts)} posts and {len(messages)} messages",
            )

        console.print(
            f"[green]✓[/green] Found {len(posts)} posts and {len(messages)} messages"
        )

        # Analyze content
        analyzer = FacebookAnalyzer(cfg)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing posts...", total=None)
            post_suggestions = analyzer.analyze_posts(posts)

            progress.update(task, description="Analyzing messages...")
            message_suggestions = analyzer.analyze_messages(messages)

        all_suggestions = post_suggestions + message_suggestions

        console.print(
            f"[green]✓[/green] Analysis complete: {len(all_suggestions)} suggestions generated"
        )

        # Create report
        report = analyzer.create_report(
            str(archive), posts, messages, all_suggestions
        )

        # Save report
        output.parent.mkdir(parents=True, exist_ok=True)
        with open(output, "w") as f:
            json.dump(report.model_dump(mode="json"), f, indent=2, default=str)

        console.print(f"[green]✓[/green] Report saved to {output}")

        # Display summary
        _display_summary(report)

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}", style="bold red")
        logger.exception("Analysis failed")
        sys.exit(1)


@main.command()
@click.argument("archive", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    help="Output file for sanitized data or preview",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Preview changes without modifying data",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    help="Custom configuration file",
)
@click.option(
    "--report",
    "-r",
    type=click.Path(exists=True, path_type=Path),
    help="Use existing analysis report (skip re-analysis)",
)
def sanitize(
    archive: Path,
    output: Optional[Path],
    dry_run: bool,
    config: Optional[Path],
    report: Optional[Path],
):
    """Sanitize Facebook content based on AI suggestions.

    ARCHIVE: Path to the Facebook ZIP archive
    """
    try:
        # Load configuration
        cfg = Config.load(config)
        cfg.setup_logging()

        if dry_run:
            console.print(
                "\n[bold yellow]DRY RUN MODE:[/bold yellow] No changes will be made"
            )

        console.print(f"\n[bold blue]Sanitizing Facebook archive:[/bold blue] {archive}")

        # Load or create analysis report
        if report:
            console.print(f"Loading existing report: {report}")
            with open(report, "r") as f:
                report_data = json.load(f)
            # Note: Would need to reconstruct AnalysisReport from JSON
            # For now, re-analyze
            console.print("[yellow]Note: Re-analyzing (report loading not yet implemented)[/yellow]")

        # Extract and parse data
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Extracting archive...", total=None)

            extractor = FacebookDataExtractor(archive)
            posts, messages = extractor.extract_and_parse()

        # Analyze content
        analyzer = FacebookAnalyzer(cfg)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing content...", total=None)
            post_suggestions = analyzer.analyze_posts(posts)
            message_suggestions = analyzer.analyze_messages(messages)

        all_suggestions = post_suggestions + message_suggestions
        analysis_report = analyzer.create_report(
            str(archive), posts, messages, all_suggestions
        )

        # Sanitize
        sanitizer = FacebookSanitizer(cfg)

        if dry_run:
            # Preview mode
            preview = sanitizer.preview_sanitization(posts, messages, analysis_report)

            if output:
                with open(output, "w") as f:
                    json.dump(preview, f, indent=2, default=str)
                console.print(f"[green]✓[/green] Preview saved to {output}")
            else:
                _display_preview(preview)

        else:
            # Create backup
            backup_path = sanitizer.create_backup(archive)
            console.print(f"[green]✓[/green] Backup created: {backup_path}")

            # Apply sanitization
            sanitized_posts = sanitizer.sanitize_posts(posts, all_suggestions)
            sanitized_messages = sanitizer.sanitize_messages(messages, all_suggestions)

            console.print(
                f"[green]✓[/green] Sanitized {len(sanitized_posts)} posts and {len(sanitized_messages)} messages"
            )

            # Generate change log
            change_log_path = output or Path("sanitization_log.json")
            sanitizer.generate_change_log(analysis_report, change_log_path)

            console.print(f"[green]✓[/green] Change log saved to {change_log_path}")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}", style="bold red")
        logger.exception("Sanitization failed")
        sys.exit(1)


@main.command()
@click.argument("report_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--format",
    "-f",
    type=click.Choice(["json", "html", "text"]),
    default="text",
    help="Output format",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    help="Output file (default: stdout for text)",
)
def report(report_file: Path, format: str, output: Optional[Path]):
    """Generate a detailed report from analysis results.

    REPORT_FILE: Path to the analysis report JSON file
    """
    try:
        with open(report_file, "r") as f:
            report_data = json.load(f)

        if format == "json":
            output_data = json.dumps(report_data, indent=2)
            if output:
                with open(output, "w") as f:
                    f.write(output_data)
                console.print(f"[green]✓[/green] Report saved to {output}")
            else:
                console.print(output_data)

        elif format == "text":
            _display_text_report(report_data)

        elif format == "html":
            html_output = _generate_html_report(report_data)
            if output:
                with open(output, "w") as f:
                    f.write(html_output)
                console.print(f"[green]✓[/green] HTML report saved to {output}")
            else:
                console.print("[yellow]HTML format requires --output option[/yellow]")

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}", style="bold red")
        sys.exit(1)


def _display_summary(report):
    """Display analysis summary."""
    stats = report.get_summary_stats()

    console.print("\n[bold]Analysis Summary:[/bold]")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", justify="right")

    table.add_row("Total Items Analyzed", str(report.total_items_analyzed))
    table.add_row("Total Suggestions", str(stats["total_suggestions"]))

    if stats["total_suggestions"] > 0:
        table.add_row(
            "Average Confidence", f"{stats['average_confidence']:.2f}"
        )

    console.print(table)

    if stats["by_severity"]:
        console.print("\n[bold]By Severity:[/bold]")
        for severity, count in stats["by_severity"].items():
            console.print(f"  {severity}: {count}")

    if stats["by_category"]:
        console.print("\n[bold]By Category:[/bold]")
        for category, count in stats["by_category"].items():
            console.print(f"  {category}: {count}")


def _display_preview(preview):
    """Display sanitization preview."""
    console.print("\n[bold]Sanitization Preview:[/bold]")
    console.print(f"Total items: {preview['total_items']}")
    console.print(f"Items to change: {preview['items_to_change']}")

    if preview["examples"]:
        console.print("\n[bold]Example Changes:[/bold]")
        for i, example in enumerate(preview["examples"], 1):
            console.print(f"\n[cyan]Example {i} ({example['type']}):[/cyan]")
            console.print(f"[dim]Before:[/dim] {example['before'][:100]}...")
            console.print(f"[dim]After:[/dim] {example['after'][:100]}...")


def _display_text_report(report_data):
    """Display text format report."""
    console.print("\n[bold]Facebook Content Analysis Report[/bold]")
    console.print(f"Archive: {report_data['archive_path']}")
    console.print(f"Analyzed: {report_data['analysis_timestamp']}")
    console.print(f"Model: {report_data['model_used']}")
    console.print(f"Total Items: {report_data['total_items_analyzed']}")
    console.print(f"Suggestions: {len(report_data['suggestions'])}")

    if report_data["suggestions"]:
        console.print("\n[bold]Suggestions:[/bold]")
        for i, suggestion in enumerate(report_data["suggestions"][:10], 1):
            console.print(f"\n{i}. [{suggestion['severity'].upper()}] {suggestion['risk_category']}")
            console.print(f"   Action: {suggestion['suggested_action']}")
            console.print(f"   Reasoning: {suggestion['reasoning']}")
            console.print(f"   Snippet: {suggestion['snippet'][:80]}...")

        if len(report_data["suggestions"]) > 10:
            console.print(f"\n... and {len(report_data['suggestions']) - 10} more")


def _generate_html_report(report_data):
    """Generate HTML report."""
    # Simple HTML template
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Facebook Content Analysis Report</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            h1 {{ color: #1877f2; }}
            .summary {{ background: #f0f2f5; padding: 20px; border-radius: 8px; }}
            .suggestion {{ border-left: 4px solid #1877f2; padding: 10px; margin: 10px 0; }}
            .high {{ border-left-color: #dc3545; }}
            .medium {{ border-left-color: #ffc107; }}
            .low {{ border-left-color: #28a745; }}
        </style>
    </head>
    <body>
        <h1>Facebook Content Analysis Report</h1>
        <div class="summary">
            <p><strong>Archive:</strong> {report_data['archive_path']}</p>
            <p><strong>Analyzed:</strong> {report_data['analysis_timestamp']}</p>
            <p><strong>Model:</strong> {report_data['model_used']}</p>
            <p><strong>Total Items:</strong> {report_data['total_items_analyzed']}</p>
            <p><strong>Suggestions:</strong> {len(report_data['suggestions'])}</p>
        </div>
        <h2>Suggestions</h2>
    """

    for suggestion in report_data["suggestions"]:
        html += f"""
        <div class="suggestion {suggestion['severity']}">
            <h3>{suggestion['risk_category']} - {suggestion['severity'].upper()}</h3>
            <p><strong>Action:</strong> {suggestion['suggested_action']}</p>
            <p><strong>Reasoning:</strong> {suggestion['reasoning']}</p>
            <p><strong>Snippet:</strong> {suggestion['snippet']}</p>
            <p><strong>Confidence:</strong> {suggestion['confidence']:.2f}</p>
        </div>
        """

    html += """
    </body>
    </html>
    """

    return html


if __name__ == "__main__":
    main()
