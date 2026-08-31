import streamlit as st
from pathlib import Path

st.title("Fontes de Dados")
st.write(
    "Relatórios originais (PDF) exportados do sistema Equiplano, "
    "usados como fonte para as análises deste aplicativo."
)

PDF_DIR = Path(__file__).resolve().parent.parent / "data" / "pdf"

pdf_files = sorted(PDF_DIR.glob("*.pdf")) if PDF_DIR.exists() else []

if not pdf_files:
    st.warning(f"Nenhum arquivo PDF encontrado em: {PDF_DIR}")
else:
    for pdf_path in pdf_files:
        size_mb = pdf_path.stat().st_size / (1024 * 1024)
        col1, col2 = st.columns([4, 1])
        with col1:
            st.markdown(f"**{pdf_path.stem}**")
            st.caption(f"{size_mb:.1f} MB")
        with col2:
            with open(pdf_path, "rb") as f:
                st.download_button(
                    label="Baixar PDF",
                    data=f.read(),
                    file_name=pdf_path.name,
                    mime="application/pdf",
                    key=f"download_{pdf_path.name}",
                )
        st.divider()

st.header("CSV Convertidos")
st.write(
    "Versões em CSV estruturado dos relatórios acima, prontas para uso em "
    "planilhas ou outras análises."
)

CSV_DIR = Path(__file__).resolve().parent.parent / "data" / "csv"

csv_files = sorted(CSV_DIR.glob("*.csv")) if CSV_DIR.exists() else []

if not csv_files:
    st.warning(f"Nenhum arquivo CSV encontrado em: {CSV_DIR}")
else:
    for csv_path in csv_files:
        size_kb = csv_path.stat().st_size / 1024
        col1, col2 = st.columns([4, 1])
        with col1:
            st.markdown(f"**{csv_path.stem}**")
            st.caption(f"{size_kb:.0f} KB")
        with col2:
            with open(csv_path, "rb") as f:
                st.download_button(
                    label="Baixar CSV",
                    data=f.read(),
                    file_name=csv_path.name,
                    mime="text/csv",
                    key=f"download_{csv_path.name}",
                )
        st.divider()
