"""Gestiona el performance de campañas generadas desde historial.jsonl."""

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

app = typer.Typer(help="Gestiona el performance de campañas Instagram", add_completion=False)
console = Console(highlight=False)
OK = "[bold green]>[/bold green]"

NIVELES = {"1": "alta", "2": "media", "3": "baja", "a": "alta", "m": "media", "b": "baja"}


def _leer_historial(slug_marca: str) -> list[dict]:
    ruta = ROOT / "marcas" / slug_marca / "historial.jsonl"
    if not ruta.exists():
        return []
    entradas = []
    with ruta.open(encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if linea:
                entradas.append(json.loads(linea))
    return entradas


def _guardar_historial(slug_marca: str, entradas: list[dict]) -> None:
    ruta = ROOT / "marcas" / slug_marca / "historial.jsonl"
    with ruta.open("w", encoding="utf-8") as f:
        for entrada in entradas:
            f.write(json.dumps(entrada, ensure_ascii=False) + "\n")


@app.command("marcar")
def cmd_marcar(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca (ej: aceite-olein)"),
    solo_sin_marcar: bool = typer.Option(
        True, "--solo-sin-marcar/--todas",
        help="Mostrar solo las campañas sin marcar (default) o todas"
    ),
) -> None:
    """Marca el performance de campañas: alta / media / baja.

    Usa 1/a=alta, 2/m=media, 3/b=baja. Enter para saltar sin marcar.
    Las campañas 'alta' se inyectan en el próximo prompt de Groq como referencia.
    """
    entradas = _leer_historial(marca)
    if not entradas:
        console.print(f"[yellow]No hay historial para {marca}[/yellow]")
        raise typer.Exit(0)

    pendientes = (
        [e for e in entradas if not e.get("performance")]
        if solo_sin_marcar
        else entradas
    )

    if not pendientes:
        console.print(f"{OK} Todas las campañas ya tienen performance marcado.")
        raise typer.Exit(0)

    console.print(
        Panel(
            f"[bold]{len(pendientes)} campañas para marcar[/bold]\n"
            "[dim]1/a = alta · 2/m = media · 3/b = baja · Enter = saltar[/dim]",
            style="cyan",
        )
    )

    tabla = Table(show_header=True, header_style="bold cyan", show_lines=True)
    tabla.add_column("#", width=3)
    tabla.add_column("Campaña", style="white")
    tabla.add_column("Tipo", width=12)
    tabla.add_column("Fecha", width=12)
    tabla.add_column("Performance", width=12)
    tabla.add_column("Imágenes", width=8)

    for i, e in enumerate(pendientes, 1):
        perf = e.get("performance") or "[dim]—[/dim]"
        if perf == "alta":
            perf = "[bold green]alta[/bold green]"
        elif perf == "media":
            perf = "[yellow]media[/yellow]"
        elif perf == "baja":
            perf = "[red]baja[/red]"
        tabla.add_row(
            str(i),
            e.get("campaña", ""),
            e.get("tipo", ""),
            (e.get("fecha", "")[:10]),
            perf,
            str(len(e.get("imagenes", []))),
        )
    console.print(tabla)

    modificado = False
    for e in pendientes:
        console.print(
            f"\n[bold cyan]{e.get('campaña')}[/bold cyan]  "
            f"[dim]{e.get('tipo', '')} · {e.get('fecha', '')[:10]}[/dim]"
        )
        resp = typer.prompt("Performance [1/a=alta, 2/m=media, 3/b=baja, Enter=saltar]", default="")
        nivel = NIVELES.get(resp.lower().strip())
        if nivel:
            # Buscar en entradas originales y actualizar
            for entrada in entradas:
                if (
                    entrada.get("campaña") == e.get("campaña")
                    and entrada.get("fecha") == e.get("fecha")
                ):
                    entrada["performance"] = nivel
                    modificado = True
                    console.print(f"{OK} Marcado como [bold]{nivel}[/bold]")
                    break
        else:
            console.print("[dim]Saltado[/dim]")

    if modificado:
        _guardar_historial(marca, entradas)
        n_alta = sum(1 for e in entradas if e.get("performance") == "alta")
        console.print(f"\n{OK} Historial guardado. Campañas de alta performance: [bold green]{n_alta}[/bold green]")
        console.print(
            "[dim]Las campañas 'alta' se usarán como referencia en la próxima generación con --refresh[/dim]"
        )


@app.command("ver")
def cmd_ver(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca"),
    nivel: Optional[str] = typer.Option(None, "--nivel", help="Filtrar por: alta, media, baja"),
) -> None:
    """Muestra el historial de campañas con su performance."""
    entradas = _leer_historial(marca)
    if not entradas:
        console.print(f"[yellow]No hay historial para {marca}[/yellow]")
        raise typer.Exit(0)

    if nivel:
        entradas = [e for e in entradas if e.get("performance") == nivel]

    tabla = Table(
        title=f"Historial de campañas — {marca}" + (f" (solo {nivel})" if nivel else ""),
        header_style="bold cyan",
        show_lines=True,
    )
    tabla.add_column("Campaña", style="white")
    tabla.add_column("Tipo", width=12)
    tabla.add_column("Fecha", width=12)
    tabla.add_column("Performance", width=12)
    tabla.add_column("Imágenes", width=8)

    for e in reversed(entradas):
        perf = e.get("performance") or "—"
        color = {"alta": "bold green", "media": "yellow", "baja": "red"}.get(perf, "dim")
        tabla.add_row(
            e.get("campaña", ""),
            e.get("tipo", ""),
            e.get("fecha", "")[:10],
            f"[{color}]{perf}[/{color}]",
            str(len(e.get("imagenes", []))),
        )
    console.print(tabla)

    n_total = len(entradas)
    n_alta = sum(1 for e in entradas if e.get("performance") == "alta")
    n_sin = sum(1 for e in entradas if not e.get("performance"))
    console.print(f"\nTotal: {n_total} · Alta: [green]{n_alta}[/green] · Sin marcar: [yellow]{n_sin}[/yellow]")


@app.command("exportar")
def cmd_exportar(
    marca: str = typer.Option(..., "--marca", help="Slug de la marca"),
) -> None:
    """Exporta resumen de campañas de alto performance para inyectar manualmente en prompts."""
    entradas = _leer_historial(marca)
    alta = [e for e in entradas if e.get("performance") == "alta"]

    if not alta:
        console.print(f"[yellow]No hay campañas de alto performance para {marca}[/yellow]")
        console.print("[dim]Usa 'marcar' primero para calificar campañas.[/dim]")
        raise typer.Exit(0)

    console.print(
        Panel(
            f"[bold green]{len(alta)} campañas de alto performance — {marca}[/bold green]\n"
            "[dim]Bloque listo para copiar al brand-kit como referencia de Groq:[/dim]",
            style="green",
        )
    )

    for e in alta:
        console.print(f"\n[bold cyan]{e.get('campaña')}[/bold cyan]")
        console.print(f"  Tipo: {e.get('tipo', '')} | Fecha: {e.get('fecha', '')[:10]}")
        if e.get("imagenes"):
            console.print(f"  Imágenes: {', '.join(e['imagenes'][:3])}")


if __name__ == "__main__":
    app()
