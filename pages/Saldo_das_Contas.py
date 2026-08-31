import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from pathlib import Path

st.title("Saldo das Contas de Despesa")
st.write(
    "Execução orçamentária por Órgão, Unidade, Projeto/Atividade, Conta de despesa "
    "e Fonte de recurso, a partir do relatório 'Saldo das contas de despesa'."
)

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "csv" / "saldo_contas_despesa.csv"


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    valor_cols = ["Valor_Autorizado", "Valor_Atualizado", "Liquido_Empenhado", "Saldo_Atual"]
    for col in valor_cols:
        df[col] = (
            df[col]
            .fillna("0,00")
            .str.replace(".", "", regex=False)
            .str.replace(",", ".", regex=False)
            .astype(float)
        )
    return df


if not CSV_PATH.exists():
    st.warning(f"Arquivo não encontrado: {CSV_PATH}")
    st.stop()

df = load_data(CSV_PATH)

col1, col2, col3 = st.columns(3)
with col1:
    orgaos = sorted(df["Orgao_Nome"].dropna().unique())
    orgao_sel = st.multiselect("Órgão", orgaos)
with col2:
    df_unidade = df[df["Orgao_Nome"].isin(orgao_sel)] if orgao_sel else df
    unidades = sorted(df_unidade["Unidade_Nome"].dropna().unique())
    unidade_sel = st.multiselect("Unidade", unidades)
with col3:
    df_fonte = df_unidade[df_unidade["Unidade_Nome"].isin(unidade_sel)] if unidade_sel else df_unidade
    fontes = sorted(df_fonte["Fonte_Nome"].dropna().unique())
    fonte_sel = st.multiselect("Fonte de recurso", fontes)

busca = st.text_input("Buscar por Conta de despesa / Projeto-Atividade")

filtered = df.copy()
if orgao_sel:
    filtered = filtered[filtered["Orgao_Nome"].isin(orgao_sel)]
if unidade_sel:
    filtered = filtered[filtered["Unidade_Nome"].isin(unidade_sel)]
if fonte_sel:
    filtered = filtered[filtered["Fonte_Nome"].isin(fonte_sel)]
if busca:
    mask = (
        filtered["Conta_Nome"].str.contains(busca, case=False, na=False)
        | filtered["ProjAtiv_Nome"].str.contains(busca, case=False, na=False)
    )
    filtered = filtered[mask]

st.divider()


def fmt_moeda(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


m1, m2, m3, m4 = st.columns(4)
m1.metric("Valor Autorizado", fmt_moeda(filtered["Valor_Autorizado"].sum()))
m2.metric("Valor Atualizado", fmt_moeda(filtered["Valor_Atualizado"].sum()))
m3.metric("Líquido Empenhado", fmt_moeda(filtered["Liquido_Empenhado"].sum()))
m4.metric("Saldo Atual", fmt_moeda(filtered["Saldo_Atual"].sum()))

st.caption(f"{len(filtered)} linha(s) de {len(df)} no total")

display_cols = {
    "Orgao_Nome": "Órgão",
    "Unidade_Nome": "Unidade",
    "ProjAtiv_Nome": "Projeto/Atividade",
    "Conta_Nome": "Conta de despesa",
    "Fonte_Nome": "Fonte de recurso",
    "Valor_Autorizado": "Valor Autorizado",
    "Valor_Atualizado": "Valor Atualizado",
    "Liquido_Empenhado": "Líquido Empenhado",
    "Saldo_Atual": "Saldo Atual",
}

st.dataframe(
    filtered[list(display_cols.keys())].rename(columns=display_cols),
    use_container_width=True,
    hide_index=True,
    column_config={
        "Valor Autorizado": st.column_config.NumberColumn(format="R$ %.2f"),
        "Valor Atualizado": st.column_config.NumberColumn(format="R$ %.2f"),
        "Líquido Empenhado": st.column_config.NumberColumn(format="R$ %.2f"),
        "Saldo Atual": st.column_config.NumberColumn(format="R$ %.2f"),
    },
)

st.divider()
st.subheader("Composição do Orçamento Atualizado: Usado vs. Livre")

total_usado = filtered["Liquido_Empenhado"].sum()
total_livre = filtered["Saldo_Atual"].sum()
total_geral = total_usado + total_livre

if total_geral <= 0:
    st.info("Sem valores para exibir com os filtros atuais.")
else:
    percentual_usado = total_usado / total_geral

    def fmt_moeda_md(v: float) -> str:
        # st.progress renderiza o texto como markdown; escapa o "$" para
        # não ser interpretado como delimitador de fórmula (LaTeX).
        return fmt_moeda(v).replace("R$", "R\\$")

    st.progress(
        percentual_usado,
        text=(
            f"Usado: {fmt_moeda_md(total_usado)} ({percentual_usado:.1%})  \u00b7  "
            f"Livre: {fmt_moeda_md(total_livre)} ({1 - percentual_usado:.1%})  \u00b7  "
            f"Total atualizado: {fmt_moeda_md(total_geral)}"
        ),
    )

st.divider()
st.subheader("Usado vs. Livre por Secretaria")
st.caption(
    "Soma de Líquido Empenhado (usado) e Saldo Atual (livre) por Órgão/Secretaria, "
    "somando todas as fontes de recurso dentro dos filtros selecionados acima."
)

agg = filtered.groupby("Orgao_Nome", as_index=False)[["Liquido_Empenhado", "Saldo_Atual"]].sum()
agg["Total"] = agg["Liquido_Empenhado"] + agg["Saldo_Atual"]
agg = agg[agg["Total"] > 0].sort_values("Total", ascending=True).reset_index(drop=True)

if agg.empty:
    st.info("Sem valores para exibir com os filtros atuais.")
else:
    agg["Pct_Usado"] = agg["Liquido_Empenhado"] / agg["Total"]
    agg["Pct_Livre"] = agg["Saldo_Atual"] / agg["Total"]

    axis_max = agg["Total"].max()
    label_threshold = axis_max * 0.09

    def rotulos(valores):
        return [fmt_moeda(v) if v >= label_threshold else "" for v in valores]

    try:
        is_dark = st.context.theme.type == "dark"
    except Exception:
        is_dark = False

    cor_usado = "#3987e5" if is_dark else "#2a78d6"
    cor_livre = "#d95926" if is_dark else "#eb6834"
    template = "plotly_dark" if is_dark else "plotly_white"

    fig = go.Figure()
    fig.add_bar(
        name="Usado (Líquido Empenhado)",
        y=agg["Orgao_Nome"],
        x=agg["Liquido_Empenhado"],
        orientation="h",
        marker_color=cor_usado,
        text=rotulos(agg["Liquido_Empenhado"]),
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="white", size=11),
        customdata=agg["Pct_Usado"] * 100,
        hovertemplate="<b>%{y}</b><br>Usado: %{x:,.2f}<br>%{customdata:.1f}%% do total<extra></extra>",
    )
    fig.add_bar(
        name="Livre (Saldo Atual)",
        y=agg["Orgao_Nome"],
        x=agg["Saldo_Atual"],
        orientation="h",
        marker_color=cor_livre,
        text=rotulos(agg["Saldo_Atual"]),
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="white", size=11),
        customdata=agg["Pct_Livre"] * 100,
        hovertemplate="<b>%{y}</b><br>Livre: %{x:,.2f}<br>%{customdata:.1f}%% do total<extra></extra>",
    )
    fig.update_layout(
        template=template,
        barmode="stack",
        height=90 + 34 * len(agg),
        margin=dict(l=10, r=10, t=40, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, traceorder="normal"),
        xaxis_title=None,
        yaxis_title=None,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(128,128,128,0.3)", tickformat=",.0f", tickprefix="R$ ")
    fig.update_yaxes(showgrid=False)

    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("Proporção de Empenho entre as Secretarias")
st.caption(
    "Participação de cada Secretaria (Órgão) no total de Líquido Empenhado, "
    "dentro dos filtros selecionados acima. Cor mais escura = maior valor empenhado."
)

pie_agg = filtered.groupby("Orgao_Nome", as_index=False)["Liquido_Empenhado"].sum()
pie_agg = pie_agg[pie_agg["Liquido_Empenhado"] > 0].sort_values(
    "Liquido_Empenhado", ascending=True
).reset_index(drop=True)

if pie_agg.empty:
    st.info("Sem valores de empenho para exibir com os filtros atuais.")
else:
    # Rampa sequencial (1 matiz, claro -> escuro) em vez de cores categóricas: com
    # todas as secretarias (inclusive as pequenas) exibidas, mais de 8 cores
    # categóricas distintas deixaria de ser seguro para daltonismo. Aqui a cor
    # carrega a magnitude (mais escuro = mais empenhado) e o nome/legenda carrega
    # a identidade.
    RAMPA_SEQUENCIAL = [
        "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
        "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b",
    ]
    n = len(pie_agg)
    posicoes = np.linspace(0, len(RAMPA_SEQUENCIAL) - 1, n).round().astype(int)
    pie_agg["cor"] = [RAMPA_SEQUENCIAL[i] for i in posicoes]

    pie_agg = pie_agg.sort_values("Liquido_Empenhado", ascending=False).reset_index(drop=True)

    try:
        is_dark = st.context.theme.type == "dark"
    except Exception:
        is_dark = False

    template = "plotly_dark" if is_dark else "plotly_white"
    cor_borda = "#0e1117" if is_dark else "#ffffff"

    fig_pizza = go.Figure(
        data=[
            go.Pie(
                labels=pie_agg["Orgao_Nome"],
                values=pie_agg["Liquido_Empenhado"],
                hole=0.45,
                sort=False,
                marker=dict(colors=pie_agg["cor"], line=dict(color=cor_borda, width=2)),
                texttemplate="%{percent:.1%}",
                textposition="auto",
                textfont=dict(size=12),
                customdata=[fmt_moeda(v) for v in pie_agg["Liquido_Empenhado"]],
                hovertemplate="<b>%{label}</b><br>Empenhado: %{customdata}<br>%{percent}<extra></extra>",
            )
        ]
    )
    fig_pizza.update_layout(
        template=template,
        height=90 + 34 * len(pie_agg),
        margin=dict(l=10, r=10, t=10, b=10),
        legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02, font=dict(size=11)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    st.plotly_chart(fig_pizza, use_container_width=True)
