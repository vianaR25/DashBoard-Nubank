# 💳 Dashboard Inteligente de Faturas de Cartão

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-red?style=for-the-badge&logo=streamlit)
![Pandas](https://img.shields.io/badge/Pandas-2.0%2B-purple?style=for-the-badge&logo=pandas)
![Plotly](https://img.shields.io/badge/Plotly-5.15%2B-green?style=for-the-badge&logo=plotly)

---


### 🎯 Sobre o Projeto

Este projeto foi desenvolvido como um portfólio de análise de dados para demonstrar habilidades em Python, processamento de dados e visualização interativa. A aplicação transforma faturas de cartão de crédito em formato PDF, que são tipicamente difíceis de analisar, em um dashboard interativo e inteligente. O objetivo é extrair, categorizar e visualizar transações para fornecer insights acionáveis sobre os padrões de gastos do usuário.

---

### ✨ Principais Funcionalidades

* **📄 Processamento de PDFs:** Extrai dados de transações diretamente de arquivos PDF de faturas, com suporte a OCR para documentos escaneados.
* **📊 Dashboard Interativo:** Interface rica construída com Streamlit, apresentando métricas chave e gráficos dinâmicos.
* **🏷️ Categorização Automática:** As despesas são categorizadas automaticamente usando um sistema de regras customizável (via arquivo `categories.yaml`).
* **✏️ Edição Dinâmica:** Permite que o usuário corrija ou altere a categoria de qualquer transação diretamente na interface, com atualização automática dos gráficos.
* **📈 Análises Avançadas:** Inclui múltiplas visualizações, como análise temporal, distribuição por categoria e um Gráfico de Pareto (80/20) para identificar os principais focos de gasto.
* **🔍 Filtragem Completa:** Filtros avançados por data, categoria, valor da transação e tipo de compra (parcelada ou à vista).
* **💾 Exportação de Dados:** Funcionalidade para download dos dados processados e filtrados em formato CSV.

---

### 🛠️ Tecnologias Utilizadas

* **Linguagem:** Python
* **Dashboard:** Streamlit
* **Manipulação de Dados:** Pandas
* **Visualização de Dados:** Plotly
* **Extração de PDF:** PDFPlumber
* **OCR:** PyTesseract & PDF2Image
* **Configuração:** PyYAML
* **Utilitários:** Unidecode

---

### 🚀 Como Executar o Projeto

Siga os passos abaixo para executar o projeto localmente.

1.  **Clone o repositório:**
    ```bash
    git clone [https://github.com/seu-usuario/nome-do-repositorio.git](https://github.com/seu-usuario/nome-do-repositorio.git)
    cd nome-do-repositorio
    ```

2.  **Crie um ambiente virtual:**
    ```bash
    python -m venv venv
    source venv/bin/activate  # No Windows: venv\Scripts\activate
    ```

3.  **Instale as dependências:**
    ```bash
    pip install -r requirements.txt
    ```
    *Nota: PyTesseract requer a instalação do Tesseract OCR no seu sistema operacional.*

4.  **Execute a aplicação Streamlit:**
    ```bash
    streamlit run app.py
    ```

---

# DashBoard-Nubank
