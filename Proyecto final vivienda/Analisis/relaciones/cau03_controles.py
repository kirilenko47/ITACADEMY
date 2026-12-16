"""CAU-03 con controles: brecha entre hogares nuevos y viviendas terminadas frente a la subida del valor tasado en 50 provincias, con renta y población como controles. Deja cau03_provincias.csv, que lee rel02_rel04_controles.py.

Comprobación exploratoria: no forma parte de la app. Se ejecuta con `python cau03_controles.py` desde cualquier carpeta."""
import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from comun import *
import statsmodels.formula.api as smf
p = p03_prov_annual(); hh = hh_prov_jan(); o = o03_prov_annual(); pop = pop_prov_jan(); r = r04_prov()
names = prov_names()
df = pd.DataFrame(index=hh.index)
df['nombre'] = names['territorio']; df['ccaa'] = names['ccaa']
df['hog21'] = hh['2021']; df['aum'] = hh['2026'] - hh['2021']
df['term'] = o[[str(y) for y in range(2021, 2026)]].sum(axis=1, min_count=5)
df['brecha_1000'] = (df.aum - df.term) / df.hog21 * 1000
df['hog_1000'] = df.aum / df.hog21 * 1000
df['term_1000'] = df.term / df.hog21 * 1000
df['var'] = (p['2025'] / p['2021'] - 1) * 100
df['lnp21'] = np.log(p['2021'])
df['renta_var'] = (r['2024'] / r['2021'] - 1) * 100
df['ln_renta21'] = np.log(r['2021'])
df['pop_var'] = (pop['2026'] / pop['2021'] - 1) * 100
# turísticas (O08) y vacías (O07)
o8 = L('o08'); o8 = o8[(o8.nivel == 'provincia') & (o8.medida == 'Porcentaje de viviendas turísticas')]
df['tur_pct'] = o8[o8.periodo == '2021M08'].set_index('codigo')['valor'].reindex(df.index)
df['tur_pct_last'] = o8[o8.periodo == o8.periodo.max()].set_index('codigo')['valor'].reindex(df.index)
o7 = L('o07'); o7 = o7[o7.nivel == 'provincia'].pivot(index='codigo', columns='categoria', values='valor')
df['vac_pct'] = (o7['Viviendas vacías'] / o7['Viviendas totales'] * 100).reindex(df.index)
# extranjeros (F03b): % de transacciones de extranjeros 2021-2025
f3 = L('f03'); f3 = f3[(f3.tabla == '340101d0') & (f3.nivel == 'provincia')]
f3 = f3[f3.periodo.str[:4].isin([str(y) for y in range(2021, 2026)])]
tot = f3[(f3.residencia == 'Total') & (f3.nacionalidad == 'Total')].groupby('codigo')['valor'].sum()
ext = f3[(f3.nacionalidad == 'Extranjeros') & (f3.residencia.isin(['Residentes en España', 'No residentes en España']))].groupby('codigo')['valor'].sum()
df['ext_pct'] = (ext / tot * 100).reindex(df.index)
d = df.dropna(subset=['brecha_1000', 'var'])
print('n', len(d), 'r', round(d[['brecha_1000', 'var']].corr().iloc[0, 1], 3))
def show(f, data=d, cluster=True):
    m = smf.ols(f, data=data).fit(cov_type='HC3')
    out = f"{f}\n  n={int(m.nobs)} R2={m.rsquared:.2f}"
    for k in m.params.index:
        if k == 'Intercept': continue
        out += f"\n  {k:12s} b={m.params[k]: .3f} p(HC3)={m.pvalues[k]:.3f}"
    if cluster:
        dd = data.dropna(subset=[c for c in m.model.exog_names if c != 'Intercept'] + ['var'])
        mc = smf.ols(f, data=dd).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(dd['ccaa'])[0]})
        out += "\n  p(cluster CCAA): " + ", ".join(f"{k}={mc.pvalues[k]:.3f}" for k in mc.params.index if k != 'Intercept')
    print(out)
    return m
show('var ~ brecha_1000')
show('var ~ hog_1000 + term_1000')
show('var ~ brecha_1000 + lnp21')
show('var ~ brecha_1000 + lnp21 + renta_var')
show('var ~ brecha_1000 + lnp21 + renta_var + tur_pct')
show('var ~ brecha_1000 + lnp21 + renta_var + tur_pct + vac_pct')
show('var ~ brecha_1000 + lnp21 + renta_var + tur_pct + vac_pct + ext_pct')
show('var ~ hog_1000 + term_1000 + lnp21 + renta_var + tur_pct + vac_pct + ext_pct')
print(d[['var','brecha_1000','hog_1000','term_1000','lnp21','renta_var','tur_pct','vac_pct','ext_pct','pop_var']].corr().round(2))
df.to_csv(Path(__file__).with_name('cau03_provincias.csv'))
