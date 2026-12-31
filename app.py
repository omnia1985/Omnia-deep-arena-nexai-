# -*- coding: utf-8 -*-
import os
import uuid
import io
import requests
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
import stripe
from dotenv import load_dotenv
from supabase import create_client, Client
from huggingface_hub import HfApi

load_dotenv()
st.set_page_config(
    page_title="Omnia DeepArena NexIA — London, UK",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded"
)

# فرض الوضع الداكن الإجباري على كل العناصر لمنع ظهور أي خلفية بيضاء
st.markdown("""
<style>
@import url('https://googleapis.com');

:root {
    color-scheme: dark !important;
}

html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: radial-gradient(circle at 15% 0%, #101827 0%, #0b0f19 50%, #070a12 100%) !important;
    background-color: #0b0f19 !important;
    color: #f8fafc !important;
    font-family: 'Inter', system-ui, sans-serif !important;
}

header[data-testid="stHeader"] { background: transparent !important; }
div[data-testid="stDecoration"],
div[data-testid="stAppDeployButton"],
div[data-testid="stToolbarActions"],
span[data-testid="stMainMenu"] { display: none !important; }

button[data-testid="stExpandSidebarButton"],
div[data-testid="stSidebarCollapsedControl"] {
    visibility: visible !important;
    display: flex !important;
    color: #00ffcc !important;
}

[data-testid="stSidebar"] {
    background-color: #0d1322 !important;
    border-right: 1px solid rgba(0, 255, 204, 0.2) !important;
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }

/* إجبار حقول الإدخال والقوائم المنسدلة على الخلفية الداكنة والنص الأبيض الواضح */
input, textarea, select,
[data-baseweb="input"] > div,
[data-baseweb="select"] > div,
[data-baseweb="base-input"] {
    background-color: #111827 !important;
    color: #f8fafc !important;
    border: 1px solid rgba(0, 255, 204, 0.25) !important;
    border-radius: 10px !important;
}
input::placeholder { color: #94a3b8 !important; }
ul[role="listbox"], ul[role="listbox"] li {
    background-color: #111827 !important;
    color: #f8fafc !important;
}

/* البطاقات والنصوص */
h1, h2, h3, h4, p, label, span { color: #f8fafc !important; }
.block-container { padding-top: 2rem !important; }
.nx-title {
    font-size: 2rem; font-weight: 800; margin-bottom: .15rem;
    background: linear-gradient(90deg, #00ffcc 0%, #f59e0b 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.nx-sub { color: #94a3b8 !important; font-size: .95rem; margin-bottom: 1rem; }
.nx-card {
    background: #111827 !important;
    border: 1px solid rgba(0, 255, 204, 0.18) !important;
    border-radius: 14px; padding: 16px 18px; margin-bottom: 12px;
}
.nx-card-title { color: #00ffcc !important; font-weight: 700; font-size: .74rem; letter-spacing: 1.3px; text-transform: uppercase; margin-bottom: 6px; }
.nx-card-body { color: #cbd5e1 !important; font-size: .92rem; line-height: 1.55; }
.nx-metric {
    background: #111827 !important;
    border: 1px solid rgba(0, 255, 204, 0.2) !important;
    border-radius: 14px; padding: 14px 16px; text-align: center;
}
.nx-metric-label { color: #94a3b8 !important; font-size: .7rem; letter-spacing: 1.2px; text-transform: uppercase; }
.nx-metric-value { color: #00ffcc !important; font-size: 1.65rem; font-weight: 800; margin-top: 4px; }
.nx-metric-amber { color: #f59e0b !important; font-size: 1.65rem; font-weight: 800; margin-top: 4px; }
.nx-brand { font-size: 1.2rem; font-weight: 800; color: #00ffcc !important; }
.nx-brand-sub { font-size: .68rem; color: #f59e0b !important; letter-spacing: 2px; text-transform: uppercase; }
.nx-badge-verified {
    display: inline-block; background: rgba(0, 255, 204, 0.12) !important;
    color: #00ffcc !important; border: 1px solid #00ffcc !important;
    padding: 3px 10px; border-radius: 999px; font-size: 0.72rem; font-weight: 700;
}

/* الأزرار */
.stButton > button, [data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(90deg, #00ffcc 0%, #00c9a7 100%) !important;
    color: #06121a !important; font-weight: 800 !important; border: none !important;
    border-radius: 10px !important; padding: .55rem 1.1rem !important; width: 100%;
}
.stButton > button p, [data-testid="stFormSubmitButton"] > button p {
    color: #06121a !important; font-weight: 800 !important;
}
.stButton > button:hover { box-shadow: 0 0 20px rgba(0, 255, 204, 0.55) !important; }
.stButton > button:disabled { background: #1f2937 !important; color: #6b7280 !important; }
[data-testid="stDialog"] > div { background-color: #0f172a !important; color: #f8fafc !important; }
</style>
""", unsafe_allow_html=True)

try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_ANON_KEY = st.secrets["SUPABASE_ANON_KEY"]
    STRIPE_SECRET_KEY = st.secrets["STRIPE_SECRET_KEY"]
    APP_BASE_URL = st.secrets.get("APP_BASE_URL", "https://onrender.com")
except Exception:
    SUPABASE_URL = os.getenv("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
    STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
    APP_BASE_URL = os.getenv("APP_BASE_URL", "https://onrender.com")

MODEL_VERSION = "Omnia-Vision-v1.0 (Self-Training Active)"

def get_client() -> Client:
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        st.error("⚠️ Missing SUPABASE keys in Secrets.")
        st.stop()
    client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)
    tok = st.session_state.get("access_token")
    ref = st.session_state.get("refresh_token")
    if tok and ref:
        try:
            client.auth.set_session(tok, ref)
        except Exception:
            st.session_state.access_token = None
            st.session_state.refresh_token = None
    return client

def check_subscription(required_plan_keyword):
    client = get_client()
    try:
        user_email = st.session_state.get('user_email', '')
        if user_email == "alibejaoui981@gmail.com":
            return True
        res = client.table("subscriptions").select("plan, status").eq("status", "active").execute()
        plans = res.data or []
        for p in plans:
            plan_name = str(p.get("plan", "")).lower()
            if required_plan_keyword.lower() in plan_name:
                return True
        return False
    except Exception:
        return False

DEFAULTS = {
    "lang": "EN",
    "page": "nav_billing",
    "access_token": None,
    "refresh_token": None,
    "user_id": None,
    "user_email": None,
    "role": "player",
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
