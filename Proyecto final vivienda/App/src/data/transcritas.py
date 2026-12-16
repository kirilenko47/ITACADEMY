"""Cifras transcritas a mano de los informes de la ERI (T05e: P05 y la variante (a) de F03) y de notas de prensa del
INE (T05f: R11, R12 y R13; T05g: D08).

El Colegio de Registradores publica la Estadística Registral Inmobiliaria (ERI) solo en informes en PDF (y en notas
web) y no declara licencia abierta: el repositorio no guarda sus ficheros, pero sí las cifras que la app cita, cada
una con su informe, su página (en los PDF), URL y fecha de consulta (`data/transcritas/`, explicado en su `LEEME.md`):

- `fuentes.csv`: un informe por fila (clave, trimestre del informe, título, URL y fecha de consulta).
- `p05.csv`: el índice de ventas repetidas (IPVVR) por trimestre, sus cuatro métodos y la media, de la tabla de un
  solo informe. Cada informe revisa la serie entera: vale la tabla del último, y no se mezclan informes.
- `f03a.csv`: % de compras de vivienda por extranjeros. Un trimestre sale en varios informes (el suyo, el siguiente y
  el del año siguiente): vale la cifra del informe más reciente y las demás se comparan con ella. Las filas
  `variacion_pp` (variación trimestral en puntos que da el texto) se comparan con las cifras de los dos trimestres.

Cada cifra de `f03a.csv` debe salir en su cita, la frase del informe que la da, escrita como en él ("15,98"). `p05.csv`
copia la tabla de una página (sin frase): su media debe ser la de los cuatro métodos. Un error de transcripción que
estas reglas ven hace fallar la serie.

Las notas de prensa del INE dan cifras que sus tablas de INEbase no traen: personas en alojamientos (Censo 2021,
`r11.csv`), personas por tamaño del hogar y en establecimientos colectivos (Censo 2021, `d08.csv`), personas sin hogar
en 2012 (`r12.csv`) y plazas para personas sin hogar de 2006 a 2022 (`r13.csv`). Las lee `read_notes`, con las reglas
de su docstring.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.data.ine import NATIONAL_CODE, NATIONAL_NAME, period_sort_key

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data" / "transcritas"
SOURCES = "fuentes.csv"
REGISTRADORES = "Colegio de Registradores"
INE = "INE"
NOTE_FIELDS = ("periodo", "valor", "fuente", "pagina", "cita")  # notas del INE: las demás columnas son dimensiones
P05_METHODS = {
    "aritmetico": "Aritmético",
    "aritmetico_suavizado": "Aritmético suavizado",
    "geometrico": "Geométrico",
    "geometrico_suavizado": "Geométrico suavizado",
    "media": "Media de los cuatro métodos",
}
SHARE, CHANGE = "porcentaje", "variacion_pp"


@dataclass(frozen=True)
class Transcription:
    """Un fichero de cifras transcritas: hace las veces de fichero del registro (`src/data/sources.py`)."""

    key: str  # "eri_p05": la parte tras el primer "_" es la `tabla` de la salida
    agency: str
    file: str
    series: tuple[str, ...]
    note: str = ""

    @property
    def filename(self) -> str:
        return self.file


TRANSCRIPTIONS: tuple[Transcription, ...] = (
    Transcription("eri_p05", REGISTRADORES, "p05.csv", ("P05",), "IPVVR: tabla de la ERI del 2º trimestre de 2026"),
    Transcription("eri_f03a", REGISTRADORES, "f03a.csv", ("F03",), "% de compras por extranjeros: informes de la ERI"),
    Transcription("notaine_censo2021", INE, "r11.csv", ("R11",), "Personas en alojamientos: nota del Censo 2021"),
    Transcription("notaine_censo2021_miembros", INE, "d08.csv", ("D08",),
                  "Personas por tamaño del hogar y en establecimientos colectivos: nota del Censo 2021"),
    Transcription("notaine_epsh2022", INE, "r12.csv", ("R12",), "Personas sin hogar en 2012: nota de la EPSH 2022"),
    Transcription("notaine_ecapsh", INE, "r13.csv", ("R13",), "Plazas de 2006 a 2024: notas de la ECAPSH"),
)


def by_key() -> dict[str, Transcription]:
    return {item.key: item for item in TRANSCRIPTIONS}


def read_sources(folder: Path = FOLDER) -> pd.DataFrame:
    sources = pd.read_csv(folder / SOURCES, dtype=str, keep_default_na=False)
    if sources["clave"].duplicated().any():
        raise ValueError(f"{SOURCES}: claves repetidas")
    return sources.set_index("clave")


def spanish(text: str) -> str:
    """"15.98" -> "15,98" y "-0.37" -> "0,37": la cifra como la escribe el informe (el signo puede ir en palabras)."""
    return text.lstrip("-").replace(".", ",")


def decimals(text: str) -> int:
    return len(text.split(".", 1)[1]) if "." in text else 0


def national(data: pd.DataFrame) -> pd.DataFrame:
    return data.assign(nivel="nacional", codigo=NATIONAL_CODE, territorio=NATIONAL_NAME)


def used_sources(rows: pd.DataFrame, sources: pd.DataFrame) -> list[dict[str, str]]:
    """Informes citados, del más reciente al más antiguo, con sus páginas: van a los metadatos de la serie."""
    unknown = sorted(set(rows["fuente"]) - set(sources.index))
    if unknown:
        raise ValueError(f"Fuentes sin fila en {SOURCES}: {unknown}")
    out = []
    for key in sorted(set(rows["fuente"]), key=lambda k: period_sort_key(sources.loc[k, "edicion"]), reverse=True):
        pages = sorted({p for p in rows.loc[rows["fuente"] == key, "pagina"] if p}, key=int)
        out.append({"clave": key, **sources.loc[key].to_dict(), "paginas": ", ".join(pages)})
    return out


def read_p05(path: Path, sources: pd.DataFrame) -> pd.DataFrame:
    """IPVVR en formato largo (`metodo`, `valor`). Comprueba la media de los cuatro métodos y que no falte un trimestre."""
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = set(P05_METHODS) - set(table.columns)
    if missing:
        raise ValueError(f"{path.name}: faltan las columnas {sorted(missing)}")
    if table["fuente"].nunique() != 1:
        raise ValueError(f"{path.name}: la tabla mezcla informes ({sorted(set(table['fuente']))}); cada uno revisa la serie")
    if table["periodo"].duplicated().any():
        raise ValueError(f"{path.name}: trimestres repetidos")
    periods = sorted(table["periodo"], key=period_sort_key)
    expected = pd.period_range(periods[0].replace("T", "Q"), periods[-1].replace("T", "Q"), freq="Q")
    if len(expected) != len(periods):
        raise ValueError(f"{path.name}: faltan trimestres entre {periods[0]} y {periods[-1]}")
    values = table[list(P05_METHODS)].astype(float)
    gap = (values[list(P05_METHODS)[:4]].mean(axis=1) - values["media"]).abs()
    # Cuatro cifras con un decimal y una media redondeada a un decimal: como mucho 0,05 + 0,05 de diferencia.
    wrong = table.loc[gap > 0.1 + 1e-9, "periodo"].tolist()
    if wrong:
        raise ValueError(f"{path.name}: la media no es la de los cuatro métodos en {wrong}: ¿error de transcripción?")
    long = table.melt(id_vars=["periodo"], value_vars=list(P05_METHODS), var_name="metodo", value_name="valor")
    long["metodo"] = long["metodo"].map(P05_METHODS)
    long["valor"] = long["valor"].astype(float)
    long = national(long)
    long.attrs["comprobaciones"] = [
        f"{len(table)} trimestres seguidos ({periods[0]} … {periods[-1]}) de un solo informe "
        f"({table['fuente'].iloc[0]}). La media es la de los cuatro métodos en todos (diferencia máxima "
        f"{gap.max():.3f})."
    ]
    long.attrs["detalle"] = {"fuentes": used_sources(table, sources)}
    return long


def check_quotes(table: pd.DataFrame, name: str) -> None:
    """Cada cifra sale en su cita, escrita como en el informe."""
    absent = [f"{row.periodo} ({row.fuente})" for row in table.itertuples() if spanish(row.valor) not in row.cita]
    if absent:
        raise ValueError(f"{name}: cifras que no salen en su cita: {absent}")


def pick_latest(shares: pd.DataFrame, sources: pd.DataFrame, name: str,
                key: tuple[str, ...] = ("periodo",)) -> tuple[pd.DataFrame, int]:
    """La cifra del informe más reciente de cada trimestre (o de cada `key`). Falla si dos informes dan cifras
    distintas tras redondear."""
    shares = shares.assign(_edicion=shares["fuente"].map(lambda k: period_sort_key(sources.loc[k, "edicion"])))
    repeated = 0
    for where, group in shares.groupby(list(key)):
        if len(group) == 1:
            continue
        repeated += 1
        places = min(decimals(value) for value in group["valor"])
        rounded = {round(float(value), places) for value in group["valor"]}
        if len(rounded) > 1:
            label = ", ".join(map(str, where if isinstance(where, tuple) else (where,)))
            raise ValueError(f"{name}: {label} vale {sorted(set(group['valor']))} según el informe")
    latest = shares.sort_values("_edicion", kind="stable").drop_duplicates(list(key), keep="last")
    return latest.drop(columns="_edicion"), repeated


def previous_quarter(period: str) -> str:
    year, quarter = int(period[:4]), int(period[5])
    return f"{year - 1}T4" if quarter == 1 else f"{year}T{quarter - 1}"


def check_changes(changes: pd.DataFrame, shares: pd.DataFrame, name: str) -> list[str]:
    """La variación trimestral del texto frente a las cifras de los dos trimestres. Tolerancia: el redondeo de las tres."""
    level = dict(zip(shares["periodo"], shares["valor"]))
    checked, unchecked = [], []
    order = changes["periodo"].map(period_sort_key)
    for row in changes.assign(_orden=order).sort_values("_orden").itertuples():
        before = previous_quarter(row.periodo)
        if row.periodo not in level or before not in level:
            unchecked.append(row.periodo)
            continue
        tolerance = sum(0.5 * 10 ** -decimals(text) for text in (level[row.periodo], level[before], row.valor)) + 1e-9
        difference = float(level[row.periodo]) - float(level[before])
        if abs(difference - float(row.valor)) > tolerance:
            raise ValueError(f"{name}: {row.periodo}: el texto da {row.valor} puntos y las cifras, {difference:.2f}")
        checked.append(row.periodo)
    lines = [f"{len(checked)} variaciones trimestrales del texto cuadran con las cifras ({', '.join(checked)})."]
    if unchecked:
        lines.append(f"Variaciones sin comprobar, falta el trimestre anterior: {', '.join(unchecked)}.")
    return lines


def read_f03a(path: Path, sources: pd.DataFrame) -> pd.DataFrame:
    """% de compras de vivienda por extranjeros, un valor por trimestre, con sus comprobaciones."""
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    kinds = set(table["tipo"]) - {SHARE, CHANGE}
    if kinds:
        raise ValueError(f"{path.name}: tipos desconocidos {sorted(kinds)}")
    check_quotes(table, path.name)
    used = used_sources(table, sources)
    shares, changes = table[table["tipo"] == SHARE], table[table["tipo"] == CHANGE]
    latest, repeated = pick_latest(shares, sources, path.name)
    periods = sorted(latest["periodo"], key=period_sort_key)
    expected = [str(p).replace("Q", "T") for p in pd.period_range(periods[0].replace("T", "Q"),
                                                                 periods[-1].replace("T", "Q"), freq="Q")]
    gaps = [p for p in expected if p not in set(periods)]
    checks = [f"{len(latest)} trimestres ({periods[0]} … {periods[-1]}) de {len(used)} informes; {repeated} salen en "
              f"más de un informe y coinciden. Vale la cifra del informe más reciente."]
    if gaps:
        checks.append(f"Trimestres sin cifra en los informes leídos: {', '.join(gaps)}.")
    checks += check_changes(changes, latest, path.name)
    out = national(latest[["periodo"]].assign(valor=latest["valor"].astype(float)))
    out.attrs["comprobaciones"] = checks
    out.attrs["detalle"] = {"fuentes": used}
    return out


def count(number: int, singular: str, plural: str = "") -> str:
    """"1 cifra", "3 cifras"."""
    return f"{number} {singular if number == 1 else plural or singular + 's'}"


def written_forms(value: str) -> tuple[str, ...]:
    """Cómo escribe el INE una cifra: con punto de miles y coma decimal en el texto y las tablas ("7.199", "85,6") y sin
    punto de miles en los datos de los gráficos de sus notas web ("13033")."""
    integer, _, fraction = value.lstrip("-").partition(".")
    tail = f",{fraction}" if fraction else ""
    return tuple(dict.fromkeys((f"{int(integer):,}".replace(",", ".") + tail, integer + tail)))


def find_figure(value: str, quote: str, start: int = 0) -> int:
    """Dónde acaba la cifra en la cita, buscando desde `start`, o -1 si no sale. "2.607" no vale dentro de "12.607"."""
    ends = [match.end() for form in written_forms(value)
            if (match := re.search(rf"(?<![\d.,]){re.escape(form)}(?!\d|[.,]\d)", quote[start:]))]
    return start + min(ends) if ends else -1


def chart_values(quote: str) -> list[str]:
    """Los datos de un gráfico de una nota web, si la cita los copia entre corchetes: [ "13033", "13650", … ]."""
    match = re.search(r"\[([^\]]*)\]", quote)
    return re.findall(r'"([^"]*)"', match[1]) if match else []


def check_order(table: pd.DataFrame, dims: list[str], name: str) -> int:
    """Las filas con la misma cita y las mismas dimensiones (los años de un gráfico) salen en la cita en el orden de sus
    periodos: así no se cambian dos años de sitio. Si la cita copia los datos del gráfico entre corchetes, hay una fila
    por dato: así no falta ningún año. Devuelve cuántas citas dan varios periodos."""
    found = 0
    for _, group in table.groupby(["cita", *dims], sort=False):
        rows = group.iloc[group["periodo"].map(period_sort_key).argsort()]
        values = chart_values(rows["cita"].iat[0])
        if values and len(values) != len(rows):
            raise ValueError(f"{name}: el gráfico de la cita da {count(len(values), 'dato')} y hay "
                             f"{count(len(rows), 'fila')} ({', '.join(rows['periodo'])})")
        if len(rows) < 2:
            continue
        found += 1
        position = 0
        for row in rows.itertuples():
            position = find_figure(row.valor, row.cita, position)
            if position < 0:
                raise ValueError(f"{name}: {row.periodo} ({row.fuente}): la cifra no sale en su cita en el orden de "
                                 "los periodos")
    return found


def read_notes(path: Path, sources: pd.DataFrame) -> pd.DataFrame:
    """Cifras de notas de prensa del INE: una por fila, con `periodo`, `valor`, `fuente`, `pagina` y `cita`. Las demás
    columnas son dimensiones de la serie. Todas son de España.

    - La cifra sale en su `cita` como la escribe la nota: una frase, una fila de tabla o los datos de un gráfico.
    - Las filas con la misma cita y dimensiones (un gráfico) salen en ella en el orden de los periodos; si la cita copia
      los datos del gráfico entre corchetes, hay una fila por dato.
    - Las filas de una nota en PDF llevan su página; las de una nota web, no.
    - Si dos filas dan la misma cifra (dos notas, o el texto y el gráfico de una), deben coincidir; vale la de la nota
      más reciente.
    """
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = sorted(set(NOTE_FIELDS) - set(table.columns))
    if missing:
        raise ValueError(f"{path.name}: faltan las columnas {missing}")
    dims = [column for column in table.columns if column not in NOTE_FIELDS]
    absent = [f"{row.periodo} ({row.fuente})" for row in table.itertuples() if find_figure(row.valor, row.cita) < 0]
    if absent:
        raise ValueError(f"{path.name}: cifras que no salen en su cita: {absent}")
    used = used_sources(table, sources)
    pdf = table["fuente"].map(lambda key: "(PDF)" in sources.loc[key, "documento"])
    if (pdf == (table["pagina"] == "")).any():
        raise ValueError(f"{path.name}: las filas de una nota en PDF llevan su página, y las de una nota web no")
    charts = check_order(table, dims, path.name)
    latest, repeated = pick_latest(table, sources, path.name, ("periodo", *dims))
    checks = [f"{count(len(table), 'cifra')} de {count(len(used), 'nota de prensa', 'notas de prensa')}, cada una en "
              f"su cita: {count(len(latest), 'fila')}."]
    if charts:
        checks.append(f"{count(charts, 'cita da', 'citas dan')} varios periodos (los datos de un gráfico), en su orden.")
    if repeated:
        checks.append(f"{count(repeated, 'cifra sale', 'cifras salen')} en dos sitios y coinciden: vale la de la nota "
                      "más reciente.")
    out = national(latest[["periodo", *dims]].assign(valor=latest["valor"].astype(float)))
    out.attrs["comprobaciones"] = checks
    out.attrs["detalle"] = {"fuentes": used}
    return out


READERS = {"eri_p05": read_p05, "eri_f03a": read_f03a,
           **dict.fromkeys(("notaine_censo2021", "notaine_censo2021_miembros", "notaine_epsh2022", "notaine_ecapsh"),
                           read_notes)}


def read(key: str, folder: Path = FOLDER) -> pd.DataFrame:
    return READERS[key](folder / by_key()[key].file, read_sources(folder))
