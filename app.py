import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
from typing import Dict, List
from utils_parsers import parse_pdf_file
import time

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(
    page_title="Dashboard de Faturas",
    page_icon="💳",
    layout="wide"
)

# --- FUNÇÕES DE CACHE E CÁLCULO ---

@st.cache_data
def process_uploaded_file(uploaded_file):
    """Processa um único arquivo PDF carregado e retorna um DataFrame."""
    file_bytes = uploaded_file.read()
    df = parse_pdf_file(file_bytes)
    if df is not None and not df.empty:
        df["fatura_arquivo"] = uploaded_file.name
    return df

@st.cache_data
def calculate_metrics(df: pd.DataFrame) -> Dict:
    """Calcula as principais métricas a partir de um DataFrame de transações."""
    if df.empty:
        return {}
    
    total_gasto = df["valor"].sum()
    gastos_categoria = df.groupby("categoria")["valor"].sum().sort_values(ascending=False)
    parceladas = df[df["parcela_total"].notnull()]
    
    return {
        "total_gasto": total_gasto,
        "qtd_transacoes": len(df),
        "ticket_medio": df["valor"].mean(),
        "categoria_principal": gastos_categoria.index[0] if not gastos_categoria.empty else "N/A",
        "perc_parcelado": (parceladas["valor"].sum() / total_gasto * 100) if total_gasto > 0 else 0,
        "estabelecimento_frequente": df["descricao"].value_counts().index[0] if not df.empty else "N/A"
    }

# --- FUNÇÕES DE RENDERIZAÇÃO DE COMPONENTES ---

def display_main_metrics(metrics: Dict):
    """Exibe as métricas principais em colunas."""
    st.subheader("📊 Métricas Principais")
    cols = st.columns(5)
    with cols[0]:
        st.metric("💰 Gasto Total", f"R$ {metrics.get('total_gasto', 0):,.2f}")
    with cols[1]:
        st.metric("🧾 Transações", f"{metrics.get('qtd_transacoes', 0):,}")
    with cols[2]:
        st.metric("🎯 Ticket Médio", f"R$ {metrics.get('ticket_medio', 0):,.2f}")
    with cols[3]:
        st.metric("🏆 Categoria Principal", metrics.get('categoria_principal', 'N/A'))
    with cols[4]:
        st.metric("💳 % Parcelado", f"{metrics.get('perc_parcelado', 0):.1f}%")

def render_sidebar_filters(df: pd.DataFrame):
    """Renderiza os filtros na barra lateral e retorna o DataFrame filtrado."""
    st.sidebar.header("🔍 Filtros Avançados")
    
    meses_disp = sorted(df["mes_ano"].unique(), key=lambda x: datetime.strptime(x, "%m/%Y"))
    categorias_disp = sorted(df["categoria"].unique())
    
    sel_meses = st.sidebar.multiselect("🗓️ Mês/Ano", meses_disp, default=meses_disp)
    sel_categorias = st.sidebar.multiselect("🏷️ Categorias", categorias_disp, default=categorias_disp)
    
    valor_min, valor_max = float(df["valor"].min()), float(df["valor"].max())
    
    if valor_min == valor_max: # Evita erro no slider se houver apenas uma transação
        valor_max += 1

    sel_valor = st.sidebar.slider(
        "💰 Faixa de Valores (R$)",
        min_value=valor_min,
        max_value=valor_max,
        value=(valor_min, valor_max)
    )
    
    apenas_parcelado = st.sidebar.checkbox("💳 Apenas compras parceladas")

    filtered_df = df[
        df["mes_ano"].isin(sel_meses) &
        df["categoria"].isin(sel_categorias) &
        (df["valor"] >= sel_valor[0]) & (df["valor"] <= sel_valor[1])
    ].copy()
    
    if apenas_parcelado:
        filtered_df = filtered_df[filtered_df["parcela_total"].notnull()]
        
    return filtered_df

def render_temporal_tab(df: pd.DataFrame):
    """Renderiza a aba de análise temporal."""
    st.markdown("### 📈 Análise Temporal de Gastos")
    col1, col2 = st.columns(2)
    
    with col1:
        g_mes = df.groupby("mes_ano_dt")["valor"].sum().reset_index().sort_values("mes_ano_dt")
        g_mes["mes_ano"] = g_mes["mes_ano_dt"].dt.strftime("%m/%Y")
        fig = px.bar(g_mes, x="mes_ano", y="valor", title="💰 Gasto Total por Mês", text_auto='.2s')
        st.plotly_chart(fig, use_container_width=True)
        
    with col2:
        g_daily = df.groupby("data")["valor"].sum().reset_index()
        fig = px.line(g_daily, x="data", y="valor", title="📅 Evolução Diária de Gastos", markers=True)
        st.plotly_chart(fig, use_container_width=True)

def render_categories_tab(df: pd.DataFrame):
    """Renderiza a aba de análise por categorias."""
    st.markdown("### 🏷️ Análise por Categorias")
    col1, col2 = st.columns(2)
    
    with col1:
        g_cat = df.groupby("categoria")["valor"].sum().reset_index()
        fig = px.pie(g_cat, values="valor", names="categoria", title="🥧 Distribuição por Categoria", hole=0.4)
        st.plotly_chart(fig, use_container_width=True)
        
    with col2:
        pivot_cat_mes = df.pivot_table(values="valor", index="categoria", columns="mes_ano", aggfunc="sum", fill_value=0)
        fig = px.imshow(pivot_cat_mes, title="🔥 Heatmap: Categoria vs. Mês", aspect="auto", color_continuous_scale="Blues")
        st.plotly_chart(fig, use_container_width=True)

def render_details_and_editor_tab(df: pd.DataFrame, all_categories: List[str]):
    """Renderiza a tabela detalhada com editor de categorias e opções de download."""
    st.markdown("### 📋 Detalhamento e Edição de Transações")
    st.info("💡 Você pode editar a categoria de uma transação diretamente na tabela abaixo. Os gráficos e métricas serão atualizados automaticamente.")

    cols_config = {
        "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
        "descricao": st.column_config.TextColumn("Descrição", width="large"),
        "valor": st.column_config.NumberColumn("Valor (R$)", format="R$ %.2f"),
        "categoria": st.column_config.SelectboxColumn("Categoria", options=all_categories, required=True),
        "parcela_atual": st.column_config.NumberColumn("Parcela"),
    }
    
    display_cols = ["data", "descricao", "valor", "categoria", "parcela_atual", "parcela_total"]
    
    edited_df = st.data_editor(
        df[display_cols],
        column_config=cols_config,
        use_container_width=True,
        height=400,
        key="data_editor"
    )

    st.markdown("### 💾 Downloads")
    csv_data = edited_df.to_csv(index=False).encode('utf-8-sig')
    st.download_button(
        label="📊 Baixar Dados Editados (CSV)",
        data=csv_data,
        file_name=f"transacoes_editadas_{datetime.now().strftime('%Y%m%d')}.csv",
        mime='text/csv',
    )
    return edited_df

def render_pareto_chart_tab(df: pd.DataFrame):
    """Renderiza a aba com a análise de Pareto por estabelecimento."""
    st.markdown("###  Pareto: Concentração de Gastos (80/20)")
    st.info("Este gráfico mostra quais estabelecimentos são responsáveis pela maior parte dos seus gastos, ajudando a identificar onde focar para economizar.")

    if df.empty:
        st.warning("Não há dados para gerar a análise de Pareto.")
        return

    gasto_local = df.groupby("descricao")["valor"].sum().sort_values(ascending=False).reset_index()
    
    gasto_local["percent"] = (gasto_local["valor"] / gasto_local["valor"].sum()) * 100
    gasto_local["cum_percent"] = gasto_local["percent"].cumsum()

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(x=gasto_local["descricao"], y=gasto_local["valor"], name="Gasto (R$)"),
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(x=gasto_local["descricao"], y=gasto_local["cum_percent"], name="% Acumulado", mode='lines+markers'),
        secondary_y=True,
    )

    fig.update_layout(
        title_text="Análise de Pareto por Estabelecimento",
        xaxis_tickangle=-45,
        showlegend=False
    )
    fig.update_yaxes(title_text="<b>Gasto Total (R$)</b>", secondary_y=False)
    fig.update_yaxes(title_text="<b>Percentual Acumulado (%)</b>", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)


def display_welcome_message():
    """Exibe a tela inicial quando nenhum arquivo é carregado."""
    st.markdown("### 🚀 Como usar este dashboard:")
    st.markdown("""
    1.  **📂 Carregue suas faturas**: Envie um ou mais arquivos PDF no campo acima.
    2.  **🔍 Aplique filtros**: Use a barra lateral para refinar sua análise.
    3.  **✏️ Edite categorias**: Corrija a categorização na aba de 'Detalhamento'.
    4.  **📊 Analise os insights**: Explore as abas para entender seus padrões de consumo.
    """)
    st.info("💡 **Dica**: Para melhores resultados, certifique-se de que os PDFs estão legíveis.")

# --- APLICAÇÃO PRINCIPAL ---

st.title("💳 Dashboard Inteligente de Faturas de Cartão")

uploaded_files = st.file_uploader(
    "📁 Envie suas faturas em formato PDF",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    progress_bar = st.progress(0, "Processando arquivos...")
    dfs = []
    for i, file in enumerate(uploaded_files):
        progress_bar.progress(i / len(uploaded_files), f"Processando {file.name}...")
        df = process_uploaded_file(file)
        if df is not None:
            dfs.append(df)
    
    progress_bar.progress(1.0, "Processamento concluído!")
    time.sleep(1)
    progress_bar.empty()

    if not dfs:
        st.error("❌ Nenhuma transação válida foi encontrada nos arquivos. Verifique os PDFs.")
        st.stop()
        
    data = pd.concat(dfs, ignore_index=True)
    
    data["data"] = pd.to_datetime(data["data"])
    data["mes_ano"] = data["data"].dt.strftime("%m/%Y")
    data["mes_ano_dt"] = data["data"].dt.to_period("M").dt.to_timestamp()
    data = data.sort_values(by="data").reset_index(drop=True)
    all_categories = sorted(data["categoria"].unique())

    filtered_data = render_sidebar_filters(data)

    if filtered_data.empty:
        st.warning("⚠️ Nenhuma transação encontrada com os filtros selecionados.")
        st.stop()
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Visão Geral",
        "🏷️ Análise de Categorias",
        " Pareto (80/20)",
        "📋 Detalhamento e Edição"
    ])

    with tab4:
        edited_data = render_details_and_editor_tab(filtered_data, all_categories)
    
    final_data_to_display = pd.merge(
        filtered_data.drop(columns=['categoria']), 
        edited_data[['categoria']], 
        left_index=True, 
        right_index=True
    )
    
    metrics = calculate_metrics(final_data_to_display)
    
    with tab1:
        display_main_metrics(metrics)
        render_temporal_tab(final_data_to_display)

    with tab2:
        render_categories_tab(final_data_to_display)
        
    with tab3:
        render_pareto_chart_tab(final_data_to_display)

else:
    display_welcome_message()