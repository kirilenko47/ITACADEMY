"""Cargas comunes de los scripts de relaciones: leen los CSV de App/data/processed/."""
import pandas as pd, numpy as np
from pathlib import Path
P = str(Path(__file__).resolve().parents[2] / 'App' / 'data' / 'processed') + '/'
def L(s):
    return pd.read_csv(P + s + '.csv', dtype={'codigo': str, 'periodo': str, 'tabla': str}, low_memory=False)
def g01():
    g = pd.read_csv(P + 'g01.csv', dtype=str)
    return g
def prov_names():
    g = g01(); g = g[g.nivel == 'provincia']
    return g.set_index('codigo')[['territorio', 'codigo_ccaa', 'ccaa']]
def p03_prov_annual():
    p = L('p03'); p = p[(p.nivel == 'provincia') & (p.regimen == 'Libre') & (p.antiguedad == 'Total') & p.periodo.str.contains('T')]
    p = p.assign(anio=p.periodo.str[:4])
    g = p.groupby(['codigo', 'anio'])['valor'].agg(['mean', 'count']).reset_index()
    g = g[g['count'] == 4]
    return g.pivot(index='codigo', columns='anio', values='mean')
def pop_prov_jan():
    d = L('d03'); d = d[(d.nivel == 'provincia') & (d.sexo == 'Total') & d.periodo.str.endswith('-01-01')]
    d = d.assign(anio=d.periodo.str[:4])
    return d.pivot(index='codigo', columns='anio', values='valor')
def hh_prov_jan():
    d = L('d01'); d = d[(d.nivel == 'provincia') & (d.tamano_hogar == 'Total') & d.periodo.str.endswith('-01-01')]
    d = d.assign(anio=d.periodo.str[:4])
    return d.pivot(index='codigo', columns='anio', values='valor')
def o03_prov_annual():
    o = L('o03'); o = o[(o.nivel == 'provincia') & (o.periodo.str.len() == 4)]
    return o.pivot(index='codigo', columns='periodo', values='valor')
def o01_prov_annual(estado):
    o = L('o01'); o = o[(o.nivel == 'provincia') & (o.periodo.str.len() == 4) & (o.estado == estado)]
    return o.pivot(index='codigo', columns='periodo', values='valor')
def stock_prov():
    o = L('o06'); o = o[(o.nivel == 'provincia') & (o.tipo == 'Total')]
    return o.pivot(index='codigo', columns='periodo', values='valor')
def r04_prov(ind='Renta neta media por hogar'):
    r = L('r04'); r = r[(r.nivel == 'provincia') & (r.indicador == ind)]
    return r.pivot(index='codigo', columns='periodo', values='valor')
