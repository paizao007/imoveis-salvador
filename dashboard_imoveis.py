import streamlit as st
import pandas as pd
import plotly.express as px
import os
import json
from universal_scraper_salvador import scrape_universal

# Configuração da página
st.set_page_config(page_title="Painel Imobiliário Salvador", layout="wide")

# Título
st.title("🏢 Painel Imobiliário de Salvador")
st.markdown("Base de dados unificada: **Apartamentos, Casas, Venda e Aluguel**.")

# Carregar lista completa de bairros
@st.cache_data
def get_all_bairros():
    if os.path.exists('bairros_salvador.json'):
        with open('bairros_salvador.json', 'r') as f:
            return json.load(f)
    return []

lista_bairros = get_all_bairros()
bairros_dict = {b['nome']: b['slug'] for b in lista_bairros}

# Carregar dados
def load_data():
    file_path = "imoveis_salvador_universal.csv"
    if not os.path.exists(file_path):
        return pd.DataFrame()
    
    df = pd.read_csv(file_path)
    
    def clean_price(price_str):
        try:
            if pd.isna(price_str) or price_str == "N/A":
                return None
            clean = str(price_str).replace('R$', '').replace('.', '').replace(',', '.').strip()
            return float(clean)
        except:
            return None

    df['Preço_Num'] = df['Preço'].apply(clean_price)
    return df

# Inicializar dados
if 'df' not in st.session_state:
    st.session_state.df = load_data()

# Sidebar - Atualização
st.sidebar.header("🔄 Atualizar Base")
if st.sidebar.button("Rodar Captação Universal"):
    with st.spinner("Captando novos imóveis (isso pode levar alguns minutos)..."):
        scrape_universal()
        st.session_state.df = load_data()
        st.success("Base de dados atualizada com sucesso!")

df = st.session_state.df

if df.empty:
    st.warning("Nenhum dado encontrado. Clique em 'Rodar Captação Universal' na barra lateral!")
else:
    # Sidebar - Filtros
    st.sidebar.header("📊 Filtros")
    
    # Filtro de Transação
    transacoes = df['Transação'].unique()
    transacao_sel = st.sidebar.multiselect("Tipo de Transação", transacoes, default=list(transacoes))
    
    # Filtro de Tipo de Imóvel
    tipos = df['Tipo'].unique()
    tipo_sel = st.sidebar.multiselect("Tipo de Imóvel", tipos, default=list(tipos))
    
    # Filtro de Bairro
    bairros_na_base = sorted(df['Bairro'].unique())
    bairros_selecionados = st.sidebar.multiselect("Filtrar por Bairros", bairros_na_base, default=bairros_na_base)
    
    # Filtro de Preço
    st.sidebar.subheader("Faixa de Preço (R$)")
    df_temp = df[(df['Transação'].isin(transacao_sel)) & (df['Tipo'].isin(tipo_sel))]
    p_min_base = float(df_temp['Preço_Num'].min()) if not df_temp['Preço_Num'].isna().all() else 0.0
    p_max_base = float(df_temp['Preço_Num'].max()) if not df_temp['Preço_Num'].isna().all() else 10000000.0
    
    col_p1, col_p2 = st.sidebar.columns(2)
    preco_min_input = col_p1.number_input("Mínimo", value=p_min_base, step=1000.0)
    preco_max_input = col_p2.number_input("Máximo", value=p_max_base, step=1000.0)
    
    # Aplicar filtros
    df_filtrado = df[
        (df['Transação'].isin(transacao_sel)) &
        (df['Tipo'].isin(tipo_sel)) &
        (df['Bairro'].isin(bairros_selecionados)) & 
        ((df['Preço_Num'] >= preco_min_input) & (df['Preço_Num'] <= preco_max_input) | df['Preço_Num'].isna())
    ]
    
    # Métricas principais
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de Imóveis", len(df_filtrado))
    col2.metric("Média de Preço", f"R$ {df_filtrado['Preço_Num'].mean():,.2f}" if not df_filtrado['Preço_Num'].isna().all() else "N/A")
    col3.metric("Casas", len(df_filtrado[df_filtrado['Tipo'] == 'Casa']))
    col4.metric("Apartamentos", len(df_filtrado[df_filtrado['Tipo'] == 'Apartamento']))
    
    # Gráficos
    c1, c2 = st.columns(2)
    
    with c1:
        st.subheader("Distribuição por Bairro")
        fig_bairro = px.bar(
            df_filtrado['Bairro'].value_counts().reset_index(), 
            x='Bairro', y='count', color='count'
        )
        st.plotly_chart(fig_bairro, use_container_width=True)
        
    with c2:
        st.subheader("Venda vs Aluguel")
        fig_trans = px.pie(df_filtrado, names='Transação', hole=0.4)
        st.plotly_chart(fig_trans, use_container_width=True)
    
    # Tabela de Dados
    st.subheader("Lista de Imóveis Detalhada")
    st.dataframe(
        df_filtrado[['Bairro', 'Tipo', 'Transação', 'Título', 'Preço', 'Características', 'Link']], 
        use_container_width=True,
        column_config={"Link": st.column_config.LinkColumn("Link")}
    )
    
    # Download
    csv = df_filtrado.to_csv(index=False).encode('utf-8-sig')
    st.download_button(label="Baixar Dados Filtrados (CSV)", data=csv, file_name='imoveis_salvador_filtrados.csv', mime='text/csv')

st.sidebar.markdown("---")
st.sidebar.info("Base de dados expandida com suporte a Casas e Aluguéis.")
