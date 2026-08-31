import streamlit as st

st.set_page_config(page_title="Auditoria 2026", layout="wide")

pages = {
    "Análise": [
        st.Page("pages/Luidacao_Paga.py", title="Luidação Paga", icon="💰"),
        st.Page("pages/Saldo_das_Contas.py", title="Saldo das Contas", icon="📊"),
        st.Page("pages/Fontes_de_Dados.py", title="Fontes de Dados", icon="🗂️"),
    ],
}

pg = st.navigation(pages)
pg.run()
