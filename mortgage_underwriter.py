import time
from datetime import datetime, timedelta
from typing import TypedDict, Annotated, List, Dict
import operator
from langgraph.graph import StateGraph, END
import streamlit as st

# ==============================================================================
# 1. VISUAL DESIGN SYSTEM
# ==============================================================================
st.set_page_config(page_title="Tradata", layout="wide", initial_sidebar_state="collapsed")

# Custom CSS for Minimalist, Clean UI & Professional Buttons
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    
    .stApp {
        background-color: #F5F5F7;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .card {
        background-color: white;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        margin-bottom: 15px;
        border: 1px solid #E5E5EA;
    }
    
    h1, h2, h3 { color: #1D1D1F; font-weight: 600; letter-spacing: -0.5px; }
    p, div { color: #424245; font-weight: 400; }
    
    .metric-label { 
        font-size: 11px; text-transform: uppercase; letter-spacing: 1px; 
        color: #86868B; margin-bottom: 6px; font-weight: 600;
    }
    .metric-value { 
        font-size: 26px; font-weight: 600; color: #1D1D1F; margin-bottom: 4px;
    }
    .metric-sub { font-size: 13px; color: #86868B; }
    
    .source-tag {
        display: inline-block;
        background-color: #E3F2FD;
        color: #1565C0;
        padding: 3px 8px;
        border-radius: 4px;
        font-size: 10px;
        font-weight: 600;
        margin-top: 8px;
        border: 1px solid #BBDEFB;
    }
    
    .badge-risk-high { background-color: #FEF2F2; color: #DC2626; padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; border: 1px solid #FECACA; }
    .badge-risk-low { background-color: #F0FDF4; color: #16A34A; padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; border: 1px solid #DCFCE7; }
    
    /* --- BUTTON OVERRIDES --- */
    button[kind="primary"] {
        background-color: #16A34A !important;
        border-color: #16A34A !important;
        color: white !important;
    }
    div[data-testid="stBaseButton-primary"] button {
        background-color: #16A34A !important;
        border-color: #16A34A !important;
    }
    div[data-testid="stBaseButton-primary"] button p,
    div[data-testid="stBaseButton-primary"] button div {
        color: #FFFFFF !important;
        font-weight: 700 !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }
    div[data-testid="stBaseButton-primary"] button:hover {
        background-color: #15803d !important;
        border-color: #15803d !important;
        box-shadow: 0 4px 10px rgba(22, 163, 74, 0.3);
    }
    div[data-testid="stBaseButton-secondary"] button {
        background-color: #FFFBEB !important;
        color: #B45309 !important;
        border: 1px solid #FCD34D !important;
    }
    div[data-testid="stBaseButton-secondary"] button p {
        color: #B45309 !important;
        -webkit-text-fill-color: #B45309 !important;
    }
    </style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. INFRASTRUCTURE & LOGIC
# ==============================================================================
POLICY_PACKS = {
    "Agency_QM": {"max_dti": 43.0, "min_fico": 620, "reserves_months": 2},
    "Jumbo_Prime": {"max_dti": 38.0, "min_fico": 700, "reserves_months": 12},
    "Non_QM_BankStmt": {"max_dti": 50.0, "min_fico": 660, "reserves_months": 6}
}

class AgentState(TypedDict):
    loan_id: str
    policy_type: str
    credit_data: Dict
    capacity_data: Dict
    capital_data: Dict
    collateral_data: Dict
    risk_reasoning: List[str]
    audit_log: Annotated[List[str], operator.add]
    final_recommendation: str

def get_timestamp(offset_seconds=0):
    t = datetime.now() - timedelta(minutes=2) + timedelta(seconds=offset_seconds)
    return t.strftime("%H:%M:%S")

def risk_reasoning_agent(state: AgentState):
    policy = POLICY_PACKS[state['policy_type']]
    ts = get_timestamp(4)
    dti = state['capacity_data']['dti']
    reserves = state['capital_data']['reserves_months']
    reasons = []
    recommendation = "Review"

    if dti > policy['max_dti']:
        reasons.append(f"❌ **DTI Variance:** {dti}% > Limit {policy['max_dti']}%")
    else:
        reasons.append(f"✅ **DTI Check:** {dti}% ≤ Limit {policy['max_dti']}%")

    if reserves >= policy['reserves_months']:
        reasons.append(f"✅ **Reserves:** {reserves} mos > Required {policy['reserves_months']} mos")
        if dti > policy['max_dti']:
             reasons.append("⚖️ **Compensating Factor:** Excess reserves offset DTI risk.")
             recommendation = "Approve with Conditions"
    else:
        reasons.append(f"❌ **Reserves:** Insufficient.")

    if recommendation == "Review" and dti <= policy['max_dti']:
        recommendation = "Clear to Close"

    return {
        "risk_reasoning": reasons, 
        "final_recommendation": recommendation,
        "audit_log": [f"⏱️ {ts} | 🧠 Risk Engine: Evaluated 4 C's against {state['policy_type']} matrix."]
    }

# Mocking other agents for graph consistency
def extraction_agent(state): return {"audit_log": [f"⏱️ {get_timestamp(0)} | 📥 Ingestion: Extracted data points."]}
def normalization_agent(state): return {"audit_log": [f"⏱️ {get_timestamp(2)} | 🔄 Normalization: Mapped to schema."]}
def explanation_agent(state): return {"audit_log": [f"⏱️ {get_timestamp(6)} | 🛡️ Governance: Logged decision."]}

def build_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("extract", extraction_agent)
    workflow.add_node("normalize", normalization_agent)
    workflow.add_node("reason", risk_reasoning_agent)
    workflow.add_node("explain", explanation_agent)
    workflow.set_entry_point("extract")
    workflow.add_edge("extract", "normalize")
    workflow.add_edge("normalize", "reason")
    workflow.add_edge("reason", "explain")
    workflow.add_edge("explain", END)
    return workflow.compile()

app_graph = build_graph()

# ==============================================================================
# 3. UI LOGIC
# ==============================================================================

def init_state():
    if 'current_view' not in st.session_state:
        st.session_state['current_view'] = 'inbox'
    if 'selected_loan' not in st.session_state:
        st.session_state['selected_loan'] = None
    # NEW: State to track if memo should be shown
    if 'show_memo' not in st.session_state:
        st.session_state['show_memo'] = False

def render_inbox():
    st.title("Loan Inbox")
    st.caption("Sorted by Risk Priority. AI Agents monitor the queue 24/7.")
    
    data = [
        {"ID": "LN-8832", "Borrower": "Sarah Jenkins", "Type": "Non_QM_BankStmt", "RiskScore": 85, "Risk": "High", "TimeInQueue": "12m"},
        {"ID": "LN-9941", "Borrower": "David Chen", "Type": "Jumbo_Prime", "RiskScore": 15, "Risk": "Low", "TimeInQueue": "4m"},
        {"ID": "LN-7721", "Borrower": "Marcus O'Reilly", "Type": "Agency_QM", "RiskScore": 92, "Risk": "Critical", "TimeInQueue": "2m"},
    ]
    
    c1, c2, c3, c4, c5 = st.columns([1, 2, 1.5, 1.5, 1])
    c1.markdown("**Loan ID**")
    c2.markdown("**Borrower**")
    c3.markdown("**Risk Assessment**")
    c4.markdown("**Time in Queue**")
    st.divider()

    for loan in data:
        col1, col2, col3, col4, col5 = st.columns([1, 2, 1.5, 1.5, 1])
        with col1: st.markdown(f"**{loan['ID']}**")
        with col2:
            st.markdown(f"**{loan['Borrower']}**")
            st.caption(loan['Type'].replace("_", " "))
        with col3:
            if loan['Risk'] == "High":
                st.markdown(f"<span class='badge-risk-high'>⚠️ Risk Score: {loan['RiskScore']}</span>", unsafe_allow_html=True)
            elif loan['Risk'] == "Low":
                st.markdown(f"<span class='badge-risk-low'>🟢 Risk Score: {loan['RiskScore']}</span>", unsafe_allow_html=True)
            else:
                st.markdown(f"<span class='badge-risk-high'>🔴 Risk Score: {loan['RiskScore']}</span>", unsafe_allow_html=True)
        with col4: st.markdown(f"⏱️ {loan['TimeInQueue']}")
        with col5:
            if st.button("Review", key=f"btn_{loan['ID']}"):
                st.session_state['selected_loan'] = loan
                st.session_state['current_view'] = 'workspace'
                st.rerun()
        st.markdown("---")

def render_workspace():
    loan = st.session_state['selected_loan']
    if st.button("← Back to Inbox"):
        st.session_state['current_view'] = 'inbox'
        st.session_state['show_memo'] = False # Reset memo when leaving
        st.rerun()

    st.title(f"{loan['Borrower']} - {loan['ID']}")
    
    # Run Simulation
    if loan['ID'] == "LN-8832": 
        initial_state = {
            "loan_id": loan['ID'], "policy_type": "Non_QM_BankStmt",
            "credit_data": {"fico": 720},
            "capacity_data": {"dti": 46.0, "income": 18500},
            "capital_data": {"reserves_months": 14, "assets": 250000},
            "collateral_data": {"ltv": 75}
        }
    else:
        initial_state = {
            "loan_id": loan['ID'], "policy_type": "Jumbo_Prime",
            "credit_data": {"fico": 780},
            "capacity_data": {"dti": 32.0, "income": 22000},
            "capital_data": {"reserves_months": 24, "assets": 800000},
            "collateral_data": {"ltv": 60}
        }
    
    result = app_graph.invoke(initial_state)
    policy_pack = POLICY_PACKS[initial_state['policy_type']]

    col_left, col_center, col_right = st.columns([1.1, 2, 1])

    # --- LEFT: EXPLAINABILITY ---
    with col_left:
        st.subheader("Logic Trace")
        with st.container(border=True):
            st.caption("AI RECOMMENDATION")
            st.markdown(f"### {result['final_recommendation']}")
            
            if "Approve" in result['final_recommendation'] or "Clear" in result['final_recommendation']:
                st.progress(0.95, text="Confidence Score: 95%")
            else:
                st.progress(0.40, text="Confidence Score: 40%")
            
            st.markdown("#### Calculation Proof")
            for reason in result['risk_reasoning']:
                st.markdown(reason)
            
            st.divider()
            st.caption("POLICY REFERENCE")
            st.info(f"Applying **{loan['Type']} v4.2** ruleset. DTI exception triggered by Compensating Factors (Section 4.1.B).")

    # --- CENTER: 4 C's ---
    with col_center:
        st.subheader("Source Evidence")
        
        def card_html(label, value, sub, source_doc):
            return f"""
            <div class="card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
                <div class="metric-sub">{sub}</div>
                <div class="source-tag">📄 Source: {source_doc}</div>
            </div>
            """

        c1, c2 = st.columns(2)
        c3, c4 = st.columns(2)
        
        with c1: 
            dti = initial_state['capacity_data']['dti']
            limit = policy_pack['max_dti']
            color = "#DC2626" if dti > limit else "#16A34A"
            st.markdown(card_html("Capacity (DTI)", f"<span style='color:{color}'>{dti}%</span>", f"Income: ${initial_state['capacity_data']['income']:,}/mo", "Chase Bank Stmts (Pgs 1-12)"), unsafe_allow_html=True)
            
        with c2:
            res = initial_state['capital_data']['reserves_months']
            color = "#16A34A" if res >= policy_pack['reserves_months'] else "#DC2626"
            st.markdown(card_html("Capital (Reserves)", f"<span style='color:{color}'>{res} Mos</span>", f"Liquid Assets: ${initial_state['capital_data']['assets']:,}", "Schwab Portfolio #8821"), unsafe_allow_html=True)

        with c3:
            st.markdown(card_html("Credit (FICO)", f"{initial_state['credit_data']['fico']}", "0 Late Payments (Last 12mo)", "Equifax Report (01/24/2024)"), unsafe_allow_html=True)
            
        with c4:
            st.markdown(card_html("Collateral (LTV)", f"{initial_state['collateral_data']['ltv']}%", "Appraisal: Supported", "ClearCapital AVM #9921"), unsafe_allow_html=True)

    # --- RIGHT: GOVERNANCE & MEMO GENERATION ---
    with col_right:
        st.subheader("Governance")
        
        with st.container(border=True):
            st.markdown("**Audit Log**")
            with st.container(height=200):
                for log in result['audit_log']:
                    st.text(log)
            
            st.divider()
            
            # --- MEMO GENERATION LOGIC ---
            if st.button("📄 Draft Decision Memo", use_container_width=True):
                st.session_state['show_memo'] = True # Toggle the flag
            
            # If the flag is True, show the memo
            if st.session_state['show_memo']:
                # Hardcoded template populated with dynamic variables
                memo_text = f"""
TO: Credit Committee
FROM: Senior Underwriting Agent
DATE: {datetime.now().strftime('%Y-%m-%d')}
RE: Approval of Loan {loan['ID']} ({loan['Borrower']})

DECISION: {result['final_recommendation'].upper()}

RATIONALE:
1. Income verified via 12-mo Chase Bank Statements at ${initial_state['capacity_data']['income']:,}/mo.
2. DTI of {initial_state['capacity_data']['dti']}% exceeds standard guide of {policy_pack['max_dti']}%, BUT...
3. Compensating Factors present: Borrower holds {initial_state['capital_data']['reserves_months']} months of verified liquid reserves (Req: {policy_pack['reserves_months']} mos).
4. Credit and Collateral meet all major policy requirements.

This loan meets the requirements for the Non-QM Exception Policy 4.1.B.
"""
                st.text_area("AI Drafted Narrative (Editable)", value=memo_text.strip(), height=300)

            st.write("") 
            
            btn_col1, btn_col2 = st.columns(2)
            with btn_col1:
                st.button("✅ Approve", use_container_width=True, type="primary")
            with btn_col2:
                st.button("⚠️ Condition", use_container_width=True, type="secondary")

init_state()

if st.session_state['current_view'] == 'inbox':
    render_inbox()
elif st.session_state['current_view'] == 'workspace':
    render_workspace()