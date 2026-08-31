# PMCS Financeiro

Aplicativo em [Streamlit](https://streamlit.io) para acompanhamento da execução orçamentária e financeira da Prefeitura Municipal de Centenário do Sul, a partir dos relatórios exportados do sistema Equiplano.

## Estrutura do projeto

```
app.py                  # ponto de entrada / navegação entre páginas
pages/
  Liquidacao_Empenhada.py  # despesa líquida empenhada, filtros, gráficos e ranking por fornecedor
  Liquidacao_Paga.py       # despesa líquida paga (retenções x líquido), filtros, gráficos e ranking por fornecedor
  Saldo_das_Contas.py      # saldo das contas de despesa, filtros e gráficos
  Fontes_de_Dados.py       # download dos PDFs originais e dos CSVs convertidos
data/
  pdf/                   # relatórios originais em PDF, exportados do Equiplano
  csv/                   # mesmos relatórios convertidos para CSV estruturado
requirements.txt
```

## Como rodar localmente

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
streamlit run app.py
```

## Fonte dos dados

Os arquivos em `data/pdf` são relatórios de execução orçamentária (despesa empenhada, despesa paga, estornos de pagamento e saldo das contas de despesa) exportados do sistema Equiplano. Os arquivos em `data/csv` são a versão estruturada desses mesmos relatórios, gerada a partir da posição do texto em cada PDF (os relatórios não têm uma grade de tabela real).
