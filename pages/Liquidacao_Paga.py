import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from pathlib import Path

st.title("Relação da Despesa Líquida Paga")
st.write(
    "Pagamentos realizados no exercício, com retenções e valor líquido repassado "
    "ao fornecedor, cruzados com Órgão/Secretaria a partir do relatório de Saldo "
    "das Contas de Despesa."
)

CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "csv" / "despesa_liquida_paga.csv"
SALDO_PATH = Path(__file__).resolve().parent.parent / "data" / "csv" / "saldo_contas_despesa.csv"


def to_valor(serie: pd.Series) -> pd.Series:
    # valores estornados aparecem como "(1.234,56)" (negativo entre parênteses)
    s = serie.fillna("0,00")
    negativo = s.str.startswith("(") & s.str.endswith(")")
    s = s.str.strip("()").str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    valores = s.astype(float)
    valores[negativo] = -valores[negativo]
    return valores


@st.cache_data
def load_lookup_orgao_unidade(path: Path) -> pd.DataFrame:
    saldo = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    lk = saldo[["Orgao_Codigo", "Orgao_Nome", "Unidade_Codigo", "Unidade_Nome"]].drop_duplicates()
    lk["Unidade_Chave"] = lk["Orgao_Codigo"] + "." + lk["Unidade_Codigo"]
    return lk.set_index("Unidade_Chave")[["Orgao_Nome", "Unidade_Nome"]]


@st.cache_data
def load_data(path: Path, saldo_path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", dtype=str)
    for col in ["Valor_Pago", "Retencoes", "Liquido"]:
        df[col] = to_valor(df[col])

    # "Unidade" nesta planilha vem como "<Órgão>.<Unidade>" (ex.: "06.001"); cruza
    # com o relatório de Saldo das Contas para trazer os nomes de Órgão/Unidade.
    lookup = load_lookup_orgao_unidade(saldo_path)
    df = df.join(lookup, on="Unidade")
    df["Orgao_Nome"] = df["Orgao_Nome"].fillna("Não identificado (código " + df["Unidade"] + ")")
    df["Unidade_Nome"] = df["Unidade_Nome"].fillna(df["Unidade"])

    df["Data"] = pd.to_datetime(df["Data"], format="%d/%m/%Y", errors="coerce")
    return df


if not CSV_PATH.exists() or not SALDO_PATH.exists():
    st.warning(f"Arquivo não encontrado. Verifique {CSV_PATH} e {SALDO_PATH}.")
    st.stop()

df = load_data(CSV_PATH, SALDO_PATH)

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
    fontes = sorted(df_fonte["Fonte"].dropna().unique())
    fonte_sel = st.multiselect("Fonte de recurso (código)", fontes)

col4, col5 = st.columns(2)
with col4:
    busca = st.text_input("Buscar por Fornecedor")
with col5:
    datas_validas = df["Data"].dropna()
    periodo = None
    if not datas_validas.empty:
        data_min, data_max = datas_validas.min().date(), datas_validas.max().date()
        periodo = st.date_input(
            "Período", value=(data_min, data_max), min_value=data_min, max_value=data_max
        )

filtered = df.copy()
if orgao_sel:
    filtered = filtered[filtered["Orgao_Nome"].isin(orgao_sel)]
if unidade_sel:
    filtered = filtered[filtered["Unidade_Nome"].isin(unidade_sel)]
if fonte_sel:
    filtered = filtered[filtered["Fonte"].isin(fonte_sel)]
if busca:
    filtered = filtered[filtered["Fornecedor_Nome"].str.contains(busca, case=False, na=False)]
if isinstance(periodo, tuple) and len(periodo) == 2:
    inicio, fim = periodo
    filtered = filtered[(filtered["Data"].dt.date >= inicio) & (filtered["Data"].dt.date <= fim)]

st.divider()


def fmt_moeda(v: float) -> str:
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


total_pago = filtered["Valor_Pago"].sum()
total_retido = filtered["Retencoes"].sum()
total_liquido = filtered["Liquido"].sum()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Valor Pago", fmt_moeda(total_pago))
m2.metric("Retenções", fmt_moeda(total_retido))
m3.metric("Líquido ao Fornecedor", fmt_moeda(total_liquido))
m4.metric("Nº de Pagamentos", f"{len(filtered):,}".replace(",", "."))

st.caption(f"{len(filtered)} pagamento(s) de {len(df)} no total")

if total_pago > 0:
    percentual_retido = total_retido / total_pago

    def fmt_moeda_md(v: float) -> str:
        # st.progress renderiza o texto como markdown; escapa o "$" para não ser
        # interpretado como delimitador de fórmula (LaTeX).
        return fmt_moeda(v).replace("R$", "R\\$")

    st.progress(
        percentual_retido,
        text=(
            f"Retido: {fmt_moeda_md(total_retido)} ({percentual_retido:.1%})  ·  "
            f"Líquido ao fornecedor: {fmt_moeda_md(total_liquido)} ({1 - percentual_retido:.1%})  ·  "
            f"Total pago: {fmt_moeda_md(total_pago)}"
        ),
    )

st.divider()

display_cols = {
    "Data": "Data",
    "Orgao_Nome": "Órgão",
    "Unidade_Nome": "Unidade",
    "Fornecedor_Nome": "Fornecedor",
    "Fonte": "Fonte (código)",
    "Liquidacao": "Liquidação",
    "Empenho": "Empenho",
    "Natureza": "Natureza da Despesa",
    "Valor_Pago": "Valor Pago",
    "Retencoes": "Retenções",
    "Liquido": "Líquido",
}

tabela = filtered[list(display_cols.keys())].rename(columns=display_cols)
tabela["Data"] = tabela["Data"].dt.strftime("%d/%m/%Y")

st.dataframe(
    tabela,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Valor Pago": st.column_config.NumberColumn(format="R$ %.2f"),
        "Retenções": st.column_config.NumberColumn(format="R$ %.2f"),
        "Líquido": st.column_config.NumberColumn(format="R$ %.2f"),
    },
)

st.divider()
st.subheader("Valor Pago por Secretaria")
st.caption(
    "Retenções e valor líquido repassado ao fornecedor, somados por Órgão/Secretaria, "
    "dentro dos filtros selecionados acima."
)

agg = filtered.groupby("Orgao_Nome", as_index=False)[["Liquido", "Retencoes"]].sum()
agg["Total"] = agg["Liquido"] + agg["Retencoes"]
agg = agg[agg["Total"] > 0].sort_values("Total", ascending=True).reset_index(drop=True)

if agg.empty:
    st.info("Sem valores para exibir com os filtros atuais.")
else:
    agg["Pct_Liquido"] = agg["Liquido"] / agg["Total"]
    agg["Pct_Retido"] = agg["Retencoes"] / agg["Total"]

    axis_max = agg["Total"].max()
    label_threshold = axis_max * 0.09

    def rotulos(valores):
        return [fmt_moeda(v) if v >= label_threshold else "" for v in valores]

    try:
        is_dark = st.context.theme.type == "dark"
    except Exception:
        is_dark = False

    cor_liquido = "#3987e5" if is_dark else "#2a78d6"
    cor_retido = "#d95926" if is_dark else "#eb6834"
    template = "plotly_dark" if is_dark else "plotly_white"

    fig_barra = go.Figure()
    fig_barra.add_bar(
        name="Líquido ao Fornecedor",
        y=agg["Orgao_Nome"],
        x=agg["Liquido"],
        orientation="h",
        marker_color=cor_liquido,
        text=rotulos(agg["Liquido"]),
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="white", size=11),
        customdata=agg["Pct_Liquido"] * 100,
        hovertemplate="<b>%{y}</b><br>Líquido: %{x:,.2f}<br>%{customdata:.1f}%% do total<extra></extra>",
    )
    fig_barra.add_bar(
        name="Retido",
        y=agg["Orgao_Nome"],
        x=agg["Retencoes"],
        orientation="h",
        marker_color=cor_retido,
        text=rotulos(agg["Retencoes"]),
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="white", size=11),
        customdata=agg["Pct_Retido"] * 100,
        hovertemplate="<b>%{y}</b><br>Retido: %{x:,.2f}<br>%{customdata:.1f}%% do total<extra></extra>",
    )
    fig_barra.update_layout(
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
    fig_barra.update_xaxes(showgrid=True, gridcolor="rgba(128,128,128,0.3)", tickformat=",.0f", tickprefix="R$ ")
    fig_barra.update_yaxes(showgrid=False)

    st.plotly_chart(fig_barra, use_container_width=True)

st.divider()
st.subheader("Proporção do Valor Pago entre as Secretarias")
st.caption(
    "Participação de cada Secretaria (Órgão) no total de Valor Pago, dentro dos "
    "filtros selecionados acima. Cor mais escura = maior valor pago."
)

pie_agg = filtered.groupby("Orgao_Nome", as_index=False)["Valor_Pago"].sum()
pie_agg = pie_agg[pie_agg["Valor_Pago"] > 0].sort_values(
    "Valor_Pago", ascending=True
).reset_index(drop=True)

if pie_agg.empty:
    st.info("Sem valores para exibir com os filtros atuais.")
else:
    RAMPA_SEQUENCIAL = [
        "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
        "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b",
    ]
    n = len(pie_agg)
    posicoes = np.linspace(0, len(RAMPA_SEQUENCIAL) - 1, n).round().astype(int)
    pie_agg["cor"] = [RAMPA_SEQUENCIAL[i] for i in posicoes]
    pie_agg = pie_agg.sort_values("Valor_Pago", ascending=False).reset_index(drop=True)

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
                values=pie_agg["Valor_Pago"],
                hole=0.45,
                sort=False,
                marker=dict(colors=pie_agg["cor"], line=dict(color=cor_borda, width=2)),
                texttemplate="%{percent:.1%}",
                textposition="auto",
                textfont=dict(size=12),
                customdata=[fmt_moeda(v) for v in pie_agg["Valor_Pago"]],
                hovertemplate="<b>%{label}</b><br>Pago: %{customdata}<br>%{percent}<extra></extra>",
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

st.divider()
st.subheader("Ranking de Pagamentos por Fornecedor")
st.caption(
    "Soma de pagamentos por fornecedor, dentro dos filtros selecionados acima."
)

rank_df = filtered.groupby(["Fornecedor_Codigo", "Fornecedor_Nome"], as_index=False).agg(
    Valor_Pago=("Valor_Pago", "sum"),
    Retencoes=("Retencoes", "sum"),
    Liquido=("Liquido", "sum"),
    Numero_Pagamentos=("Valor_Pago", "size"),
)
rank_df = rank_df[rank_df["Valor_Pago"] > 0].sort_values(
    "Valor_Pago", ascending=False
).reset_index(drop=True)
rank_df.insert(0, "Posição", rank_df.index + 1)

if rank_df.empty:
    st.info("Sem pagamentos para exibir com os filtros atuais.")
else:
    top_n = st.slider(
        "Quantidade de fornecedores no ranking",
        min_value=5,
        max_value=min(250, len(rank_df)),
        value=min(15, len(rank_df)),
        step=5,
    )
    st.caption(f"{len(rank_df)} fornecedor(es) distinto(s) no total, dentro dos filtros atuais.")

    tabela_rank = rank_df.head(top_n).rename(
        columns={
            "Fornecedor_Nome": "Fornecedor",
            "Valor_Pago": "Valor Pago",
            "Retencoes": "Retenções",
            "Liquido": "Líquido",
            "Numero_Pagamentos": "Nº Pagamentos",
        }
    )[["Posição", "Fornecedor", "Nº Pagamentos", "Valor Pago", "Retenções", "Líquido"]]

    st.dataframe(
        tabela_rank,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Valor Pago": st.column_config.NumberColumn(format="R$ %.2f"),
            "Retenções": st.column_config.NumberColumn(format="R$ %.2f"),
            "Líquido": st.column_config.NumberColumn(format="R$ %.2f"),
        },
    )

    grafico_rank = rank_df.head(top_n).sort_values("Valor_Pago", ascending=True)

    RAMPA_SEQUENCIAL = [
        "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
        "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b",
    ]
    posicoes = np.linspace(0, len(RAMPA_SEQUENCIAL) - 1, len(grafico_rank)).round().astype(int)
    cores_rank = [RAMPA_SEQUENCIAL[i] for i in posicoes]

    try:
        is_dark = st.context.theme.type == "dark"
    except Exception:
        is_dark = False

    template = "plotly_dark" if is_dark else "plotly_white"

    axis_max = grafico_rank["Valor_Pago"].max()
    label_threshold = axis_max * 0.12

    def rotulos_rank(valores):
        return [fmt_moeda(v) if v >= label_threshold else "" for v in valores]

    fig_rank = go.Figure()
    fig_rank.add_bar(
        y=grafico_rank["Fornecedor_Nome"],
        x=grafico_rank["Valor_Pago"],
        orientation="h",
        marker_color=cores_rank,
        text=rotulos_rank(grafico_rank["Valor_Pago"]),
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="white", size=11),
        customdata=grafico_rank[["Numero_Pagamentos"]],
        hovertemplate="<b>%{y}</b><br>Valor Pago: %{x:,.2f}<br>Nº pagamentos: %{customdata[0]}<extra></extra>",
    )
    fig_rank.update_layout(
        template=template,
        height=90 + 30 * len(grafico_rank),
        margin=dict(l=10, r=10, t=10, b=10),
        showlegend=False,
        xaxis_title=None,
        yaxis_title=None,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig_rank.update_xaxes(showgrid=True, gridcolor="rgba(128,128,128,0.3)", tickformat=",.0f", tickprefix="R$ ")
    fig_rank.update_yaxes(showgrid=False)

    st.plotly_chart(fig_rank, use_container_width=True)
