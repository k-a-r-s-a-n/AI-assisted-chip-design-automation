"""Custom CSS and animations for the pipeline UI."""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'Inter', -apple-system, sans-serif; }
code, pre, .stCode { font-family: 'JetBrains Mono', monospace !important; }

.main .block-container {
    padding-top: 2rem; padding-bottom: 4rem; max-width: 1400px;
}

.hero-title {
    background: linear-gradient(135deg, #7C3AED 0%, #EC4899 50%, #F59E0B 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    background-clip: text; font-size: 2.75rem; font-weight: 800;
    letter-spacing: -0.03em; margin-bottom: 0.25rem;
    animation: fadeInDown 0.6s ease-out;
}

.hero-subtitle {
    color: #9CA3AF; font-size: 1rem; line-height: 1.6;
    margin-bottom: 2rem; animation: fadeIn 0.8s ease-out;
}

.custom-card {
    background: linear-gradient(135deg, rgba(124,58,237,0.05) 0%, rgba(19,19,26,0.8) 100%);
    border: 1px solid rgba(124,58,237,0.15); border-radius: 16px;
    padding: 1.25rem 1.5rem; margin-bottom: 1rem;
    transition: all 0.3s cubic-bezier(0.4,0,0.2,1);
    animation: fadeInUp 0.5s ease-out;
}
.custom-card:hover {
    border-color: rgba(124,58,237,0.4); transform: translateY(-2px);
    box-shadow: 0 8px 32px rgba(124,58,237,0.15);
}

.card-title {
    font-size: 0.75rem; font-weight: 600; text-transform: uppercase;
    letter-spacing: 0.1em; color: #A78BFA; margin-bottom: 0.5rem;
}
.card-value { font-size: 1.25rem; font-weight: 700; color: #E4E4E7; }
.card-caption { font-size: 0.75rem; color: #6B7280; margin-top: 0.25rem; }

.status-pill {
    display: inline-flex; align-items: center; gap: 0.4rem;
    padding: 0.35rem 0.85rem; border-radius: 999px; font-size: 0.8rem;
    font-weight: 600; animation: fadeIn 0.4s ease-out;
    transition: all 0.2s ease;
}
.status-pass {
    background: linear-gradient(135deg, rgba(34,197,94,0.15) 0%, rgba(34,197,94,0.05) 100%);
    color: #4ADE80; border: 1px solid rgba(74,222,128,0.3);
}
.status-fail {
    background: linear-gradient(135deg, rgba(239,68,68,0.15) 0%, rgba(239,68,68,0.05) 100%);
    color: #F87171; border: 1px solid rgba(248,113,113,0.3);
    animation: shake 0.4s ease-out, fadeIn 0.4s ease-out;
}
.status-warning {
    background: linear-gradient(135deg, rgba(245,158,11,0.15) 0%, rgba(245,158,11,0.05) 100%);
    color: #FBBF24; border: 1px solid rgba(251,191,36,0.3);
}
.status-pending {
    background: rgba(107,114,128,0.15); color: #9CA3AF;
    border: 1px solid rgba(156,163,175,0.2);
}
.status-running {
    background: linear-gradient(135deg, rgba(59,130,246,0.2) 0%, rgba(59,130,246,0.05) 100%);
    color: #60A5FA; border: 1px solid rgba(96,165,250,0.3);
    animation: pulse-blue 1.5s ease-in-out infinite;
}

.stButton > button {
    background: linear-gradient(135deg, #7C3AED 0%, #EC4899 100%) !important;
    color: white !important; border: none !important; border-radius: 12px !important;
    padding: 0.75rem 2rem !important; font-weight: 600 !important;
    font-size: 0.95rem !important;
    transition: all 0.3s cubic-bezier(0.4,0,0.2,1) !important;
    box-shadow: 0 4px 20px rgba(124,58,237,0.25) !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 32px rgba(124,58,237,0.4) !important;
}
.stDownloadButton > button {
    background: rgba(124,58,237,0.1) !important; color: #A78BFA !important;
    border: 1px solid rgba(124,58,237,0.3) !important; border-radius: 8px !important;
    padding: 0.4rem 1rem !important; font-size: 0.8rem !important;
    box-shadow: none !important;
}

.stTextArea textarea, .stTextInput input {
    background: rgba(19,19,26,0.8) !important;
    border: 1px solid rgba(124,58,237,0.2) !important;
    border-radius: 12px !important; color: #E4E4E7 !important;
    font-family: 'JetBrains Mono', monospace !important;
}
.stTextArea textarea:focus, .stTextInput input:focus {
    border-color: rgba(124,58,237,0.6) !important;
    box-shadow: 0 0 0 3px rgba(124,58,237,0.1) !important;
}

.streamlit-expanderHeader {
    background: rgba(19,19,26,0.5) !important;
    border: 1px solid rgba(124,58,237,0.15) !important;
    border-radius: 12px !important; padding: 0.75rem 1rem !important;
    font-weight: 600 !important;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 0.5rem; background: rgba(19,19,26,0.5); padding: 0.4rem;
    border-radius: 12px; border: 1px solid rgba(124,58,237,0.15);
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important; border-radius: 8px !important;
    padding: 0.5rem 1rem !important; color: #9CA3AF !important;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #7C3AED 0%, #EC4899 100%) !important;
    color: white !important;
}

.stepper {
    display: flex; justify-content: space-between; align-items: center;
    padding: 1.5rem; background: rgba(19,19,26,0.6);
    border: 1px solid rgba(124,58,237,0.15); border-radius: 16px;
    margin: 1.5rem 0;
}
.step {
    display: flex; flex-direction: column; align-items: center;
    flex: 1; position: relative;
}
.step:not(:last-child)::after {
    content: ''; position: absolute; top: 20px; left: 60%; right: -40%;
    height: 2px; background: rgba(124,58,237,0.15); z-index: 0;
}
.step.completed:not(:last-child)::after {
    background: linear-gradient(90deg, #4ADE80 0%, #22C55E 100%);
}
.step-circle {
    width: 40px; height: 40px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-weight: 700; font-size: 0.9rem;
    background: rgba(19,19,26,0.8); border: 2px solid rgba(124,58,237,0.2);
    color: #6B7280; z-index: 1; transition: all 0.4s ease;
}
.step.completed .step-circle {
    background: linear-gradient(135deg, #4ADE80 0%, #22C55E 100%);
    border-color: #22C55E; color: white; animation: pop 0.4s ease-out;
}
.step.active .step-circle {
    background: linear-gradient(135deg, #60A5FA 0%, #3B82F6 100%);
    border-color: #3B82F6; color: white;
    animation: pulse-ring 1.5s ease-in-out infinite;
}
.step.failed .step-circle {
    background: linear-gradient(135deg, #F87171 0%, #EF4444 100%);
    border-color: #EF4444; color: white; animation: shake 0.4s ease-out;
}
.step-label {
    margin-top: 0.6rem; font-size: 0.75rem; font-weight: 500;
    color: #9CA3AF; text-align: center;
}

@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes fadeInDown { from { opacity: 0; transform: translateY(-20px); } to { opacity: 1; transform: translateY(0); } }
@keyframes fadeInUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
@keyframes pulse-blue { 0%, 100% { box-shadow: 0 0 0 0 rgba(96,165,250,0.4); } 50% { box-shadow: 0 0 0 8px rgba(96,165,250,0); } }
@keyframes pulse-ring { 0%, 100% { box-shadow: 0 0 0 0 rgba(59,130,246,0.5); } 50% { box-shadow: 0 0 0 12px rgba(59,130,246,0); } }
@keyframes pop { 0% { transform: scale(0.8); } 50% { transform: scale(1.15); } 100% { transform: scale(1); } }
@keyframes shake { 0%, 100% { transform: translateX(0); } 25% { transform: translateX(-4px); } 75% { transform: translateX(4px); } }

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0A0A0F 0%, #13131A 100%);
    border-right: 1px solid rgba(124,58,237,0.1);
}

hr { border-color: rgba(124,58,237,0.15) !important; margin: 2rem 0 !important; }

.stAlert {
    border-radius: 12px !important;
    border: 1px solid rgba(124,58,237,0.2) !important;
    animation: fadeInUp 0.4s ease-out;
}

.stCodeBlock, pre {
    background: #0F0F14 !important;
    border: 1px solid rgba(124,58,237,0.15) !important;
    border-radius: 12px !important;
}

#MainMenu { visibility: hidden; }
footer { visibility: hidden; }

.attempt-header {
    display: flex; align-items: center; gap: 1rem;
    padding: 1rem 1.25rem;
    background: linear-gradient(135deg, rgba(124,58,237,0.08) 0%, rgba(19,19,26,0.6) 100%);
    border-radius: 12px; border: 1px solid rgba(124,58,237,0.2);
    margin-bottom: 1rem;
}
.attempt-number {
    display: flex; align-items: center; justify-content: center;
    width: 36px; height: 36px; border-radius: 10px;
    background: linear-gradient(135deg, #7C3AED 0%, #EC4899 100%);
    color: white; font-weight: 700; font-size: 0.9rem;
}
</style>
"""


def inject_css() -> None:
    import streamlit as st
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)