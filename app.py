"""
JAD PRINTING SHOP - Complete Business Management System
A Python-only management system for a single-owner printing business
in the Philippines. Built with Streamlit + SQLAlchemy + SQLite.
Run: streamlit run app.py
"""

import streamlit as st
from database import init_db
from views import (
    show_dashboard, show_orders, show_quotations,
    show_inventory, show_customers, show_production,
    show_reports, show_notifications, show_settings
)


# ─── Page Configuration ─────────────────────────────────────────────────────

st.set_page_config(
    page_title="JAD PRINTING SHOP",
    page_icon="logo/jad_logo.png",
    layout="wide",
    initial_sidebar_state="expanded"
)




# ─── Initialize Database ────────────────────────────────────────────────────

init_db()


# ─── Custom CSS ──────────────────────────────────────────────────────────────

st.markdown("""
<style>
    /* ── Global Fonts & Base ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* ── Sidebar Branding ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0D1117 0%, #161B22 100%);
        border-right: 1px solid #21262D;
    }

    [data-testid="stSidebar"] .stRadio > label {
        font-size: 0.95rem;
        padding: 2px 0;
    }

    /* ── Metric Cards ── */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #1A1F2E 0%, #252B3B 100%);
        border: 1px solid #2D3548;
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    }

    [data-testid="stMetricValue"] {
        font-weight: 700;
        font-size: 1.5rem;
    }

    [data-testid="stMetricLabel"] {
        font-weight: 500;
        font-size: 0.85rem;
        opacity: 0.85;
    }

    /* ── Buttons ── */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s ease;
        border: none;
    }

    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(255, 107, 53, 0.3);
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #FF6B35 0%, #FF8F65 100%);
        color: white;
        font-size: 1rem;
        padding: 0.6rem 1.5rem;
    }

    /* ── Expanders ── */
    .streamlit-expanderHeader {
        font-weight: 600;
        font-size: 0.95rem;
        background: #1A1F2E;
        border-radius: 8px;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        font-weight: 600;
        padding: 8px 20px;
    }

    /* ── Dataframes ── */
    .stDataFrame {
        border-radius: 8px;
        overflow: hidden;
    }

    /* ── Dividers ── */
    hr {
        border-color: #2D3548;
        opacity: 0.5;
    }

    /* ── Mobile Responsive ── */
    @media (max-width: 768px) {
        [data-testid="stMetric"] {
            padding: 12px 14px;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.2rem;
        }
        .stButton > button {
            font-size: 1rem;
            padding: 12px !important;
        }
    }

    /* ── Hide Streamlit branding ── */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* ── Sidebar nav radio style ── */
    [data-testid="stSidebar"] .stRadio > div {
        gap: 2px;
    }

    [data-testid="stSidebar"] .stRadio > div > label {
        padding: 10px 16px;
        border-radius: 8px;
        transition: background 0.2s;
        cursor: pointer;
    }

    [data-testid="stSidebar"] .stRadio > div > label:hover {
        background: rgba(255, 107, 53, 0.12);
    }

    /* Hide radio button dots/circles */
    [data-testid="stSidebar"] .stRadio [role="radiogroup"] label > div:first-child {
        display: none !important;
    }

    /* Highlight the active/selected nav item */
    [data-testid="stSidebar"] .stRadio [role="radiogroup"] label[data-selected="true"],
    [data-testid="stSidebar"] .stRadio [role="radiogroup"] label:has(input:checked) {
        background: rgba(255, 107, 53, 0.18) !important;
        border-left: 3px solid #FF6B35;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# ─── Sidebar Navigation ─────────────────────────────────────────────────────

with st.sidebar:
    # Logo / Header
    import os
    logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo", "jad_logo.png")
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.image(logo_path, width='stretch')

    st.markdown("""
    <div style='text-align:center; padding: 0 0 10px 0;'>
        <h2 style='margin:5px 0 0 0; color:#FF6B35; font-weight:700;'>JAD PRINTING</h2>
        <p style='margin:0; font-size:0.75rem; color:#8B949E; letter-spacing:2px;'>MANAGEMENT SYSTEM</p>
        <p style='margin:5px 0 0 0; font-size:0.7rem; color:#6B7280;'>Est. 2012 &bull; 14 Years</p>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # Navigation - clean labels, no emoji
    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Orders",
            "Quotations",
            "Inventory",
            "Customers",
            "Production",
            "Reports",
            "Notifications",
            "Settings",
        ],
        label_visibility="collapsed"
    )

    st.divider()

    # Quick stats footer
    st.markdown("""
    <div style='text-align:center; font-size:0.7rem; color:#6B7280; padding:10px 0;'>
        <p style='margin:0;'>JAD PRINTING SHOP</p>
        <p style='margin:0;'>Single-Owner Operated</p>
        <p style='margin:2px 0 0 0;'>Powered by Python + Streamlit</p>
    </div>
    """, unsafe_allow_html=True)


# ─── Page Router ─────────────────────────────────────────────────────────────

if page == "Dashboard":
    show_dashboard()
elif page == "Orders":
    show_orders()
elif page == "Quotations":
    show_quotations()
elif page == "Inventory":
    show_inventory()
elif page == "Customers":
    show_customers()
elif page == "Production":
    show_production()
elif page == "Reports":
    show_reports()
elif page == "Notifications":
    show_notifications()
elif page == "Settings":
    show_settings()
