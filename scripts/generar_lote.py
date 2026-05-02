"""CLI para ejecutar generaciones de imagen por lotes desde un archivo YAML."""

import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import fal_client
import typer
import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.utils.brand_loader import cargar_brand_kit, obtener_por_ruta, obtener_producto
from scripts.utils.output_manager import generar_nombre_archivo, guardar_desde_url
from scripts.utils.prompt_composer import (
    cargar_plantilla,
    componer_prompt,
    extraer_parametros,
    extraer_seccion_prompt,
    inyectar_base,
)

load_dotenv(ROOT / ".env")

app = typer.Typer(
    help="Ejecuta generaciones de imagen por lotes desde un archivo YAML",
    add_completion=False,
)
console = Console()


@dataclass
class ResultadoItem:
    marca: str
    producto: str
    plantilla: str
    variaciones: int
    archivos: list[str] = field(default_factory=list)
    error: Optional[str] = None
    coste_real: float = 0.0
    tiempo_s: float = 0.0

    @property
    def ok(self) -> bool:
        return self.error is None


def _cargar_modelos() -> dict:
    ruta = ROOT / "config" / "modelos.yaml"
    with ruta.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _resolver_endpoint(
    modelos: dict,
    brand_kit: dict,
    modelo_override: Optional[str],
    fm: dict,
) -> tuple[str, float]:
    if modelo_override:
        cfg = modelos.get("imagen", {}).get(modelo_override)
        if not cfg:
            raise ValueError(f"Modelo '{modelo_override}' no encontrado en modelos.yaml")
        return cfg["endpoint"], cfg.get("coste_aprox_usd", 0.0)
    ref = fm.get("modelo_recomendado_ref")
    if ref:
        try:
            endpoint_obj = obtener_por_ruta(brand_kit, ref)
            for cfg in modelos.get("imagen", {}).values():
                if cfg.get("endpoint") == endpoint_obj:
                    return cfg["endpoint"], cfg.get("coste_aprox_usd", 0.0)
            return endpoint_obj, 0.0
        except (KeyError, TypeError):
            pass
    cfg = modelos["imagen"]["flux-pro-ultra"]
    return cfg["endpoint"], cfg.get("coste_aprox_usd", 0.0)


def _ejecutar_con_reintentos(fn, reintentos: int = 3, espera_base: float = 2.0):
    """Ejecuta fn con backoff exponencial ante fallos de red o API."""
    ultimo_error: Exception | None = None
    for intento in range(reintentos):
        try:
            return fn()
        except Exception as exc:
            ultimo_error = exc
            if intento < reintentos - 1:
                espera = espera_base * (2 ** intento)
                console.print(
                    f"    [yellow]Reintento {intento + 1}/{reintentos - 1} "
                    f"en {espera:.0f}s: {exc}[/yellow]"
                )
                time.sleep(espera)
    raise ultimo_error  # type: ignore[misc]


def _procesar_item(
    item: dict,
    modelos: dict,
    pausa_s: float,
    es_ultimo: bool,
) -> ResultadoItem:
    """Ejecuta todas las variaciones de un item del lote."""
    marca = item["marca"]
    producto_id = item["producto"]
    plantilla_nombre = item["plantilla"]
    variaciones = item.get("variaciones", 1)
    modelo_override = item.get("modelo")

    resultado = ResultadoItem(
        marca=marca,
        producto=producto_id,
        plantilla=plantilla_nombre,
        variaciones=variaciones,
    )
    inicio = time.time()

    try:
        brand_kit = cargar_brand_kit(marca, ROOT)
        datos_producto = obtener_producto(brand_kit, producto_id)

        ruta_plantilla = (
            ROOT / "marcas" / marca / "prompts-maestros" / f"{plantilla_nombre}.md"
        )
        if not ruta_plantilla.exists():
            raise FileNotFoundError(f"Plantilla no encontrada: {ruta_plantilla}")

        fm, cuerpo = cargar_plantilla(ruta_plantilla)
        ruta_base = ROOT / "marcas" / marca / "prompts-maestros" / "plantilla-base.md"
        if ruta_base.exists():
            _, cuerpo_base = cargar_plantilla(ruta_base)
            cuerpo = inyectar_base(cuerpo, cuerpo_base)

        prompt_compuesto = componer_prompt(cuerpo, brand_kit, datos_producto)
        prompt_final = extraer_seccion_prompt(prompt_compuesto)
        params = extraer_parametros(prompt_compuesto)
        endpoint, coste_unit = _resolver_endpoint(modelos, brand_kit, modelo_override, fm)

        argumentos = {
            "prompt": prompt_final,
            "num_inference_steps": params.get("num_inference_steps", 30),
            "guidance_scale": params.get("guidance_scale", 3.5),
        }

        for i in range(variaciones):
            r = _ejecutar_con_reintentos(
                lambda: fal_client.run(endpoint, arguments=argumentos)
            )
            imagenes = r.get("images") or []
            if isinstance(imagenes, dict):
                imagenes = [imagenes]
            for img in imagenes:
                url: str = img["url"] if isinstance(img, dict) else img
                ext = "jpg" if url.lower().endswith(".jpg") else "png"
                ruta_destino = generar_nombre_archivo(
                    marca, producto_id, plantilla_nombre, ext, ROOT
                )
                guardar_desde_url(url, ruta_destino)
                resultado.archivos.append(ruta_destino.name)
            resultado.coste_real += coste_unit

            # Pausa entre variaciones y entre items, pero no al final del lote
            if pausa_s > 0 and not (es_ultimo and i == variaciones - 1):
                time.sleep(pausa_s)

    except Exception as exc:
        resultado.error = str(exc)

    resultado.tiempo_s = time.time() - inicio
    return resultado


def _estimar_coste(items: list[dict], modelos: dict) -> float:
    """Calcula el coste estimado total del lote sin ejecutar nada."""
    total = 0.0
    for item in items:
        try:
            bk = cargar_brand_kit(item["marca"], ROOT)
            ruta_p = (
                ROOT
                / "marcas"
                / item["marca"]
                / "prompts-maestros"
                / f"{item['plantilla']}.md"
            )
            fm = cargar_plantilla(ruta_p)[0] if ruta_p.exists() else {}
            _, coste_unit = _resolver_endpoint(modelos, bk, item.get("modelo"), fm)
            total += coste_unit * item.get("variaciones", 1)
        except Exception:
            pass
    return total


def _tabla_resumen(resultados: list[ResultadoItem]) -> Table:
    tabla = Table(title="Resumen del lote", show_header=True, header_style="bold cyan")
    tabla.add_column("Marca", style="cyan")
    tabla.add_column("Producto")
    tabla.add_column("Plantilla")
    tabla.add_column("Var.", justify="right")
    tabla.add_column("Archivos", justify="right")
    tabla.add_column("Coste", justify="right")
    tabla.add_column("Tiempo", justify="right")
    tabla.add_column("Estado")

    for r in resultados:
        estado = "[green]OK[/green]" if r.ok else "[red]ERROR[/red]"
        tabla.add_row(
            r.marca,
            r.producto,
            r.plantilla,
            str(r.variaciones),
            str(len(r.archivos)),
            f"${r.coste_real:.3f}",
            f"{r.tiempo_s:.1f}s",
            estado,
        )
    return tabla


@app.command()
def ejecutar(
    archivo: str = typer.Argument(
        help="Nombre del archivo YAML en lotes/ (con o sin extensión .yaml)"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Muestra el plan y coste estimado sin generar nada"
    ),
) -> None:
    """Ejecuta un lote de generaciones de imagen definido en un archivo YAML."""
    fal_key = os.getenv("FAL_KEY")
    if not fal_key and not dry_run:
        console.print("[bold red]Error:[/bold red] FAL_KEY no encontrada en .env")
        raise typer.Exit(1)

    # Resolver ruta del YAML
    ruta_yaml = ROOT / "lotes" / (archivo if archivo.endswith(".yaml") else f"{archivo}.yaml")
    if not ruta_yaml.exists():
        console.print(f"[bold red]Error:[/bold red] Archivo no encontrado: {ruta_yaml}")
        raise typer.Exit(1)

    with ruta_yaml.open(encoding="utf-8") as f:
        lote: dict = yaml.safe_load(f)

    nombre_lote = lote.get("nombre", ruta_yaml.stem)
    descripcion = lote.get("descripcion", "")
    pausa_s = float(lote.get("pausa_segundos", 2.0))
    items: list[dict] = lote.get("generaciones", [])

    if not items:
        console.print("[yellow]El archivo de lote no contiene generaciones.[/yellow]")
        raise typer.Exit(0)

    modelos = _cargar_modelos()
    coste_estimado = _estimar_coste(items, modelos)
    total_variaciones = sum(it.get("variaciones", 1) for it in items)

    console.print(
        Panel(
            f"[bold]{nombre_lote}[/bold]"
            + (f"\n{descripcion}" if descripcion else ""),
            title="[blue]Lote de generación[/blue]",
            style="blue",
        )
    )
    console.print(f"[cyan]Items en el lote:[/cyan]   {len(items)}")
    console.print(f"[cyan]Variaciones total:[/cyan]  {total_variaciones}")
    console.print(f"[cyan]Coste estimado:[/cyan]     ~${coste_estimado:.3f} USD")
    console.print(f"[cyan]Pausa entre items:[/cyan]  {pausa_s}s")
    console.print()

    if dry_run:
        # Mostrar tabla de plan sin ejecutar
        plan = Table(title="Plan de ejecución", header_style="bold cyan")
        plan.add_column("#", justify="right")
        plan.add_column("Marca", style="cyan")
        plan.add_column("Producto")
        plan.add_column("Plantilla")
        plan.add_column("Var.", justify="right")
        plan.add_column("Modelo override")
        for i, it in enumerate(items, 1):
            plan.add_row(
                str(i),
                it["marca"],
                it["producto"],
                it["plantilla"],
                str(it.get("variaciones", 1)),
                it.get("modelo") or "—",
            )
        console.print(plan)
        console.print("\n[yellow]--dry-run: no se ha generado nada.[/yellow]")
        raise typer.Exit(0)

    resultados: list[ResultadoItem] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        tarea = progress.add_task("Iniciando...", total=len(items))

        for idx, item in enumerate(items, 1):
            desc = (
                f"[{idx}/{len(items)}] {item['marca']} / "
                f"{item['producto']} / {item['plantilla']}"
            )
            progress.update(tarea, description=desc)

            resultado = _procesar_item(
                item, modelos, pausa_s, es_ultimo=(idx == len(items))
            )
            resultados.append(resultado)

            if resultado.ok:
                for nombre_archivo in resultado.archivos:
                    console.print(f"  [green]✓[/green] {nombre_archivo}")
            else:
                console.print(
                    f"  [red]✗[/red] {item['marca']}/{item['producto']}/"
                    f"{item['plantilla']}: {resultado.error}"
                )

            progress.advance(tarea)

    console.print()
    console.print(_tabla_resumen(resultados))

    ok_count = sum(1 for r in resultados if r.ok)
    err_count = len(resultados) - ok_count
    coste_real = sum(r.coste_real for r in resultados)
    archivos_total = sum(len(r.archivos) for r in resultados)

    console.print(
        f"\n[bold]Completado:[/bold] {ok_count}/{len(resultados)} OK · "
        f"{archivos_total} archivo(s) generado(s) · "
        f"Coste real ~${coste_real:.3f} USD"
    )

    if err_count:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
