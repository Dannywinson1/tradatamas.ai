import time
import json
import streamlit as st
from datetime import datetime, timedelta

# ==============================================================================
# 1. VISUAL CONFIGURATION & BRANDING
# ==============================================================================
st.set_page_config(page_title="Tradata | Governance Layer", layout="wide", initial_sidebar_state="collapsed")

# CSS: Financial Terminal Aesthetic (Clean, Professional, Trust-Based)
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    .stApp { background-color: #F5F5F7; font-family: 'Inter', sans-serif; }
    
    /* Card Styling */
    .card {
        background-color: white; border-radius: 12px; padding: 20px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04); margin-bottom: 15px; border: 1px solid #E5E5EA;
    }
    
    /* Typography */
    h1, h2, h3 { color: #1D1D1F; font-weight: 600; letter-spacing: -0.5px; }
    .metric-label { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #86868B; font-weight: 600; }
    .metric-value { font-size: 26px; font-weight: 600; color: #1D1D1F; }
    .metric-sub { font-size: 13px; color: #86868B; }
    
    /* Risk Badges */
    .badge-risk-high { background-color: #FEF2F2; color: #DC2626; padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; border: 1px solid #FECACA; }
    .badge-risk-low { background-color: #F0FDF4; color: #16A34A; padding: 4px 8px; border-radius: 6px; font-size: 12px; font-weight: 600; border: 1px solid #DCFCE7; }
    
    /* Citation Tag (The "Glass Box" Feature) */
    .citation-tag {
        display: inline-flex; align-items: center;
        background-color: #E0F2FE; color: #0369A1; 
        padding: 2px 8px; border-radius: 4px; 
        font-size: 11px; font-weight: 500; font-family: 'Inter', sans-serif;
        border: 1px solid #BAE6FD; margin-left: 8px;
    }

    /* Math Box */
    .math-box {
        background-color: #FAFAFA; border: 1px solid #E4E4E7;
        padding: 15px; border-radius: 8px; font-family: 'Courier New', monospace;
        font-size: 13px; color: #3F3F46; margin-top: 10px;
    }
    
    /* DeepSeek Thinking Box */
    .thinking-box {
        background-color: #F8FAFC; border-left: 3px solid #6366F1;
        padding: 12px; margin-bottom: 15px; border-radius: 4px;
        font-family: 'Courier New', monospace; font-size: 12px; color: #475569;
        white-space: pre-wrap;
    }
    
    /* Decision Buttons Overrides */
    div[data-testid="stBaseButton-primary"] button {
        background-color: #16A34A !important;
        border-color: #16A34A !important;
    }
    div[data-testid="stBaseButton-secondary"] button {
        background-color: #FFF !important;
        border-color: #D1D5DB !important;
        color: #374151 !important;
    }
    </style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. MOCK DATA ("The Wizard of Oz" Engine)
# ==============================================================================

POLICY_PACKS = {
    "Agency_QM": {"max_dti": 43.0, "min_fico": 620, "reserves_months": 2},
    "Jumbo_Prime": {"max_dti": 38.0, "min_fico": 700, "reserves_months": 12},
    "Non_QM_BankStmt": {"max_dti": 50.0, "min_fico": 660, "reserves_months": 6}
}

MOCK_RESPONSES = {
    "LN-8832": {
        "thought_process": """<think>
1. **Analyze Input Data:**
   - Borrower: Sarah Jenkins
   - FICO: 720 (Source: Equifax.pdf Pg 1) -> PASS
   - Income: Calculated via 12mo Bank Stmt Avg -> $18,500/mo
   - Debts: Aggregated from Credit Report -> $8,510/mo
   - DTI Calculation: 8510 / 18500 = 46.0% (Policy Max: 50.0%) -> PASS
   - Reserves: $259,000 Liquid Assets / $18,500 = 14 Months -> STRONG PASS

2. **Evaluate Risk Factors:**
   - DTI (46%) is high.
   - Compensating Factor: Reserves (14mo) > Policy Req (6mo).

3. **Conclusion:**
   - Approve with conditions.
</think>""",
        "risk_reasoning": [
            "✅ **Credit Score:** 720 exceeds minimum of 660.",
            "⚠️ **DTI Capacity:** 46% is high but within the 50% hard cap.",
            "⚖️ **Compensating Factor:** 14 Months reserves (Req: 6) offsets DTI risk.",
            "✅ **Collateral:** LTV 75% is supported by Appraisal."
        ],
        "final_recommendation": "Approve with Conditions",
        "math_proof": {
            "income_breakdown": [
                ("Business Deposits (12mo)", "$222,000", "Chase_Stmts_2023.pdf • Pg 1-12"),
                ("Expense Factor (50%)", "($111,000)", "Policy Guidelines Sec 4.2"),
                ("Qualifying Monthly Income", "$18,500", "Calculation")
            ],
            "debt_breakdown": [
                ("Mortgage Payment (PITIA)", "$6,200", "Subject Property"),
                ("Auto Loan (BMW Fin)", "$1,150", "Credit_Report.pdf • Pg 3"),
                ("Student Loans", "$450", "Credit_Report.pdf • Pg 4"),
                ("Credit Cards (Min)", "$710", "Credit_Report.pdf • Pg 4"),
                ("Total Monthly Liability", "$8,510", "Summation")
            ],
            "dti_formula": "($8,510 ÷ $18,500) × 100 = 46.00%"
        }
    },
    "LN-9941": {
        "thought_process": """<think>
1. **Analyze Input Data:**
   - Borrower: David Chen
   - FICO: 780 -> PASS
   - Income: W2 Verified -> $22,000/mo
   - Debts: $7,040/mo
   - DTI: 32.0% -> PASS
   - Reserves: 24 Months -> STRONG PASS

2. **Conclusion:**
   - Clean file.
</think>""",
        "risk_reasoning": [
            "✅ **Strong Credit:** FICO 780.",
            "✅ **Low DTI:** 32% is well under the 38% limit.",
            "✅ **Asset Rich:** 24 Months reserves."
        ],
        "final_recommendation": "Clear to Close",
        "math_proof": {
            "income_breakdown": [
                ("Base Salary", "$20,000", "W2_2023.pdf • Pg 1"),
                ("Bonus (2yr Avg)", "$2,000", "Year_End_Paystub.pdf • Pg 1"),
                ("Qualifying Monthly Income", "$22,000", "Calculation")
            ],
            "debt_breakdown": [
                ("Mortgage Payment", "$5,500", "Subject Property"),
                ("Revolving Debt", "$1,540", "Credit_Report.pdf • Pg 2"),
                ("Total Monthly Liability", "$7,040", "Summation")
            ],
            "dti_formula": "($7,040 ÷ $22,000) × 100 = 32.00%"
        }
    }
}

# ==============================================================================
# 3. FRONTEND UI
# ==============================================================================

if 'current_view' not in st.session_state: st.session_state['current_view'] = 'inbox'
if 'selected_loan' not in st.session_state: st.session_state['selected_loan'] = None
if 'show_memo' not in st.session_state: st.session_state['show_memo'] = False

def render_inbox():
    st.title("Loan Inbox (YC Demo)")
    st.caption("Tradata AI • Governance Layer for Complex Lending")
    
    data = [
        {"ID": "LN-8832", "Borrower": "Sarah Jenkins", "Type": "Non_QM_BankStmt", "RiskScore": 85, "Risk": "High", "TimeInQueue": "12m"},
        {"ID": "LN-9941", "Borrower": "David Chen", "Type": "Jumbo_Prime", "RiskScore": 15, "Risk": "Low", "TimeInQueue": "4m"},
    ]
    
    col_h1, col_h2, col_h3, col_h4 = st.columns([1, 2, 2, 1])
    col_h1.markdown("**ID**")
    col_h2.markdown("**Borrower**")
    col_h3.markdown("**AI Risk Assessment**")
    st.divider()

    for loan in data:
        c1, c2, c3, c4 = st.columns([1, 2, 2, 1])
        c1.markdown(f"**{loan['ID']}**")
        c2.markdown(f"**{loan['Borrower']}**")
        
        if loan['Risk'] == "High":
            c3.markdown(f"<span class='badge-risk-high'>⚠️ High Risk</span>", unsafe_allow_html=True)
        else:
            c3.markdown(f"<span class='badge-risk-low'>🟢 Low Risk</span>", unsafe_allow_html=True)
            
        # Check if already decided
        status_key = f"decision_{loan['ID']}"
        if status_key in st.session_state:
            decision = st.session_state[status_key]
            if decision == "Approved":
                c4.markdown("✅ Approved")
            else:
                c4.markdown("🚫 Declined")
        else:
            if c4.button("Review", key=loan['ID']):
                st.session_state['selected_loan'] = loan
                st.session_state['current_view'] = 'workspace'
                st.session_state['show_memo'] = False
                st.rerun()
        st.markdown("---")

def render_workspace():
    loan = st.session_state['selected_loan']
    
    if st.button("← Back to Inbox"):
        st.session_state['current_view'] = 'inbox'
        st.rerun()

    st.title(f"{loan['Borrower']} - {loan['ID']}")
    
    # 1. SETUP DATA
    if loan['ID'] == "LN-8832":
        initial_state = {
            "loan_id": "LN-8832", "policy_type": "Non_QM_BankStmt",
            "capacity_data": {"dti": 46.0, "income": 18500},
            "capital_data": {"reserves_months": 14, "assets": 250000}
        }
    else:
        initial_state = {
            "loan_id": "LN-9941", "policy_type": "Jumbo_Prime",
            "capacity_data": {"dti": 32.0, "income": 22000},
            "capital_data": {"reserves_months": 24, "assets": 800000}
        }
    
    policy_pack = POLICY_PACKS[initial_state['policy_type']]
    
    # 2. RETRIEVE MOCK RESULT
    if 'has_run_ai' not in st.session_state:
        with st.spinner("🤖 Tradata AI is verifying math and citing sources..."):
            time.sleep(1.0) 
            st.session_state['has_run_ai'] = True

    result = MOCK_RESPONSES[loan['ID']]
    clean_thought = result['thought_process'].replace("<think>", "").replace("</think>", "").strip()
    math_proof = result['math_proof']

    # 3. LAYOUT
    col_left, col_right = st.columns([1.6, 1])

    with col_left:
        # TABS for Explainability
        tab_logic, tab_math = st.tabs(["🧠 Logic Trace", "🧮 Math & Sources"])
        
        with tab_logic:
            with st.expander("View AI Reasoning (Glass Box)", expanded=True):
                st.markdown(f"""<div class="thinking-box">{clean_thought}</div>""", unsafe_allow_html=True)
            
            with st.container(border=True):
                st.caption("AI RECOMMENDATION")
                st.markdown(f"### {result['final_recommendation']}")
                st.divider()
                for reason in result['risk_reasoning']:
                    st.markdown(reason)

        with tab_math:
            st.markdown("### DTI Calculation Proof")
            st.caption("Auditable math logic with direct source citations.")
            
            # Math Box
            st.markdown(f"""
            <div class="math-box">
                <strong>DTI FORMULA:</strong><br>
                (Total Monthly Debt ÷ Gross Monthly Income) × 100<br><br>
                <strong>{math_proof['dti_formula']}</strong>
            </div>
            """, unsafe_allow_html=True)
            
            st.write("")
            c_inc, c_debt = st.columns(2)
            
            with c_inc:
                st.markdown("**Income Breakdown**")
                for item in math_proof['income_breakdown']:
                    st.markdown(f"""
                    <div style="margin-bottom: 8px; border-bottom: 1px solid #eee; padding-bottom: 4px;">
                        <div style="font-weight: 500; font-size: 14px;">{item[0]}</div>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-weight: 600;">{item[1]}</span>
                            <span class="citation-tag">📄 {item[2]}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            
            with c_debt:
                st.markdown("**Liability Breakdown**")
                for item in math_proof['debt_breakdown']:
                    st.markdown(f"""
                    <div style="margin-bottom: 8px; border-bottom: 1px solid #eee; padding-bottom: 4px;">
                        <div style="font-weight: 500; font-size: 14px;">{item[0]}</div>
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-weight: 600;">{item[1]}</span>
                            <span class="citation-tag">📄 {item[2]}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

    with col_right:
        st.subheader("Key Evidence")
        
        # DTI Card
        dti = initial_state['capacity_data']['dti']
        dti_color = "#DC2626" if dti > policy_pack['max_dti'] else "#16A34A"
        st.markdown(f"""
        <div class="card">
            <div class="metric-label">Capacity (DTI)</div>
            <div class="metric-value" style="color: {dti_color}">{dti}%</div>
            <div class="metric-sub">Limit: {policy_pack['max_dti']}%</div>
            <div style="margin-top: 8px; font-size: 11px; color: #666;">
                Verified via <strong>Bank Stmts (12mo)</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Reserves Card
        res = initial_state['capital_data']['reserves_months']
        st.markdown(f"""
        <div class="card">
            <div class="metric-label">Reserves</div>
            <div class="metric-value" style="color: #16A34A">{res} Mos</div>
            <div class="metric-sub">Required: {policy_pack['reserves_months']} Mos</div>
             <div style="margin-top: 8px; font-size: 11px; color: #666;">
                Verified via <strong>Schwab Portfolio</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # GOVERNANCE ACTION LAYER
        st.markdown("### Governance Decision")
        
        status_key = f"decision_{loan['ID']}"
        
        # If decision made, show state
        if status_key in st.session_state:
            decision = st.session_state[status_key]
            if decision == "Approved":
                st.success("✅ Loan Approved by Underwriter")
            else:
                st.error("🚫 Loan Declined by Underwriter")
                
            if st.button("Re-open Case", use_container_width=True):
                del st.session_state[status_key]
                st.rerun()

            # Show Final Memo AFTER Decision
            st.markdown("### Final Audit Package")
            if st.button("📄 Generate Audit Memo", use_container_width=True):
                st.session_state['show_memo'] = True
            
        # If no decision, show buttons
        else:
            c_app, c_dec = st.columns(2)
            with c_app:
                if st.button("✅ Approve", use_container_width=True, type="primary"):
                    st.session_state[status_key] = "Approved"
                    st.rerun()
            with c_dec:
                if st.button("🚫 Decline", use_container_width=True):
                    st.session_state[status_key] = "Declined"
                    st.rerun()
            
            st.info("Human review required to generate final audit memo.")

        # MEMO DISPLAY
        if st.session_state['show_memo']:
            decision_val = st.session_state.get(status_key, "PENDING REVIEW")
            memo_text = f"""TO: Credit Committee / Secondary Market Investor
FROM: Tradata Governance System
DATE: {datetime.now().strftime('%Y-%m-%d')}
RE: {loan['Borrower']} (Loan #{loan['ID']})

FINAL DECISION: {decision_val.upper()}

1. EXECUTIVE SUMMARY
The AI Agent recommended "{result['final_recommendation']}". The human underwriter has {decision_val.lower()} this recommendation.

2. MATH & LOGIC PROOF
- Qualifying Income: ${initial_state['capacity_data']['income']:,} (Source: {math_proof['income_breakdown'][0][2]})
- Total Liabilities: ${math_proof['debt_breakdown'][2][1]} (Source: Credit Report)
- Calculated DTI: {initial_state['capacity_data']['dti']}%

3. SOURCE VERIFICATION
All data points have been cross-referenced with source documents. See 'Math & Sources' tab for page-level citations.

4. RISK RATIONALE
{chr(10).join(['- '+r for r in result['risk_reasoning']])}
"""
            st.text_area("Audit Narrative (Auto-Drafted)", value=memo_text, height=350)

# Router
if st.session_state['current_view'] == 'inbox':
    render_inbox()
else:
    render_workspace()