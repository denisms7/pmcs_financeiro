import streamlit as st

st.set_page_config(page_title="Auditoria 2026", layout="wide")

pages = {
    "Análise 2026": [
        st.Page("pages/Saldo_das_Contas.py", title="Saldo das Contas", icon="📊"),
        st.Page("pages/Liquidacao_Empenhada.py", title="Liquidação Empenhada", icon="📑"),
        st.Page("pages/Liquidacao_Paga.py", title="Liquidação Paga", icon="💰"),
        st.Page("pages/Fontes_de_Dados.py", title="Fontes de Dados", icon="🗂️"),
    ],
}

pg = st.navigation(pages)
pg.run()
