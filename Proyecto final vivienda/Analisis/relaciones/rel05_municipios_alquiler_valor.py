"""Municipios: índice de precios de alquiler (INE, A03) frente al valor tasado (MIVAU, P04); panel con efectos fijos y precedencia.

Comprobación exploratoria: no forma parte de la app. Se ejecuta con `python rel05_municipios_alquiler_valor.py` desde cualquier carpeta."""
import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from comun import *
from linearmodels.panel import PanelOLS
# Municipios: A03 (IPVA) y P04 (valor tasado, media anual de 4 trimestres)
a3 = L('a03'); a3 = a3[a3.nivel == 'municipio']; aw = a3.pivot(index='codigo', columns='periodo', values='valor').astype(float)
p4 = L('p04'); p4 = p4[(p4.medida == 'Valor tasado') & (p4.antiguedad == 'Total') & p4.periodo.str.contains('T')]
p4 = p4.assign(anio=p4.periodo.str[:4]); g = p4.groupby(['codigo', 'anio']).valor.agg(['mean', 'count']).reset_index()
pw = g[g['count'] == 4].pivot(index='codigo', columns='anio', values='mean')
common = aw.index.intersection(pw.index); print('municipios en las dos:', len(common))
rows = []
for c in common:
    for y in range(2013, 2025):
        s = [str(y), str(y - 1), str(y - 2)]
        if all(x in aw.columns and x in pw.columns for x in s):
            A, Pp = aw.loc[c, s].values, pw.loc[c, s].values
            if np.all(np.isfinite(A)) and np.all(np.isfinite(Pp)) and (A > 0).all() and (Pp > 0).all():
                rows.append(dict(codigo=c, anio=y, ga=100*np.log(A[0]/A[1]), ga_l=100*np.log(A[1]/A[2]), gp=100*np.log(Pp[0]/Pp[1]), gp_l=100*np.log(Pp[1]/Pp[2])))
e = pd.DataFrame(rows).set_index(['codigo', 'anio'])
for sub, lab in [(e, 'todo'), (e.loc[(slice(None), slice(2016, 2024)), :], '2016-2024')]:
    for dep, ex in [('gp', ['gp_l', 'ga_l']), ('ga', ['ga_l', 'gp_l'])]:
        r = PanelOLS(sub[dep], sub[ex], entity_effects=True, time_effects=True).fit(cov_type='clustered', cluster_entity=True)
        print(lab, dep, '~', ex, ' '.join(f"{k}={r.params[k]:.2f} [{r.conf_int().loc[k,'lower']:.2f}; {r.conf_int().loc[k,'upper']:.2f}] (p {r.pvalues[k]:.3f})" for k in ex), 'n', int(r.nobs), 'mun', sub.index.get_level_values(0).nunique())
print('desv. típicas:', e[['ga', 'gp']].std().round(2).to_dict())
r = PanelOLS(e['gp'], e[['gp_l', 'ga_l']], entity_effects=True, time_effects=True).fit(cov_type='clustered', cluster_entity=True)
r2 = PanelOLS(e['ga'], e[['ga_l', 'gp_l']], entity_effects=True, time_effects=True).fit(cov_type='clustered', cluster_entity=True)
sa, sp = e.ga.std(), e.gp.std()
print('efecto estandarizado alquiler(t-1)->precio(t):', round(r.params['ga_l'] * sa / sp, 2), '| precio(t-1)->alquiler(t):', round(r2.params['gp_l'] * sp / sa, 2))
for a, b in [(2013, 2024), (2016, 2024), (2013, 2019)]:
    s = e.loc[(slice(None), slice(a, b)), :]
    r = PanelOLS(s['gp'], s[['gp_l', 'ga_l']], entity_effects=True, time_effects=True).fit(cov_type='clustered', cluster_entity=True)
    r2 = PanelOLS(s['ga'], s[['ga_l', 'gp_l']], entity_effects=True, time_effects=True).fit(cov_type='clustered', cluster_entity=True)
    sa, sp = s.ga.std(), s.gp.std()
    print(a, b, 'alq->precio', round(r.params['ga_l'] * sa / sp, 2), f"(p {r.pvalues['ga_l']:.3f})", '| precio->alq', round(r2.params['gp_l'] * sp / sa, 2), f"(p {r2.pvalues['gp_l']:.3f})")
