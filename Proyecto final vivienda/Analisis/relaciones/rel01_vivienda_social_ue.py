"""REL-01: vivienda social de alquiler (OCDE, O11) frente a la subida real del precio y del alquiler 2015-2025 (OCDE, P07) en países europeos.

Comprobación exploratoria: no forma parte de la app. Se ejecuta con `python rel01_vivienda_social_ue.py` desde cualquier carpeta."""
import pandas as pd, numpy as np
from pathlib import Path
P = str(Path(__file__).resolve().parents[2] / 'App' / 'data' / 'processed') + '/'
o = pd.read_csv(P + 'o11.csv', dtype=str); o = o[o.nivel == 'pais']; o['valor'] = o.valor.astype(float)
soc = o.set_index('codigo')[['territorio', 'valor', 'periodo']].rename(columns={'valor': 'social', 'periodo': 'anio_social'})
p7 = pd.read_csv(P + 'p07.csv', dtype=str); p7 = p7[p7.nivel == 'pais']; p7['valor'] = p7.valor.astype(float)
def annual(measure, y):
    s = p7[(p7.medida == measure) & p7.periodo.str.startswith(y)]
    g = s.groupby('codigo').valor.agg(['mean', 'count']); return g['mean'].where(g['count'] == 4)
rhp15, rhp25 = annual('Precio real', '2015'), annual('Precio real', '2025')
pr15, pr25 = annual('Precio entre alquiler', '2015'), annual('Precio entre alquiler', '2025')
d = soc.copy()
d['precio_real'] = (rhp25 / rhp15 - 1) * 100
d['alquiler_real'] = ((rhp25 / pr25) / (rhp15 / pr15) - 1) * 100
d['precio_alquiler'] = (pr25 / pr15 - 1) * 100
# Nominal (Eurostat) para comparar
p6 = pd.read_csv(P + 'p06.csv', dtype=str); p6 = p6[p6.nivel == 'pais']; p6['valor'] = p6.valor.astype(float)
def a6(y):
    s = p6[p6.periodo.str.startswith(y)]; g = s.groupby('codigo').valor.agg(['mean', 'count']); return g['mean'].where(g['count'] == 4)
nom = (a6('2025') / a6('2015') - 1) * 100
nom.index = nom.index.str.replace('EL', 'GR')
d['precio_nominal_eurostat'] = nom.reindex(d.index)
europa = ['AT','BE','CH','CZ','DE','DK','EE','ES','FI','FR','HU','IE','IS','IT','LT','LV','NL','NO','PL','PT','SI','SK','UK']
e = d.loc[[c for c in europa if c in d.index]]
pd.set_option('display.width', 200)
print(e.round(1).sort_values('social', ascending=False).to_string())
for col in ['precio_real', 'alquiler_real', 'precio_alquiler', 'precio_nominal_eurostat']:
    x = e[['social', col]].dropna()
    r = x.corr().iloc[0, 1]; rs = x.rank().corr().iloc[0, 1]
    print(f"{col}: n={len(x)} r={r:.2f} Spearman={rs:.2f}")
    x2 = x[~x.index.isin(['NL'])]; print('   sin Países Bajos r=', round(x2.corr().iloc[0,1], 2))
print('r precio_real vs alquiler_real:', round(e[['precio_real','alquiler_real']].corr().iloc[0,1],2))
e.to_csv(Path(__file__).with_suffix('.csv'))
