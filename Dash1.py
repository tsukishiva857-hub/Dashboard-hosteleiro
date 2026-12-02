"""Port Alder Analytics - dashboard em Python (Streamlit + Pandas + Plotly Express).

Como rodar:
    pip install streamlit pandas numpy plotly statsmodels
    streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Port Alder Analytics", page_icon="🏨", layout="wide")

VINHO, VINHO2, BEGE, ESCURO = "#1f6f50", "#3fa27a", "#a8d5ba", "#0d3b2a"  # tons de verde
FUNDO = "#eaf5ee"
CORES = [VINHO, BEGE, VINHO2, ESCURO]
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
CATS = ["Econômico", "Conforto", "Superior", "Luxo"]
BASE_TARIFA = {"Econômico": 170, "Conforto": 250, "Superior": 360, "Luxo": 560}
HOTEIS = ["Porto Velho Inn", "Alder Express", "Maré Alta", "Cais Central", "Jardim do Porto",
          "Farol Suites", "Vila Bege", "Grand Alder", "Baía Vinho", "Torre do Mar",
          "Orla Premium", "Ancoradouro", "Alder Palace", "Reserva Marina"]

st.markdown(f"""<style>
.stApp {{ background: {FUNDO}; }}
h1, h2, h3 {{ color: {VINHO}; }}
[data-testid="stSidebar"] {{ background: {BEGE}66; }}
[data-testid="stMetricValue"] {{ color: {VINHO}; }}
</style>""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# DADOS  (sintéticos). Para usar o dataset do Kaggle, troque o conteúdo desta
# função por pd.read_json("weekly_performance.jsonl", lines=True) etc. e
# devolva um DataFrame com as mesmas colunas.
# ---------------------------------------------------------------------------
@st.cache_data
def carregar_dados() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    linhas = []
    for i, nome in enumerate(HOTEIS):
        cat = CATS[int(i // 3.5)]
        quartos = int(rng.integers(40, 150))
        q = 0.5 + rng.random() * 0.5  # "qualidade" do hotel
        for ano in (2027, 2028):
            for m in range(12):
                sazon = 1 + 0.18 * np.sin((m - 9) / 12 * 2 * np.pi)
                ocup = np.clip((0.5 + q * 0.25) * sazon * (0.93 + rng.random() * 0.14)
                               * (1.03 if ano == 2028 else 1), 0.35, 0.95)
                mars = BASE_TARIFA[cat] * sazon * (1.05 if ano == 2028 else 1)
                adr = mars * (0.88 + rng.random() * 0.24) * (0.9 + q * 0.15)
                disp = quartos * 30
                vend = ocup * disp
                n = int(rng.integers(20, 50))
                notas = np.clip(np.round(q * 0.8 + 3.1 + (rng.random((n, 3)).sum(1) - 1.5) * 1.3), 1, 5)
                linhas.append(dict(
                    hotel=nome, categoria=cat, ano=ano, mes=m + 1, mes_nome=MESES[m],
                    semestre=1 if m < 6 else 2, quartos_vendidos=vend, quartos_disponiveis=disp,
                    receita=vend * adr, mars=mars, notas=notas.astype(int).tolist()))
    return pd.DataFrame(linhas)


def estrelas(nota: float) -> str:
    r = round(nota * 2) / 2
    return "".join("★" if r >= i else ("⯨" if r >= i - .5 else "☆") for i in range(1, 6))


def kpis(df: pd.DataFrame) -> dict:
    vend, disp, rec = df.quartos_vendidos.sum(), df.quartos_disponiveis.sum(), df.receita.sum()
    notas = np.concatenate(df.notas.values) if len(df) else np.array([])
    return dict(receita=rec, ocupacao=vend / disp * 100 if disp else 0,
                adr=rec / vend if vend else 0, revpar=rec / disp if disp else 0,
                nota=notas.mean() if len(notas) else 0, notas=notas)


def brl(v: float) -> str:
    return "R$ " + f"{v:,.0f}".replace(",", ".")


# ---------------------------------------------------------------------------
# FILTROS
# ---------------------------------------------------------------------------
dados = carregar_dados()
st.sidebar.title("Port Alder Analytics")
st.sidebar.caption("Associação de Hoteleiros")
f_hotel = st.sidebar.selectbox("Hotel", ["Todos"] + HOTEIS)
f_cat = st.sidebar.selectbox("Categoria", ["Todas"] + CATS)
f_ano = st.sidebar.selectbox("Ano", ["2027 e 2028", 2027, 2028])
f_per = st.sidebar.selectbox("Período", ["Ano todo", "1º semestre", "2º semestre"])

mercado = dados.copy()                      # base para o RGI (sem filtro de hotel/categoria)
if f_ano != "2027 e 2028":
    mercado = mercado[mercado.ano == f_ano]
if f_per != "Ano todo":
    mercado = mercado[mercado.semestre == (1 if f_per.startswith("1") else 2)]
df = mercado.copy()
if f_hotel != "Todos":
    df = df[df.hotel == f_hotel]
if f_cat != "Todas":
    df = df[df.categoria == f_cat]

st.title("🏨 Port Alder Analytics")
st.caption("Dados sintéticos de demonstração. Substitua pelo dataset Nice Rooms (Kaggle).")

if df.empty:
    st.warning("Nenhum registro para os filtros escolhidos.")
    st.stop()

# ---------------------------------------------------------------------------
# KPIs
# ---------------------------------------------------------------------------
k, km = kpis(df), kpis(mercado)
c = st.columns(6)
c[0].metric("Receita total", brl(k["receita"]))
c[1].metric("Ocupação", f"{k['ocupacao']:.1f}%")
c[2].metric("ADR", brl(k["adr"]))
c[3].metric("RevPAR", brl(k["revpar"]))
c[4].metric("Nota média", f"{k['nota']:.2f} ★")
c[5].metric("RGI", f"{k['revpar'] / km['revpar'] * 100:.0f}")

# tabela por hotel (usada em duas seções)
linhas = []
for nome, g in df.groupby("hotel"):
    kk = kpis(g)
    linhas.append(dict(Hotel=nome, Categoria=g.categoria.iloc[0], Ocupação=kk["ocupacao"],
                       ADR=kk["adr"], RevPAR=kk["revpar"], RGI=kk["revpar"] / km["revpar"] * 100,
                       Nota=kk["nota"], Avaliação=f"{estrelas(kk['nota'])} {kk['nota']:.2f}"))
tab_hoteis = pd.DataFrame(linhas)

aba1, aba2, aba3, aba4 = st.tabs(["Visão geral", "Desempenho dos hotéis",
                                  "Estratégias de preços", "Avaliações"])

# --- 1. Visão geral --------------------------------------------------------
with aba1:
    mensal = (df.groupby(["ano", "mes", "mes_nome"])
                .agg(v=("quartos_vendidos", "sum"), d=("quartos_disponiveis", "sum"),
                     receita=("receita", "sum")).reset_index())
    mensal["Ocupação (%)"] = mensal.v / mensal.d * 100
    mensal["Receita (R$ mil)"] = mensal.receita / 1000
    mensal["ano"] = mensal.ano.astype(str)
    e1, e2 = st.columns(2)
    fig = px.line(mensal, x="mes_nome", y="Ocupação (%)", color="ano", markers=True,
                  title="Evolução mensal da ocupação", color_discrete_sequence=[VINHO, BEGE],
                  category_orders={"mes_nome": MESES})
    fig.update_xaxes(title=None)
    e1.plotly_chart(fig, use_container_width=True)
    fig = px.bar(mensal, x="mes_nome", y="Receita (R$ mil)", color="ano", barmode="group",
                 title="Receita: 2027 vs 2028", color_discrete_sequence=[VINHO, BEGE],
                 category_orders={"mes_nome": MESES})
    fig.update_xaxes(title=None)
    e2.plotly_chart(fig, use_container_width=True)

# --- 2. Desempenho dos hotéis ---------------------------------------------
with aba2:
    e1, e2 = st.columns(2)
    top = tab_hoteis.sort_values("RevPAR")
    e1.plotly_chart(px.bar(top, x="RevPAR", y="Hotel", orientation="h", title="RevPAR por hotel (R$)",
                           color_discrete_sequence=[VINHO]), use_container_width=True)
    cat = (df.groupby("categoria").apply(lambda g: kpis(g)["ocupacao"], include_groups=False)
             .reindex(CATS).dropna().reset_index(name="Ocupação (%)"))
    e2.plotly_chart(px.bar(cat, x="categoria", y="Ocupação (%)", color="categoria",
                           title="Ocupação por categoria", color_discrete_sequence=CORES)
                    .update_layout(showlegend=False), use_container_width=True)
    st.subheader("Tabela comparativa")
    st.dataframe(
        tab_hoteis.sort_values("RevPAR", ascending=False)
        [["Hotel", "Categoria", "Ocupação", "ADR", "RevPAR", "RGI", "Avaliação"]],
        hide_index=True, use_container_width=True,
        column_config={"Ocupação": st.column_config.NumberColumn(format="%.1f%%"),
                       "ADR": st.column_config.NumberColumn(format="R$ %.0f"),
                       "RevPAR": st.column_config.NumberColumn(format="R$ %.0f"),
                       "RGI": st.column_config.NumberColumn(format="%.0f")})
    st.caption("Estrelas = nota média arredondada ao 0,5 mais próximo (escala 1 a 5). "
               "RGI = RevPAR do hotel ÷ RevPAR do mercado × 100.")

# --- 3. Estratégias de preços ---------------------------------------------
with aba3:
    p = (df.assign(praticado=df.receita, mars_pond=df.mars * df.quartos_disponiveis)
           .groupby(["ano", "mes"]).agg(rec=("receita", "sum"), vend=("quartos_vendidos", "sum"),
                                         mp=("mars_pond", "sum"), disp=("quartos_disponiveis", "sum"))
           .reset_index())
    p["Praticado (ADR)"] = p.rec / p.vend
    p["MARS"] = p.mp / p.disp
    p["Período"] = p.mes.map(lambda m: MESES[m - 1]) + "/" + (p.ano % 100).astype(str)
    longo = p.melt(id_vars="Período", value_vars=["Praticado (ADR)", "MARS"],
                   var_name="Série", value_name="R$")
    st.plotly_chart(px.line(longo, x="Período", y="R$", color="Série", markers=True,
                            title="Tarifa praticada vs MARS", color_discrete_sequence=[VINHO, BEGE]),
                    use_container_width=True)
    e1, e2 = st.columns(2)
    df2 = df.assign(**{"Diferença vs MARS (%)": (df.receita / df.quartos_vendidos / df.mars - 1) * 100})
    e1.plotly_chart(px.histogram(df2, x="Diferença vs MARS (%)", nbins=16,
                                 title="Preço praticado vs MARS", color_discrete_sequence=[VINHO2]),
                    use_container_width=True)
    e2.plotly_chart(px.scatter(tab_hoteis, x="Ocupação", y="ADR", color="Categoria", hover_name="Hotel",
                               size="RevPAR", title="Ocupação × ADR por hotel",
                               color_discrete_sequence=CORES), use_container_width=True)

# --- 4. Avaliações ---------------------------------------------------------
with aba4:
    e1, e2 = st.columns(2)
    dist = pd.Series(k["notas"]).value_counts().reindex([1, 2, 3, 4, 5], fill_value=0)
    e1.plotly_chart(px.bar(x=[f"{i}★" for i in dist.index], y=dist.values,
                           labels={"x": "Nota", "y": "Avaliações"}, title="Distribuição das avaliações",
                           color_discrete_sequence=[VINHO]), use_container_width=True)
    fig = px.scatter(tab_hoteis, x="Nota", y="RevPAR", hover_name="Hotel", color="Categoria",
                     title="Nota média × RevPAR", color_discrete_sequence=CORES)
    # linha de tendência calculada com numpy (não precisa do statsmodels)
    if len(tab_hoteis) > 2 and tab_hoteis["Nota"].nunique() > 1:
        a, b = np.polyfit(tab_hoteis["Nota"], tab_hoteis["RevPAR"], 1)
        xs = np.array([tab_hoteis["Nota"].min(), tab_hoteis["Nota"].max()])
        fig.add_scatter(x=xs, y=a * xs + b, mode="lines", name="Tendência",
                        line=dict(color=ESCURO, dash="dash"))
    e2.plotly_chart(fig, use_container_width=True)
