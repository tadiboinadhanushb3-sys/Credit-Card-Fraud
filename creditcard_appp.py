    import streamlit as st
import pandas as pd
import numpy as np
import base64
import os
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix, roc_curve
from imblearn.over_sampling import SMOTE
import shap
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from twilio.rest import Client
from dotenv import load_dotenv
from datetime import datetime
import time

# Load environment variables
load_dotenv()

# ---------------- NOTIFICATION SYSTEM ----------------
def send_email_alert(alert_time, amount, probability):
    sender_email = os.getenv("SENDER_EMAIL")
    sender_password = os.getenv("SENDER_PASSWORD")
    receiver_email = os.getenv("RECEIVER_EMAIL")
    
    if not sender_email or not sender_password or not receiver_email:
        return
        
    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = receiver_email
        msg['Subject'] = "🚨 URGENT: Fraudulent Transaction Detected"
        
        body = f"""Alert: Fraudulent transaction detected!

Transaction Details:
- Time: {alert_time}
- Amount: ${amount:.2f}
- Fraud Probability: {probability*100:.2f}%

Please verify immediately."""
        
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()
    except Exception as e:
        print(f"Failed to send email: {e}")

def send_sms_alert(alert_time, amount):
    twilio_sid = os.getenv("TWILIO_ACCOUNT_SID")
    twilio_token = os.getenv("TWILIO_AUTH_TOKEN")
    twilio_from = os.getenv("TWILIO_FROM_PHONE")
    twilio_to = os.getenv("TWILIO_TO_PHONE")
    
    if not twilio_sid or not twilio_token or not twilio_from or not twilio_to:
        return
        
    try:
        client = Client(twilio_sid, twilio_token)
        client.messages.create(
            body=f"🚨 Alert: Fraud transaction detected (${amount:.2f} at {alert_time}). Please verify immediately.",
            from_=twilio_from,
            to=twilio_to
        )
    except Exception as e:
        print(f"Failed to send SMS: {e}")

# ---------------- Page Config ----------------
st.set_page_config(page_title="Fraud Detection Dashboard", layout="wide")

# ---------------- SESSION STATE INIT ----------------
if 'live_processed_count' not in st.session_state:
    st.session_state.live_processed_count = 0
if 'live_fraud_count' not in st.session_state:
    st.session_state.live_fraud_count = 0
if 'last_fraud_time' not in st.session_state:
    st.session_state.last_fraud_time = "None"
if 'live_feed_history' not in st.session_state:
    st.session_state.live_feed_history = []
if 'live_alert_status' not in st.session_state:
    st.session_state.live_alert_status = "System Idle"
if 'last_alert_details' not in st.session_state:
    st.session_state.last_alert_details = None

# ---------------- LOGO FUNCTION ----------------
def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img:
            return base64.b64encode(img.read()).decode()
    return None

logo_base64 = get_base64_image("rce.png")
logo_html = f'<img src="data:image/png;base64,{logo_base64}" width="700" style="margin-bottom: 60px;">' if logo_base64 else ''

# Add Custom FinTech Animated Background and Professional Banner
st.markdown(f"""
<style>

/* ---------------- Background ---------------- */
.stApp {{
    background: radial-gradient(circle at 50% 50%, #0a1128 0%, #000000 100%);
}}

.stApp::before {{
    content: '';
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    background-image:
        linear-gradient(rgba(0,210,255,0.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0,210,255,0.04) 1px, transparent 1px);
    background-size: 40px 40px;
    z-index: -2;
    pointer-events: none;
}}

/* ---------------- Animation ---------------- */
@keyframes flow {{
    0% {{ transform: translateY(-100%); opacity: 0; }}
    50% {{ opacity: 0.8; }}
    100% {{ transform: translateY(100vh); opacity: 0; }}
}}

.data-flow {{
    position: fixed;
    top: 0;
    width: 2px;
    height: 120px;
    background: linear-gradient(to bottom, transparent, #00d2ff, transparent);
    opacity: 0;
    z-index: -1;
    animation: flow 6s infinite linear;
    pointer-events: none;
}}

.data-flow:nth-child(1) {{ left: 15%; animation-delay: 0s; }}
.data-flow:nth-child(2) {{ left: 35%; animation-delay: 2.5s; }}
.data-flow:nth-child(3) {{ left: 55%; animation-delay: 5s; }}
.data-flow:nth-child(4) {{ left: 75%; animation-delay: 1.5s; }}
.data-flow:nth-child(5) {{ left: 95%; animation-delay: 4s; }}

/* ---------------- UI Enhancements ---------------- */
.banner-container {{
    background: linear-gradient(135deg, rgba(10,25,47,0.95), rgba(2,12,27,0.98));
    border-left: 6px solid #00d2ff;
    border-right: 6px solid #00d2ff;
    border-radius: 16px;
    padding: 45px 20px;
    margin-bottom: 40px;
    text-align: center;
    box-shadow: 0 0 30px rgba(0,210,255,0.15);
}}

.college-name {{ font-size: 80px; font-weight: 900; letter-spacing: 2px; color: #e6f1ff; }}
.autonomous-text {{ font-size: 32px; color: #94a3b8; margin-bottom: 20px; }}
.project-title {{ font-size: 90px; font-weight: 900; color: #ffffff; margin: 10px 0; line-height: 1.2; text-shadow: 0px 4px 15px rgba(255,215,0,0.3); }}
.subtitle {{ font-size: 46px; color: #ffd700; margin-bottom: 25px; }}
.team-section {{ display: flex; justify-content: center; gap: 20px; flex-wrap: wrap; margin-top: 15px; }}
.team-member {{ background: rgba(100,255,218,0.08); padding: 12px 28px; border-radius: 40px; font-size: 28px; color: #ccd6f6; border: 1px solid rgba(100,255,218,0.15); }}

.section-card {{
    background: rgba(15, 23, 42, 0.7);
    border: 1px solid rgba(100, 255, 218, 0.2);
    border-radius: 12px;
    padding: 25px 30px;
    margin: 20px 0;
    box-shadow: 0 10px 30px rgba(0,0,0,0.5);
}}

.section-title {{
    font-size: 50px;
    font-weight: 800;
    color: #00d2ff;
    margin-bottom: 20px;
    border-bottom: 2px solid rgba(0, 210, 255, 0.3);
    padding-bottom: 10px;
}}

/* Ensure all default Streamlit text handles dark mode */
.stApp p, .stApp label, .stMarkdown {{
    color: #e2e8f0 !important;
    font-size: 24px !important;
}}
.stApp h1 {{ font-size: 60px !important; color: #e2e8f0 !important; }}
.stApp h2 {{ font-size: 50px !important; color: #e2e8f0 !important; }}
.stApp h3 {{ font-size: 40px !important; color: #e2e8f0 !important; }}
div[data-testid="stDataFrame"] * {{
    font-size: 20px !important;
}}

/* Enlarging Metrics */
[data-testid="stMetricValue"] {{
    font-size: 64px !important;
    font-weight: bold !important;
    color: #ffd700 !important;
}}
[data-testid="stMetricLabel"] {{
    font-size: 30px !important;
    color: #64ffda !important;
}}

/* Prediction styling */
.huge-prob {{
    font-size: 70px;
    font-weight: bold;
    color: #E74C3C;
    text-align: center;
    margin: 20px 0;
    text-shadow: 0 0 10px rgba(231, 76, 60, 0.4);
}}
.safe-prob {{
    font-size: 50px;
    font-weight: bold;
    color: #28B463;
    text-align: center;
    margin: 20px 0;
    text-shadow: 0 0 10px rgba(40, 180, 99, 0.4);
}}

/* Huge Live Alerts */
.live-alert-box {{
    background: rgba(231, 76, 60, 0.15);
    padding: 30px;
    border-radius: 15px;
    border: 3px solid #E74C3C;
    text-align: center;
    margin: 30px 0;
    animation: flashAlert 1.5s infinite alternate;
}}
@keyframes flashAlert {{
    0% {{ box-shadow: 0 0 15px rgba(231,76,60,0.4); }}
    100% {{ box-shadow: 0 0 40px rgba(231,76,60,0.8); border-color: #ff6666; }}
}}

.live-feed-safe {{
    background: rgba(40, 180, 99, 0.1);
    color: #28B463;
    padding: 10px;
    border-radius: 8px;
    margin: 5px 0;
    font-size: 22px;
    font-weight: bold;
    border-left: 5px solid #28B463;
}}

.live-feed-fraud {{
    background: rgba(231, 76, 60, 0.1);
    color: #E74C3C;
    padding: 10px;
    border-radius: 8px;
    margin: 5px 0;
    font-size: 22px;
    font-weight: bold;
    border-left: 5px solid #E74C3C;
}}

/* Enlarging upload text globally */
.stFileUploader label {{
    font-size: 20px !important;
}}

</style>

<div class="data-flow"></div>
<div class="data-flow"></div>
<div class="data-flow"></div>
<div class="data-flow"></div>
<div class="data-flow"></div>

<div class="banner-container">
{logo_html}

<div class="subtitle">ARTIFICIAL INTELLIGENCE AND DATA SCIENCE</div>
<div class="project-title">CREDIT CARD FRAUD DETECTION SYSTEM</div>
<div class="team-section">
<div class="team-member">24ME1A5467 – L. Chandana Sasi</div>
<div class="team-member">24ME1A54B4 – T. Akshaya</div>
<div class="team-member">24ME1A54C7 – V. Madhuri</div>
</div>
</div>
""", unsafe_allow_html=True)

# ---------------- Load Dataset ----------------
@st.cache_data
def load_data(file):
    return pd.read_csv(file)

# Cached heavy model training to prevent rerunning on auto-refresh
@st.cache_resource(show_spinner="Training core predictive AI models...")
def train_core_models(_data, target_col):
    drop_cols = [target_col]
    if "Time" in _data.columns:
        drop_cols.append("Time")
        
    X = _data.drop(drop_cols, axis=1)
    y = _data[target_col]

    sample_size = min(10000, len(_data))
    fraud_indices = _data[_data[target_col] == 1].index
    safe_indices = _data[_data[target_col] == 0].index
    
    if len(fraud_indices) > 0:
        fraud_sample = _data.loc[fraud_indices].sample(min(500, len(fraud_indices)), random_state=42)
        safe_sample = _data.loc[safe_indices].sample(min(sample_size - len(fraud_sample), len(safe_indices)), random_state=42)
        sampled_data = pd.concat([fraud_sample, safe_sample]).sample(frac=1, random_state=42)
        X_sample = sampled_data.drop(drop_cols, axis=1)
        y_sample = sampled_data[target_col]
    else:
        X_sample = X.sample(sample_size, random_state=42)
        y_sample = y.loc[X_sample.index]

    X_train, X_test, y_train, y_test = train_test_split(
        X_sample, y_sample, test_size=0.2, random_state=42, stratify=y_sample if len(y_sample.unique()) > 1 else None
    )

    try:
        smote = SMOTE(random_state=42)
        X_train_res, y_train_res = smote.fit_resample(X_train, y_train)
    except (ValueError, RuntimeError):
        X_train_res, y_train_res = X_train, y_train

    models = {
        "Logistic Regression": LogisticRegression(max_iter=1000),
        "Random Forest": RandomForestClassifier(n_estimators=50, random_state=42, class_weight="balanced"),
        "XGBoost": XGBClassifier(eval_metric='logloss', random_state=42)
    }

    results = []
    trained_models = {}

    for name, model in models.items():
        if len(y_train_res.unique()) > 1:
            model.fit(X_train_res, y_train_res)
        else:
            model.fit(X_train, y_train)
            
        trained_models[name] = model
        y_pred = model.predict(X_test)
        y_prob = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else y_pred
        
        if len(y_test.unique()) > 1:
            auc = roc_auc_score(y_test, y_prob)
        else:
            auc = 0.0
            
        results.append({
            "Model": name,
            "Accuracy": accuracy_score(y_test, y_pred),
            "Precision": precision_score(y_test, y_pred, zero_division=0),
            "Recall": recall_score(y_test, y_pred, zero_division=0),
            "F1 Score": f1_score(y_test, y_pred, zero_division=0),
            "ROC-AUC": auc
        })

    results_df = pd.DataFrame(results)
    best_model_row = results_df.sort_values(by="F1 Score", ascending=False).iloc[0]
    best_model_name = best_model_row["Model"]
    return trained_models[best_model_name], best_model_name, results_df, trained_models, X_test, y_test, X

# ---------------- Upload Section ----------------
st.markdown('<div class="section-card">', unsafe_allow_html=True)
st.markdown('<div class="section-title">📂 Upload Primary Dataset</div>', unsafe_allow_html=True)
st.markdown("<p style='font-size: 20px; color: #a0aec0;'>Upload your base historical CSV file to train the monitoring system.</p>", unsafe_allow_html=True)
uploaded_file = st.file_uploader("", type=["csv"], key='main_file')
st.markdown('</div>', unsafe_allow_html=True)

if uploaded_file is not None:
    data = load_data(uploaded_file)
    
    # Auto-detect target column
    possible_targets = ["Class", "Fraud", "Target", "Label", "is_fraud"]
    target_col = None
    for pt in possible_targets:
        if pt in data.columns:
            target_col = pt
            break
            
    if target_col is None:
        st.markdown('<div class="section-card">', unsafe_allow_html=True)
        st.warning("⚠️ Target column not auto-detected.")
        target_col = st.selectbox("Please select the target column manually:", data.columns)
        st.markdown('</div>', unsafe_allow_html=True)

    # Automatically Cache and Train Models
    best_model, best_model_name, results_df, trained_models, X_test, y_test, X = train_core_models(data, target_col)

    # ---------------- Live Automation Monitoring ----------------
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📡 Live Transactions & Auto-Monitoring</div>', unsafe_allow_html=True)
    st.write("Activate the system to begin polling simulated real-time backend queues. If detected, massive priority alerts are generated immediately.")
    
    col_live1, col_live2 = st.columns([1, 2])
    with col_live1:
        live_active = st.toggle("🟢 **START LIVE MONITORING EVENT LOOP**", value=False)
        auto_delay = st.slider("Refresh Delay (seconds)", 1, 10, 3)
    
    with col_live2:
        st.markdown("### 🎛️ Live Operations Dashboard")
        lcd1, lcd2, lcd3 = st.columns(3)
        lcd1.metric("Live Processed", f"{st.session_state.live_processed_count}")
        lcd2.metric("Live Frauds", f"{st.session_state.live_fraud_count}")
        lcd3.metric("Last Fraud Time", f"{st.session_state.last_fraud_time}")
        
    st.write("")
        
    # Real-Time Large Alert Display
    if st.session_state.live_alert_status == "🚨 FRAUD DETECTED":
        det = st.session_state.last_alert_details
        st.markdown(f"""
        <div class="live-alert-box">
            <h1 style="color: #E74C3C; font-size: 60px; margin: 0;">{st.session_state.live_alert_status}</h1>
            <p style="color: white; font-size: 26px; font-weight: bold;">Threshold Exceeded: {det['prob']*100:.2f}%</p>
            <p style="color: #ffcccc; font-size: 22px;">Amount Detected: ${det['amount']:.2f} &nbsp;|&nbsp; Sequence Time: {det['time']}</p>
            <p style="color: #E74C3C; font-size: 20px;">AUTOMATED INTERCEPT PROTOCOL EXECUTED</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.success(f"System State: {st.session_state.live_alert_status}")

    # Display Feed Feed
    st.write("### 📺 Live Transaction Feed Log")
    feed_placeholder = st.empty()
    
    feed_html = ""
    for f in st.session_state.live_feed_history[-6:]:
        feed_html += f"<div class='{'live-feed-fraud' if f['is_fraud'] else 'live-feed-safe'}'>{f['text']}</div>"
    if not feed_html:
        feed_html = "<p style='color: grey;'>Awaiting live network stream data...</p>"
    feed_placeholder.markdown(feed_html, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

    # Background Live Loop Execution (Auto Refresh Control)
    if live_active:
        time.sleep(auto_delay)
        
        # Simulate fetching a new transaction from the queue randomly
        new_row = data.sample(1).iloc[0]
        st.session_state.live_processed_count += 1
        
        # Prepare for prediction
        drop_cols = [target_col]
        if "Time" in new_row.index: drop_cols.append("Time")
        X_live = pd.DataFrame([new_row.drop(labels=drop_cols)])
        
        prob = best_model.predict_proba(X_live)[0][1]
        prediction = 1 if prob >= 0.50 else 0
        
        log_time = datetime.now().strftime("%H:%M:%S")
        is_fraud = prediction == 1
        amount_val = X_live["Amount"].iloc[0] if "Amount" in X_live.columns else 0.0
        
        feed_txt = f"Transaction {st.session_state.live_processed_count} &mdash; {'🚨 FRAUD DETECTED' if is_fraud else '✅ Safe'} (Prob: {prob*100:.1f}%)"
        st.session_state.live_feed_history.append({'text': feed_txt, 'is_fraud': is_fraud})
        if len(st.session_state.live_feed_history) > 10:
            st.session_state.live_feed_history.pop(0)
            
        if is_fraud:
            st.session_state.live_fraud_count += 1
            st.session_state.last_fraud_time = log_time
            st.session_state.live_alert_status = "🚨 FRAUD DETECTED"
            st.session_state.last_alert_details = {'time': log_time, 'prob': prob, 'amount': amount_val}
            
            # Log automatically
            log_file = "fraud_log.csv"
            new_log = pd.DataFrame([{
                "Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Amount": amount_val,
                "Prediction": "Fraud",
                "Probability": f"{prob*100:.2f}%"
            }])
            if os.path.exists(log_file):
                new_log.to_csv(log_file, mode='a', header=False, index=False)
            else:
                new_log.to_csv(log_file, mode='w', header=True, index=False)
        else:
            # Revert to idle after safe transactions
            st.session_state.live_alert_status = "✅ Monitoring Active - Safe"
            
        st.rerun()

    # ---------------- Dashboard Original Additions ----------------
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📈 Global System Dashboard</div>', unsafe_allow_html=True)
    
    total_txn = len(data)
    fraud_txn = len(data[data[target_col] == 1])
    safe_txn = len(data[data[target_col] == 0])
    fraud_pct = (fraud_txn / total_txn) * 100

    col_dash1, col_dash2, col_dash3, col_dash4 = st.columns(4)
    col_dash1.metric("Historical Total Txn", f"{total_txn:,}")
    col_dash2.metric("Historical Safe Txn", f"{safe_txn:,}")
    col_dash3.metric("Historical Frauds", f"{fraud_txn:,}")
    col_dash4.metric("Historic Fraud %", f"{fraud_pct:.3f}%")
    st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- Original Preview ----------------
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📊 Dataset Overview</div>', unsafe_allow_html=True)
    st.write(f"<p style='font-size: 22px;'>Dataset Shape: <b>{data.shape[0]:,}</b> Rows & <b>{data.shape[1]}</b> Columns</p>", unsafe_allow_html=True)
    
    def highlight_fraud(row):
        return ['background-color: rgba(231, 76, 60, 0.3)' if row[target_col] == 1 else '' for _ in row]

    st.write("<p style='font-size: 20px;'>Sample Data (Fraudulent rows highlighted in red):</p>", unsafe_allow_html=True)
    st.dataframe(data.head(50).style.apply(highlight_fraud, axis=1), use_container_width=True, height=400)
    st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- Model Training Results ----------------
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">⚙️ Core Model Architecture & Evaluation</div>', unsafe_allow_html=True)
    
    st.write("### 🏆 Advanced Comparative Model Metrics")
    st.dataframe(results_df.style.highlight_max(subset=["Accuracy", "F1 Score", "ROC-AUC"], color='rgba(40,180,99,0.5)'), use_container_width=True)
    
    st.success(f"🌟 **Best Automated Core Selected:** {best_model_name}")

    st.write(f"### 🟩 Confusion Matrix & 📈 ROC Curve ({best_model_name})")
    col_vis3, col_vis4 = st.columns(2)
    with col_vis3:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.heatmap(confusion_matrix(y_test, best_model.predict(X_test)), annot=True, fmt='d', cmap="Blues", ax=ax, 
                    xticklabels=['Safe', 'Fraud'], yticklabels=['Safe', 'Fraud'])
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        st.pyplot(fig)
    with col_vis4:
        fig, ax = plt.subplots(figsize=(5, 4))
        for name, model in trained_models.items():
            if len(y_test.unique()) > 1:
                y_prob = model.predict_proba(X_test)[:, 1]
                fpr, tpr, _ = roc_curve(y_test, y_prob)
                ax.plot(fpr, tpr, label=f"{name}")
        ax.plot([0, 1], [0, 1], linestyle='--', color='gray')
        ax.set_xlabel("False Positive Rate")
        ax.set_ylabel("True Positive Rate")
        ax.legend()
        st.pyplot(fig)

    if best_model_name in ["Random Forest", "XGBoost"]:
        st.write(f"### 🌲 AI Neural Importance Weights ({best_model_name})")
        feat_importances = pd.Series(best_model.feature_importances_, index=X.columns)
        fig, ax = plt.subplots(figsize=(10, 5))
        feat_importances.nlargest(10).plot(kind='barh', ax=ax, color='lightcoral')
        ax.set_title("Top 10 Weighted Features")
        ax.set_xlabel("Relative Predictive Importance")
        st.pyplot(fig)
    st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- Explainable AI ----------------
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">🧠 Explainable AI (SHAP)</div>', unsafe_allow_html=True)
    if st.checkbox("🔍 Analyze predictions with SHAP (Takes a moment)"):
        with st.spinner("Calculating SHAP values..."):
            try:
                st.write(f"Generating SHAP explanation using **{best_model_name}** on a sample of test data.")
                X_test_sample = X_test.sample(min(100, len(X_test)), random_state=42)
                
                if best_model_name in ["Random Forest", "XGBoost"]:
                    explainer = shap.TreeExplainer(best_model)
                    shap_values = explainer.shap_values(X_test_sample)
                    
                    fig, ax = plt.subplots(figsize=(8, 6))
                    if isinstance(shap_values, list):
                        shap.summary_plot(shap_values[1], X_test_sample, show=False)
                    else:
                        shap.summary_plot(shap_values, X_test_sample, show=False)
                    st.pyplot(fig)
                else:
                    explainer = shap.LinearExplainer(best_model, X)
                    shap_values = explainer.shap_values(X_test_sample)
                    
                    fig, ax = plt.subplots(figsize=(8, 6))
                    if isinstance(shap_values, list):
                        shap.summary_plot(shap_values[1], X_test_sample, show=False)
                    else:
                        shap.summary_plot(shap_values, X_test_sample, show=False)
                    st.pyplot(fig)
            except Exception as e:
                st.error(f"⚠️ SHAP visualization failed for {best_model_name}: {e}")
    st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- Manual Prediction Extractor ----------------
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">🔍 Manual Static Evaluation System</div>', unsafe_allow_html=True)

    threshold = st.slider("Manual Fraud Probability Threshold", min_value=0.0, max_value=1.0, value=0.50, step=0.01, key='manual_thresh')
    st.markdown("### 🧩 Input Manual Transaction Data")
    input_data = {}
    
    input_cols = X.columns
    cols_per_row = 4
    
    for i in range(0, len(input_cols), cols_per_row):
        row_cols = st.columns(cols_per_row)
        for j, feature in enumerate(input_cols[i:i+cols_per_row]):
            with row_cols[j]:
                input_data[feature] = st.number_input(feature, value=0.0, format="%.4f", key=f"manual_{feature}")

    input_df = pd.DataFrame([input_data])
    st.write("") 

    col_btn1, col_btn2 = st.columns([1, 4])
    with col_btn1:
        if st.button("📧 Send Test Alert"):
            send_email_alert("TEST_TIME", 100.0, 0.95)
            st.success("Test email triggered")

    with col_btn2:
        if st.button("🚨 Evaluate Manual Transaction", type="primary", use_container_width=True):
            prob = best_model.predict_proba(input_df)[0][1]
            prediction = 1 if prob >= threshold else 0

            st.markdown("---")
            if prediction == 1:
                st.markdown(f'<div class="huge-prob">Probability of Fraud: {prob*100:.2f}%</div>', unsafe_allow_html=True)
                alert_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                amount_val = input_df["Amount"].iloc[0] if "Amount" in input_df.columns else 0.0
                
                st.markdown(f"""
                <div style="background: rgba(231, 76, 60, 0.15); padding: 20px; border-radius: 12px; border: 2px solid #E74C3C; text-align: center;">
                    <h2 style="color: #E74C3C; margin: 0; font-size: 36px;">🚨 FRUAD DETECTED</h2>
                    <p style="color: white; font-size: 18px;">🕒 Time: {alert_time} | Threshold Exceeded: {threshold*100:.0f}%</p>
                </div>
                """, unsafe_allow_html=True)
                
                log_file = "fraud_log.csv"
                new_log = pd.DataFrame([{{
                    "Time": alert_time,
                    "Amount": amount_val,
                    "Prediction": "Fraud",
                    "Probability": f"{prob*100:.2f}%"
                }}])
                if os.path.exists(log_file):
                    new_log.to_csv(log_file, mode='a', header=False, index=False)
                else:
                    new_log.to_csv(log_file, mode='w', header=True, index=False)
                
                send_email_alert(alert_time, amount_val, prob)
                send_sms_alert(alert_time, amount_val)

            else:
                st.markdown(f'<div class="safe-prob">Probability of Fraud: {prob*100:.2f}%</div>', unsafe_allow_html=True)
                st.markdown("""
                <div style="background: rgba(40, 180, 99, 0.15); padding: 20px; border-radius: 12px; border: 2px solid #28B463; text-align: center;">
                    <h2 style="color: #28B463; margin: 0; font-size: 36px;">✅ SAFE TRANSACTION</h2>
                </div>
                """, unsafe_allow_html=True)

            pred_result = input_df.copy()
            pred_result["Fraud_Probability"] = f"{prob*100:.2f}%"
            pred_result["Prediction"] = "Fraud Detected" if prediction == 1 else "Safe Transaction"
            
            csv = pred_result.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download Prediction Receipt", data=csv, file_name="prediction_receipt.csv", mime="text/csv")
    st.markdown('</div>', unsafe_allow_html=True)

    # ---------------- Fraud Logs System ----------------
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📋 Secure Global Fraud Logs Database</div>', unsafe_allow_html=True)
    if os.path.exists("fraud_log.csv"):
        fraud_logs_df = pd.read_csv("fraud_log.csv")
        st.write("<p style='font-size: 18px;'>Latest Registered Incident Activity Log:</p>", unsafe_allow_html=True)
        st.dataframe(fraud_logs_df.tail(15), use_container_width=True)
        
        st.download_button("📥 Export Root Fraud Logging Record", data=fraud_logs_df.to_csv(index=False).encode('utf-8'), file_name="fraud_log.csv", mime="text/csv")
    else:
        st.info("No recorded fraud incidents on local disk yet.")
    st.markdown('</div>', unsafe_allow_html=True)

else:
    st.info("👆 Please securely upload your transaction training environment (CSV format) to activate the intelligent monitoring system.")
    if not os.path.exists("rce.png"):
        pass
