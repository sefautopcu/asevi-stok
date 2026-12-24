# src/ui_styles.py
import streamlit as st


def login_sayfasi_stillerini_uygula(accent_color, card_bg, border_color, text_color, subtext_color):
    """Giriş ekranının koyu cam dokulu CSS tasarımını ve zenginleştirilmiş kart/buton stillerini uygular."""
    st.markdown(
        f"""
        <style>
            div[data-testid="stMainBlockContainer"] {{
                padding-top: 32px !important;
                padding-bottom: 24px !important;
            }}
            .st-key-login-layout {{
                width: calc(100% - 32px) !important;
                max-width: 1180px !important;
                margin: 0 auto !important;
                padding-top: 42px !important;
                position: relative;
                left: 10px;
            }}
            .st-key-login-card {{
                min-height: 556px;
                margin-top: 71px;
                padding: 8px 32px 28px;
                box-sizing: border-box;
                gap: 10px !important;
                background: linear-gradient(160deg, rgba(15, 23, 42, 0.92) 0%, {card_bg} 100%) !important;
                border: 1px solid {border_color} !important;
                border-radius: 24px !important;
                box-shadow: 0 22px 60px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.06) !important;
                backdrop-filter: blur(14px);
            }}
            .stApp .st-key-login-card h2,
            .stApp .st-key-login-card h2:not([data-testid]) {{
                display: block !important;
                width: 100% !important;
                margin: 0 !important;
                padding: 0 !important;
                text-align: center !important;
                color: {text_color} !important;
                background: none !important;
                background-image: none !important;
                -webkit-background-clip: border-box !important;
                background-clip: border-box !important;
                -webkit-text-fill-color: {text_color} !important;
                font-size: 1.55rem !important;
                letter-spacing: -0.04em;
            }}
            .st-key-login-card .login-subtitle {{
                margin: 2px 0 8px;
                text-align: center;
                color: {subtext_color};
                font-size: 0.86rem;
            }}
            .st-key-login-card div[data-testid="stForm"] {{
                padding: 0 !important;
                background: transparent !important;
                border: 0 !important;
                box-shadow: none !important;
            }}
            .st-key-login-card [data-testid="stForm"] [data-testid="stMarkdownContainer"] p {{
                margin-bottom: 0 !important;
            }}

            /* Sol Hero Alanı */
            .login-hero {{
                padding: 8px 0 22px;
            }}
            .login-eyebrow {{
                display: inline-flex;
                align-items: center;
                gap: 6px;
                padding: 7px 14px;
                border: 1px solid rgba(16, 185, 129, 0.35);
                border-radius: 999px;
                color: {accent_color};
                background: rgba(16, 185, 129, 0.10);
                font-size: 0.76rem;
                font-weight: 700;
                letter-spacing: 0.05em;
                box-shadow: 0 4px 16px rgba(16, 185, 129, 0.12);
            }}
            .login-hero h1 {{
                margin: 22px 0 3px;
                padding: 0 !important;
                color: {text_color} !important;
                font-size: clamp(2.5rem, 3.2vw, 3rem) !important;
                line-height: 1.12;
                letter-spacing: -0.06em;
            }}
            .login-hero h1 .login-brand-accent {{
                color: {accent_color} !important;
            }}
            .login-hero h3 {{
                margin: -3px 0 12px;
                padding: 0 !important;
                color: {subtext_color};
                font-size: 1.05rem;
                font-weight: 600;
            }}
            .login-hero p {{
                max-width: 520px;
                color: {subtext_color};
                font-size: 0.92rem;
                line-height: 1.7;
            }}

            /* Zenginleştirilmiş 3x2 Bilgilendirme Kartları */
            .login-feature-grid {{
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 14px;
                margin-top: 12px;
            }}
            .login-feature-card {{
                position: relative;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                min-height: 148px;
                padding: 16px 16px 14px;
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 18px;
                background: linear-gradient(155deg, rgba(15, 23, 42, 0.92) 0%, rgba(9, 13, 26, 0.96) 100%);
                box-shadow: 0 10px 26px rgba(0, 0, 0, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.05);
                overflow: hidden;
                transition: transform 0.22s ease, border-color 0.22s ease,
                            box-shadow 0.22s ease, background 0.22s ease;
            }}
            .login-feature-card::before {{
                content: "";
                position: absolute;
                top: 0;
                left: 16px;
                right: 16px;
                height: 2px;
                border-radius: 2px;
                background: linear-gradient(90deg, transparent, var(--card-accent, {accent_color}), transparent);
                opacity: 0.85;
            }}
            .login-feature-card:nth-child(1) {{ --card-accent: #10b981; }}
            .login-feature-card:nth-child(2) {{ --card-accent: #f59e0b; }}
            .login-feature-card:nth-child(3) {{ --card-accent: #f43f5e; }}
            .login-feature-card:nth-child(4) {{ --card-accent: #38bdf8; }}
            .login-feature-card:nth-child(5) {{ --card-accent: #a855f7; }}
            .login-feature-card:nth-child(6) {{ --card-accent: #22c55e; }}

            .login-feature-card:hover {{
                transform: translateY(-4px);
                border-color: var(--card-accent, {accent_color}) !important;
                box-shadow: 0 16px 34px rgba(0, 0, 0, 0.48), 0 0 22px rgba(16, 185, 129, 0.14);
            }}
            .login-feature-top {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 8px;
                margin-bottom: 10px;
            }}
            .login-feature-icon {{
                display: inline-flex;
                align-items: center;
                justify-content: center;
                width: 36px;
                height: 36px;
                margin-bottom: 0;
                border-radius: 11px;
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.10);
                font-size: 1.2rem;
                box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
            }}
            .login-feature-badge {{
                padding: 3px 8px;
                border-radius: 999px;
                font-size: 0.64rem;
                font-weight: 700;
                letter-spacing: 0.05em;
                text-transform: uppercase;
                color: var(--card-accent, {accent_color});
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(148, 163, 184, 0.22);
            }}
            .login-feature-card h4 {{
                margin: 0 0 5px;
                padding: 0 !important;
                color: {text_color};
                font-size: 0.94rem;
                font-weight: 700;
                letter-spacing: -0.01em;
            }}
            .login-feature-card p {{
                margin: 0;
                color: {subtext_color};
                font-size: 0.76rem;
                line-height: 1.52;
            }}
            .login-feature-footer {{
                display: flex;
                align-items: center;
                gap: 6px;
                margin-top: 11px;
                padding-top: 8px;
                border-top: 1px solid rgba(148, 163, 184, 0.12);
                font-size: 0.69rem;
                font-weight: 600;
                color: #cbd5e1;
            }}
            .login-feature-footer::before {{
                content: "";
                width: 6px;
                height: 6px;
                border-radius: 50%;
                background: var(--card-accent, {accent_color});
                box-shadow: 0 0 8px var(--card-accent, {accent_color});
                flex-shrink: 0;
            }}

            .login-version {{
                margin-top: 20px;
                color: {subtext_color};
                font-size: 0.72rem;
                text-align: center;
                opacity: 0.75;
            }}

            /* Sağ Alt Lüks Misafir Girişi & İletişim Kart/Buton Alanı */
            .login-luxury-divider {{
                display: flex;
                align-items: center;
                gap: 12px;
                margin: 20px 0 14px;
                color: #64748b;
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
            }}
            .login-luxury-divider::before,
            .login-luxury-divider::after {{
                content: "";
                flex: 1;
                height: 1px;
                background: linear-gradient(90deg, transparent, rgba(148, 163, 184, 0.28), transparent);
            }}

            .login-luxury-hint {{
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 8px;
                padding: 8px 12px;
                margin-bottom: 8px;
                border-radius: 12px;
                background: rgba(15, 23, 42, 0.72);
                border: 1px solid rgba(148, 163, 184, 0.16);
                font-size: 0.72rem;
                color: #94a3b8;
            }}
            .login-luxury-hint strong {{
                color: #e2e8f0;
                font-weight: 700;
            }}

            /* Misafir Girişi ve İletişim Butonları (Luxury Glassmorphism) */
            .st-key-login-layout div[data-testid="stButton"] > button[kind="secondary"],
            div[data-testid="stButton"] > button[kind="secondary"] {{
                position: relative !important;
                min-height: 48px !important;
                padding: 11px 16px !important;
                background: linear-gradient(145deg, rgba(15, 23, 42, 0.94) 0%, rgba(30, 41, 59, 0.78) 100%) !important;
                border: 1px solid rgba(148, 163, 184, 0.24) !important;
                border-radius: 14px !important;
                color: #f8fafc !important;
                font-size: 0.85rem !important;
                font-weight: 600 !important;
                letter-spacing: 0.01em !important;
                box-shadow: 0 8px 22px rgba(0, 0, 0, 0.34), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
                transition: all 0.25s cubic-bezier(0.22, 1, 0.36, 1) !important;
            }}
            .st-key-login-layout div[data-testid="stButton"] > button[kind="secondary"]:hover,
            div[data-testid="stButton"] > button[kind="secondary"]:hover {{
                background: linear-gradient(145deg, rgba(16, 185, 129, 0.16) 0%, rgba(15, 23, 42, 0.96) 100%) !important;
                border-color: rgba(16, 185, 129, 0.55) !important;
                color: #ffffff !important;
                transform: translateY(-2px) !important;
                box-shadow: 0 12px 28px rgba(0, 0, 0, 0.45), 0 0 18px rgba(16, 185, 129, 0.22) !important;
            }}
            .st-key-login-layout div[data-testid="stButton"] > button[kind="secondary"]:active,
            div[data-testid="stButton"] > button[kind="secondary"]:active {{
                transform: translateY(0px) !important;
            }}

            @media (max-width: 900px) {{
                div[data-testid="stMainBlockContainer"] {{
                    padding-top: 24px !important;
                }}
                .st-key-login-layout {{
                    width: calc(100% - 32px) !important;
                    max-width: none !important;
                    left: 0;
                    padding-top: 24px !important;
                }}
                .st-key-login-layout [data-testid="stHorizontalBlock"] {{
                    flex-direction: column;
                    gap: 24px;
                }}
                .st-key-login-layout [data-testid="stColumn"] {{
                    width: 100% !important;
                    flex: 1 1 100% !important;
                    min-width: 100% !important;
                }}
                .st-key-login-card {{
                    min-height: 0;
                    margin-top: 0;
                    padding: 22px 18px;
                }}
                .login-feature-grid {{
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                    gap: 10px;
                }}
                .login-feature-card {{ padding: 13px; }}
            }}
            @media (max-width: 560px) {{
                .login-feature-grid {{
                    grid-template-columns: 1fr;
                }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )
