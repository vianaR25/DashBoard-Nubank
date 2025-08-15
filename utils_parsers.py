import re
import io
import yaml
from typing import List, Dict, Optional, Tuple
import pdfplumber
from datetime import datetime
import pandas as pd
from unidecode import unidecode
import streamlit as st

try:
    from pdf2image import convert_from_bytes
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

@st.cache_data
def load_category_rules() -> Dict:
    """Carrega as regras de categorização do arquivo categories.yaml."""
    try:
        with open("categories.yaml", "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        st.error("Arquivo 'categories.yaml' não encontrado. Crie o arquivo para a categorização funcionar.")
        return {}
    except Exception as e:
        st.error(f"Erro ao ler 'categories.yaml': {e}")
        return {}

def brl_to_float(v: str) -> Optional[float]:
    if not isinstance(v, str): return None
    try:
        v = v.strip().replace("R$", "").replace(".", "").replace(",", ".").strip()
        return float(v)
    except (ValueError, AttributeError): return None

def detect_header_month(text: str) -> Optional[Tuple[int, int]]:
    meses_full = {"JANEIRO": 1, "FEVEREIRO": 2, "MARCO": 3, "ABRIL": 4, "MAIO": 5, "JUNHO": 6, "JULHO": 7, "AGOSTO": 8, "SETEMBRO": 9, "OUTUBRO": 10, "NOVEMBRO": 11, "DEZEMBRO": 12}
    meses_abbr = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6, "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12}
    text_upper_unidecoded = unidecode(text.upper())
    m_fatura = re.search(r'FATURA DE\s+([A-Z]+)', text_upper_unidecoded)
    if m_fatura:
        month_name = m_fatura.group(1)
        month_num = meses_full.get(month_name)
        if month_num:
            m_year = re.search(r'(\d{4})', text)
            if m_year: return (month_num, int(m_year.group(1)))
    m_vencimento = re.search(r'VENCIMENTO\s+\d{2}\s+([A-Z]{3})\s+(\d{4})', text_upper_unidecoded)
    if m_vencimento:
        month_abbr = m_vencimento.group(1)
        month_num = meses_abbr.get(month_abbr)
        if month_num: return (month_num, int(m_vencimento.group(2)))
    return None

def _ocr_pdf_to_text(pdf_bytes: bytes) -> str:
    if not OCR_AVAILABLE:
        st.warning("Bibliotecas de OCR não estão disponíveis. O OCR foi desativado.")
        return ""
    try:
        images = convert_from_bytes(pdf_bytes, dpi=300)
        return "\n".join([pytesseract.image_to_string(img, lang="por") for img in images])
    except Exception as e:
        st.error(f"Erro durante o OCR: {e}.")
        return ""

def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_pages = []
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            text_pages = [page.extract_text() or "" for page in pdf.pages]
    except Exception as e:
        st.warning(f"Erro ao extrair texto com pdfplumber: {e}. Tentando OCR.")
    full_text = "\n".join(text_pages).strip()
    if len(full_text) < 200 or not any(char.isalpha() for char in full_text):
        st.info("PDF com pouco texto ou em formato de imagem. Tentando OCR...")
        return _ocr_pdf_to_text(file_bytes)
    return full_text

def normalize_description(desc: str) -> str:
    return re.sub(r'\s+', ' ', desc).strip()

def detect_installments(desc: str) -> Tuple[Optional[int], Optional[int]]:
    match = re.search(r'\b(\d{1,2})/(\d{1,2})\b', desc)
    if match: return int(match.group(1)), int(match.group(2))
    return None, None

def categorize(desc: str, rules: Dict) -> str:
    desc_upper = unidecode(desc.upper())
    for category, keywords in rules.items():
        if any(keyword in desc_upper for keyword in keywords):
            return category
    return "OUTROS"

def is_payment_or_credit(desc: str) -> bool:
    keywords = ["PAGAMENTO", "PAGTO", "AJUSTE", "ESTORNO", "CREDITO", "REVERSAO", "IOF DE"]
    return any(keyword in unidecode(desc.upper()) for keyword in keywords)

def parse_transactions_from_text(text: str, default_month_year: Optional[Tuple[int,int]]) -> pd.DataFrame:
    lines = text.splitlines()
    records = []
    
    if not default_month_year:
        st.warning("Não foi possível determinar o mês/ano da fatura. As datas podem estar incorretas.")
        default_month_year = (datetime.now().month, datetime.now().year)

    category_rules = load_category_rules()

    meses_abbr = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6, "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12}
    transaction_regex = re.compile(r'^(\d{2})\s+([A-Z]{3})\s+(.*?)\s+(-?R\$\s*[\d.,]+)', re.IGNORECASE)

    for line in lines:
        line = line.strip()
        if is_payment_or_credit(line): continue
        match = transaction_regex.match(line)
        if not match: continue
        day_str, month_abbr, description, value_str = match.groups()
        day = int(day_str)
        month_num = meses_abbr.get(month_abbr.upper())
        value = brl_to_float(value_str.replace("-R$", "R$ -"))
        if not all([month_num, value is not None]): continue
        invoice_month, invoice_year = default_month_year
        transaction_year = invoice_year
        if month_num > invoice_month: transaction_year -= 1
        try:
            transaction_date = datetime(transaction_year, month_num, day)
        except ValueError: continue
        parcela_atual, parcela_total = detect_installments(description)
        
        final_category = categorize(description, category_rules)

        records.append({
            "data": transaction_date,
            "descricao": normalize_description(description),
            "valor": abs(value),
            "parcela_atual": parcela_atual,
            "parcela_total": parcela_total,
            "categoria": final_category
        })

    if not records: return pd.DataFrame()
    return pd.DataFrame(records)

def parse_pdf_file(file_bytes: bytes) -> Optional[pd.DataFrame]:
    text = extract_text_from_pdf(file_bytes)
    if not text: return None
    default_month_year = detect_header_month(text)
    df = parse_transactions_from_text(text, default_month_year)
    if df is None or df.empty: return None
    df['eh_pagamento_credito'] = df['valor'] < 0
    df = df[~df['eh_pagamento_credito']].copy()
    return df