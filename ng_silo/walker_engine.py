import streamlit as st
import os, json
import pandas as pd
from datetime import datetime, timedelta

# --- 1. SYSTEM CONFIG ---
st.set_page_config(page_title="VECTOR OMNI v5.8", page_icon="🛡️", layout="wide")

VAULT_FILE = "vault_data.json"
FINANCE_FILE = "finance_config.json"
BILL_LOG_FILE = "bill_log.json"
MISSION_FILE = "mission_stash.json"
HISTORY_FILE = "cycle_history.json"

def load_data(f, d):
    return json.load(open(f, 'r')) if os.path.exists(f) else d

def save_data(f, d):
    with open(f, 'w') as file: json.dump(d, file, indent=4)

# --- 2. DYNAMIC CSS ---
st.markdown("""
    <style>
    [data-testid="stMetric"] {background-color: rgba(255,255,255,0.05);padding:15px !important;border-radius:12px !important;border:2px solid #3b82f6 !important;}
    [data-testid="stMetricLabel"] {font-weight:700 !important;}[data-testid="stMetricValue"] {font-weight:800 !important;}
    .status-paid {color:#10b981;font-weight:bold;background:rgba(16,185,129,0.1);padding:2px 8px;border-radius:5px;}
    .status-pending {color:#ef4444;font-weight:bold;background:rgba(239,68,68,0.1);padding:2px 8px;border-radius:5px;}
    .exp-red {color: #ff4b4b; font-weight: bold;}
    .exp-yellow {color: #ffd700; font-weight: bold;}
    .exp-green {color: #00ff00; font-weight: bold;}
    .utility-card {background: rgba(255,255,255,0.03); padding: 10px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.1); text-align: center;}
    </style>
    """, unsafe_allow_html=True)

# --- 3. SECURITY GATE ---
if 'auth' not in st.session_state: st.session_state.auth = False
if not st.session_state.auth:
    st.title("🛡️ VECTOR SECURITY GATE")
    col1, _ = st.columns([1,1])
    with col1:
        ident = st.text_input("USER IDENT")
        key = st.text_input("SEC KEY", type="password")
        if st.button("AUTHENTICATE"):
            if ident.lower() == "vector" and key == "Vector_01":
                st.session_state.auth = True; st.rerun()
            else: st.error("ACCESS DENIED")
    st.stop()

# --- 4. DATA LOAD ---
vault = load_data(VAULT_FILE, [])
# Added 'mission_preset' to the finance config
finances = load_data(FINANCE_FILE, {"salary":3800.0,"ttec":450.0,"wasa":180.0,"bmobile":299.0,"internet":350.0,"total_historical_spent":0.0, "mission_preset": 636.36})
bill_log = load_data(BILL_LOG_FILE, {})
m_stash = load_data(MISSION_FILE, {"total_saved":0.0,"this_month_committed":False})

# --- 5. CALCULATIONS ---
actual_payments = sum(bill_log.values())
planned_bills = finances['ttec']+finances['wasa']+finances['bmobile']+finances['internet']
bill_variance = actual_payments - planned_bills

# MISSION CALCULATION: Now uses the preset from finances
mission_val = finances.get('mission_preset', 636.36) 
mission_expense = mission_val if m_stash['this_month_committed'] else 0.0
total_out = planned_bills + finances['total_historical_spent'] + bill_variance + mission_expense
surplus = finances['salary'] - total_out

# Helper for Expiry Logic
def get_expiry_color(date_str, category=""):
    exp_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    today = datetime.now().date()
    days_left = (exp_date - today).days
    if category == "SPICES":
        if days_left <= 14: return "exp-red"
        return "exp-green"
    if days_left <= 30: return "exp-red"
    elif days_left <= 150: return "exp-yellow"
    return "exp-green"

# --- 6. SIDEBAR ---
with st.sidebar:
    st.title("🛡️ OMNI_SIDE_BAR")
    
    if st.button("🖨️ PRINT INVENTORY"):
        st.write("### ON-HAND INVENTORY")
        df = pd.DataFrame(vault)
        if not df.empty:
            st.dataframe(df[['name', 'category', 'qty', 'expiry']], hide_index=True)
        else:
            st.write("Vault is empty.")
    
    with st.expander("⚙️ MONTHLY CONFIG"):
        finances['salary']=st.number_input("Salary",value=finances['salary'])
        finances['mission_preset']=st.number_input("Mission Preset",value=finances.get('mission_preset', 636.36))
        finances['ttec']=st.number_input("T&TEC",value=finances['ttec'])
        finances['wasa']=st.number_input("WASA",value=finances['wasa'])
        finances['bmobile']=st.number_input("BMobile",value=finances['bmobile'])
        finances['internet']=st.number_input("Internet",value=finances['internet'])
        if st.button("SAVE"): save_data(FINANCE_FILE,finances);st.rerun()

    if st.button("🔄 NEW MONTH"):
        history = load_data(HISTORY_FILE,[])
        history.append({"month":datetime.now().strftime("%B %Y"),"spent":finances['total_historical_spent'],"bills":bill_log.copy(),"mission":m_stash['total_saved']})
        save_data(HISTORY_FILE,history); m_stash['this_month_committed']=False; finances['total_historical_spent']=0.0
        save_data(FINANCE_FILE,finances); save_data(BILL_LOG_FILE,{}); save_data(MISSION_FILE,m_stash); st.rerun()

    if st.button("🚪 LOGOUT"): st.session_state.auth=False; st.rerun()

# --- 7. DASHBOARD ---
st.title("🛡️ VECTOR COMMAND CENTER")
c1,c2,c3=st.columns(3)
c1.metric("SURPLUS",f"${surplus:,.2f}")
c2.metric("MISSION",f"${m_stash['total_saved']:,.2f}")
c3.metric("SPENT",f"${finances['total_historical_spent']:,.2f}")
st.progress(min(total_out/finances['salary'],1.0))

col1,col2=st.columns(2)
col1.metric("Planned",f"${planned_bills:,.0f}")
col2.metric("Actual",f"${actual_payments:,.0f}",f"${bill_variance:,.0f}")

# --- 8. TABS ---
t1,t2,t3=st.tabs(["📦 Vault","➕ Log","🧾 Bills"])

with t1:
    for i,item in enumerate(vault):
        color_class = get_expiry_color(item['expiry'], item.get('category', ""))
        with st.expander(f"{item['name']} | QTY: {item['qty']}"):
            st.markdown(f"**Category:** {item['category']}")
            st.markdown(f"**Price:** ${item['price']}")
            st.markdown(f"**Expiry:** <span class='{color_class}'>{item['expiry']}</span>", unsafe_allow_html=True)
            if st.button("CONSUME",key=f"c_{i}"):
                if vault[i]['qty']>1:vault[i]['qty']-=1
                else:vault.pop(i)
                save_data(VAULT_FILE,vault);st.rerun()

with t2:
    with st.form("add",clear_on_submit=True):
        name=st.text_input("Item")
        cat=st.selectbox("Cat",["VEGES","LAUNDRY","SOFT DRINKS","DRY GOODS","MEATS","SPICES","MISC","BAKERY"])
        price=st.number_input("Price",min_value=0.0);qty=st.number_input("Qty",min_value=1);exp=st.date_input("Expiry")
        if st.form_submit_button("LOCK"):
            vault.append({"name":name.upper(),"category":cat,"price":price,"qty":qty,"expiry":str(exp)})
            finances['total_historical_spent']+=(price*qty)
            save_data(VAULT_FILE,vault);save_data(FINANCE_FILE,finances);st.rerun()

with t3:
    # MISSION SECTION (Preset applied here)
    if not m_stash['this_month_committed']:
        st.warning(f"🚀 Mission: ${mission_val:,.2f}")
        st.button("EXECUTE MISSION TRANSFER",on_click=lambda:m_stash.update({"total_saved":m_stash['total_saved']+mission_val,"this_month_committed":True}) or save_data(MISSION_FILE,m_stash) or st.rerun())
    else: 
        st.success(f"✅ Mission: ${mission_val:,.2f}")

    st.divider()
    
    # SIDE-BY-SIDE UTILITIES
    util_cols = st.columns(4)
    utils = ["ttec","wasa","bmobile","internet"]
    
    for idx, b in enumerate(utils):
        with util_cols[idx]:
            paid = bill_log.get(b, 0)
            diff = paid - finances[b]
            icon = "✅" if paid > 0 else "❌"
            cls = "status-paid" if paid > 0 else "status-pending"
            status_text = 'PAID' if paid > 0 else 'PENDING'
            
            # Formatted Card HTML
            var_html = f"<br><span style='font-size:0.8em; color:{'#10b981' if diff>=0 else '#ef4444'}'>Var: ${diff:,.2f}</span>" if paid > 0 else ""
            
            st.markdown(f"""
                <div class="utility-card">
                    <div style="font-size:0.9em; font-weight:bold;">{b.upper()} {icon}</div>
                    <div class="{cls}" style="font-size:0.7em; margin:5px 0;">{status_text}</div>
                    <div style="font-size:1.1em;">${paid:,.2f}</div>
                    {var_html}
                </div>
            """, unsafe_allow_html=True)

    st.divider()
    # SETTLEMENT CONTROLS
    col1,col2,col3=st.columns([2,2,1])
    b_select= col1.selectbox("Bill",["ttec","wasa","bmobile","internet"])
    amt=col2.number_input("Paid Amount",min_value=0.0)
    if col3.button("SETTLE"): 
        bill_log[b_select]=amt
        save_data(BILL_LOG_FILE,bill_log)
        st.rerun()

