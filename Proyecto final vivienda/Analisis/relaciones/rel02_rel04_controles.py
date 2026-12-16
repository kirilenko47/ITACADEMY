"""REL-02 (descomposición del esfuerzo hipotecario), REL-03 (la brecha partida en hogares nuevos y viviendas terminadas) y REL-04 (Cataluña y zonas tensionadas): cifras de control.

Comprobación exploratoria: no forma parte de la app. Se ejecuta con `python rel02_rel04_controles.py` desde cualquier carpeta."""
import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from comun import *
# REL-02 esfuerzo
r1 = L('r01'); r1['valor'] = r1.valor.astype(float)
E = r1[r1.medida == 'Esfuerzo teórico anual sin deducciones'].set_index('periodo')['valor']
A = r1[r1.medida == 'Precio entre renta bruta por hogar'].set_index('periodo')['valor']
p = L('p01'); p = p[(p.nivel == 'nacional') & (p.tipo_vivienda == 'General') & (p.medida == 'Índice')]
P = p.set_index('periodo')['valor'].astype(float)
print('REL-02')
for a, b in [('2021T4', '2023T4'), ('2023T4', '2026T2'), ('2015T1', '2026T2')]:
    k = (E[b] - E[a]) / np.log(E[b] / E[a])
    pr = k * np.log(P[b] / P[a]); re = -k * (np.log(P[b] / P[a]) - np.log(A[b] / A[a])); fi = k * (np.log(E[b] / E[a]) - np.log(A[b] / A[a]))
    print(f' {a}->{b}: E {E[a]:.2f} -> {E[b]:.2f} (+{E[b]-E[a]:.2f}); A {A[a]:.2f} -> {A[b]:.2f}; P {P[a]:.2f} -> {P[b]:.2f}; k {k:.3f}')
    print(f'   precio {pr:.2f} renta {re:.2f} financiacion {fi:.2f} suma {pr+re+fi:.2f}')
# REL-03 brecha partida
print('REL-03')
d = pd.read_csv(Path(__file__).with_name('cau03_provincias.csv'), dtype={'codigo': str}).set_index('codigo') if 'codigo' in pd.read_csv(Path(__file__).with_name('cau03_provincias.csv'), nrows=1).columns else pd.read_csv(Path(__file__).with_name('cau03_provincias.csv'), index_col=0, dtype={0: str})
for x in ['hog_1000', 'term_1000', 'brecha_1000']:
    s = d[[x, 'var', 'nombre']].dropna()
    b, c0 = np.polyfit(s[x], s['var'], 1)
    print(f' {x}: n={len(s)} r={np.corrcoef(s[x], s["var"])[0,1]:.3f} pendiente por 10 = {b*10:.2f}')
    print('   max x', s.sort_values(x).iloc[-1][['nombre', x, 'var']].to_dict(), 'min x', s.sort_values(x).iloc[0][['nombre', x, 'var']].to_dict())
s = d[['hog_1000', 'term_1000', 'var', 'nombre']]
print(s.loc[['43', '42', '29', '13', '28', '08', '35', '38']].round(1).to_string())
# REL-04 Cataluña
print('REL-04')
a3 = L('a03'); a3 = a3[a3.nivel == 'municipio']; a3['valor'] = a3.valor.astype(float)
w = a3.pivot(index='codigo', columns='periodo', values='valor')
g = (w / w.shift(axis=1) - 1) * 100
grp = pd.Series(np.where(w.index.str[:2].isin(['08', '17', '25', '43']), 'Cataluña', np.where(w.index.str[:2] == '07', 'Baleares', 'Resto')), index=w.index)
grp2 = pd.Series(np.where(w.index.str[:2].isin(['08', '17', '25', '43']), 'Cataluña', 'Resto de España'), index=w.index)
out = {}
for y in [str(v) for v in range(2016, 2025)]:
    col = g[y].dropna()
    out[y] = {'Cataluña': col[grp2 == 'Cataluña'].median(), 'Resto de España': col[grp2 == 'Resto de España'].median(),
              'n_cat': int((grp2[col.index] == 'Cataluña').sum()), 'n_resto': int((grp2[col.index] == 'Resto de España').sum()),
              'Baleares': col[grp[col.index] == 'Baleares'].median(), 'n_bal': int((grp[col.index] == 'Baleares').sum())}
print(pd.DataFrame(out).T.round(2).to_string())
print('municipios con dato 2024:', g['2024'].notna().sum(), 'total municipios', len(w))
print('REL-04 con tres grupos')
out = {}
for y in [str(v) for v in range(2016, 2025)]:
    col = g[y].dropna(); gg = grp[col.index]
    out[y] = {k: col[gg == k].median() for k in ['Cataluña', 'Baleares', 'Resto']} | {f'n_{k}': int((gg == k).sum()) for k in ['Cataluña', 'Baleares', 'Resto']}
t = pd.DataFrame(out).T; print(t.round(2).to_string())
pre = t.loc[['2021', '2022', '2023'], ['Cataluña', 'Baleares', 'Resto']].mean(); post = t.loc['2024', ['Cataluña', 'Baleares', 'Resto']]
print('2024 menos media 2021-2023:', (post - pre).round(2).to_dict())
for c in ['08019', '07040', '28079', '43148']:
    print(c, w.loc[c, '2023'], w.loc[c, '2024'], round(g.loc[c, '2024'], 2), a3[a3.codigo == c].territorio.iloc[0])
