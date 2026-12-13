"""Admission Portal  |  चलाएँ: streamlit run app.py"""
import base64
import io
import json
import os
import shutil

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Admission Portal", page_icon="🎓", layout="wide")

MASTER, PENDING = "shared_student_database.csv", "merge_stage_database.csv"
COLS = ["Admission Year", "Admission Session", "Application Number", "Admission Date", "Student Name",
        "Father Name", "Mother Name", "Date of Birth", "Gender", "Category", "Mobile Number", "Email ID",
        "Address", "Degree", "Branch", "Subject", "Current Year", "Unique ID", "Roll No.", "Enrollment No.",
        "Scholarship Name", "Payment Date", "CCE Marks Obtained", "CCE Attendance Status",
        "Promotion Status", "Marks Obtained", "Result Status", "Status"]
BASIC = ["Application Number", "Student Name", "Father Name", "Degree", "Branch", "Current Year"]
YEARS = ["1st Year", "2nd Year", "3rd Year", "4th Year"]

USERS = {  # user: (password, विभाग)
    "Admission": ("Admission@123", ["Admission"]),
    "Number Allotment": ("Number@123", ["Numbers"]),
    "Student Services": ("Services@123", ["Services"]),
    "Examination & Result": ("Exam@123", ["Exam"]),
    "Reports & Admin": ("Reports@123", ["Reports"]),
    "Master Admin": ("admin15master", ["Admission", "Numbers", "Services", "Exam", "Reports", "Master"]),
}
MENU = {
    "Admission": ("📝 Admission", ["नया प्रवेश", "Excel Upload", "जाँच व Approve", "प्रवेश सूची"]),
    "Numbers": ("🆔 Number Allotment", ["Unique ID", "Roll No.", "Enrollment No."]),
    "Services": ("🎒 Student Services", ["Scholarship", "Promotion"]),
    "Exam": ("📊 Exam & Result", ["CCE Marks", "Result"]),
    "Reports": ("🗂️ Reports", ["Dashboard", "Download"]),
    "Master": ("👑 Super Panel", ["Master Data"]),
}

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;800&display=swap');
.stApp{background:linear-gradient(180deg,#FFF3C4 0,#FFFDF5 360px);color:#3B1C32;color-scheme:light}
[data-testid="stHeader"]{background:transparent}
.stApp p,.stApp label,.stApp input,.stApp button,.stApp h1,.stApp h3{font-family:'Mukta',sans-serif!important}
.stApp h3,.stApp label p,.stApp [data-testid="stMetric"] *{color:#3B1C32!important}
.block-container{max-width:1050px;padding-top:3.5rem}
/* सूर्योदय */
.sky{position:relative;overflow:hidden;border-radius:26px;height:370px;text-align:center;margin-bottom:14px;
 background:linear-gradient(180deg,#CDEBFF 0,#FFF6CF 55%,#FFD166 100%)}
.sky .title{position:relative;z-index:3;padding:16px 12px 0}
.stApp .sky .title b{display:block;color:#7A2E0E;font-size:27px;font-weight:800;line-height:1.3}.stApp .sky .title span{color:#9A4A12;font-weight:600}
.sunwrap{position:absolute;left:50%;bottom:62px;width:160px;height:160px;margin-left:-80px;z-index:2;animation:rise 3s ease-out both}
.sunwrap:has(details[open]){z-index:999999;animation:none}
.sky:has(details[open]){overflow:visible;z-index:999999}
.rays{position:absolute;inset:-190px;border-radius:50%;background:repeating-conic-gradient(rgba(255,183,3,.45) 0 7deg,transparent 7deg 20deg);
 -webkit-mask:radial-gradient(circle,#000 25%,transparent 68%);mask:radial-gradient(circle,#000 25%,transparent 68%);animation:spin 40s linear infinite}
.sun{position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle,#fff 0,#FFF3A0 50%,#FFC300 100%);box-shadow:0 0 45px 22px rgba(255,221,87,.8)}
.logo{position:absolute;top:25px;left:25px;width:110px;height:110px}
.logo summary{list-style:none;cursor:pointer}.logo summary::-webkit-details-marker{display:none}
.logo img{width:110px;height:110px;border-radius:50%;object-fit:contain;background:#fff;border:3px solid #fff}
.logo[open] img{position:fixed!important;left:50%;top:50%;transform:translate(-50%,-50%);width:85vmin!important;height:85vmin!important;max-width:none!important;border-radius:20px;z-index:999999;box-shadow:0 0 0 100vmax rgba(60,25,5,.75)}
.bird{position:absolute;top:135px;color:#7A2E0E;font-size:22px;animation:fly 14s linear infinite}
.hill{position:absolute;z-index:2;border-radius:50% 50% 0 0;height:110px;width:80%;bottom:-48px;left:-22%;background:#7CB342}
.hill.two{left:45%;background:#558B2F;bottom:-60px}
.sky.small{height:250px}.sky.small .sunwrap{bottom:14px;width:130px;height:130px;margin-left:-65px}
.sky.small .logo{top:15px;left:15px;width:100px;height:100px}.sky.small .logo:not([open]) img{width:100px;height:100px}
@keyframes rise{from{bottom:-170px}}
@keyframes up{from{transform:translateY(120px);opacity:0}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes fly{from{left:-10%}to{left:108%}}
.steps{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin:14px 0}
.steps span{background:#fff;border:1px solid #FFD9A8;border-radius:30px;padding:8px 16px;font-weight:600}
[data-testid="stForm"]{background:#fff;border:0;border-top:6px solid #FFA62B;border-radius:22px;padding:22px;box-shadow:0 14px 40px rgba(180,67,108,.18)}
.st-key-login_box [data-testid="stForm"]{animation:up 1s ease-out both}
.stApp input,.stApp textarea,.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp [data-baseweb="select"]>div{background:#FFFBF5!important;color:#3B1C32!important;-webkit-text-fill-color:#3B1C32}
.stApp [data-baseweb="select"] *,[data-baseweb="popover"] li{color:#3B1C32!important;-webkit-text-fill-color:#3B1C32}
[data-baseweb="popover"] ul{background:#fff!important}
.stApp button{background:#fff;color:#3B1C32;border:1.5px solid #FFC98A;border-radius:14px;min-height:48px}
.stApp button p{color:inherit!important;font-weight:600}
.stApp button[data-testid^="stBaseButton-primary"]{background:linear-gradient(90deg,#FFC94D,#FF8A4C)!important;color:#3B1C32!important;border:0!important;box-shadow:0 6px 16px rgba(249,115,22,.3)}
[data-testid="stMetric"]{background:#fff;border:1px solid #FFD9A8;border-top:4px solid #FF8A4C;border-radius:16px;padding:12px}
@media(prefers-reduced-motion:reduce){.sunwrap,.rays,.bird,.st-key-login_box [data-testid="stForm"]{animation:none!important}}
</style>""", unsafe_allow_html=True)
ss = st.session_state


def load(path=MASTER):
    if os.path.exists(path) and os.path.getsize(path):
        df = pd.read_csv(path, dtype=str).fillna("")
    else:
        df = pd.DataFrame()
    for c in COLS:
        if c not in df.columns:
            df[c] = ""
    return df


def save(df, path=MASTER):
    if os.path.exists(path):
        shutil.copy(path, path + ".bak")  # पिछली कॉपी सुरक्षित
    df.fillna("").to_csv(path, index=False)


def done(msg):
    ss.flash = msg
    st.rerun()


def excel(df):
    buf = io.BytesIO()
    df.to_excel(buf, index=False)
    return buf.getvalue()


def add_pending(new):
    """सिर्फ़ वे रिकॉर्ड जिनका Application Number नया है।"""
    old = set(load()["Application Number"]) | set(load(PENDING)["Application Number"])
    key = new["Application Number"].str.strip()
    ok = new[(key != "") & ~key.isin(old) & ~key.duplicated() & (new["Student Name"].str.strip() != "")]
    if len(ok):
        save(pd.concat([load(PENDING), ok], ignore_index=True).fillna(""), PENDING)
    return len(ok)


def search(df, key):
    q = st.text_input("🔍 नाम या Application Number से खोजें", key=key)
    if q:
        hit = df["Student Name"].str.contains(q, case=False, regex=False) | df["Application Number"].str.contains(q, case=False, regex=False)
        df = df[hit]
    return df


def edit_marks(columns, key):
    df = load()
    view = search(df, key + "q")[["Application Number", "Student Name", "Degree"] + columns]
    new = st.data_editor(view, disabled=["Application Number", "Student Name", "Degree"], hide_index=True, use_container_width=True, key=key)
    if st.button("💾 Save करें", type="primary", key=key + "s"):
        df.loc[new.index, columns] = new[columns]
        save(df)
        done("Save हो गया।")


def page_new():
    with st.form("new", clear_on_submit=False):
        a, b = st.columns(2)
        r = {"Application Number": a.text_input("Application Number *"), "Student Name": b.text_input("Student Name *"),
             "Father Name": a.text_input("Father Name"), "Mother Name": b.text_input("Mother Name"),
             "Date of Birth": a.text_input("Date of Birth (DD-MM-YYYY)"), "Mobile Number": b.text_input("Mobile Number"),
             "Gender": a.selectbox("Gender", ["Male", "Female", "Other"]), "Category": b.selectbox("Category", ["General", "OBC", "SC", "ST"]),
             "Degree": a.text_input("Degree (जैसे B.A.)"), "Branch": b.text_input("Branch / Subject"),
             "Admission Session": a.text_input("Session", "2026-27"), "Current Year": b.selectbox("Year", YEARS),
             "Address": st.text_area("Address")}
        if st.form_submit_button("✅ जमा करें", type="primary", use_container_width=True):
            if add_pending(pd.DataFrame([r])):
                st.success("जमा हो गया। अब 'जाँच व Approve' में देखें।")
            else:
                st.error("नाम व Application Number भरें; यह Number पहले से नहीं होना चाहिए।")


def read_any(f):
    if f.name.lower().endswith(".csv"):
        return pd.read_csv(f, dtype=str).fillna("")
    try:
        return pd.read_excel(f, dtype=str).fillna("")  # .xlsx और असली .xls (xlrd)
    except Exception:
        # कई portal की ".xls" फ़ाइल असल में HTML table होती है
        f.seek(0)
        return pd.read_html(f, header=0)[0].fillna("").astype(str)


def page_upload():
    st.download_button("⬇️ खाली Format", excel(pd.DataFrame(columns=COLS[:17])), "admission_format.xlsx")
    f = st.file_uploader("Excel या CSV चुनें", type=["xlsx", "xls", "csv"])
    if f:
        try:
            df = read_any(f)
        except Exception as e:
            return st.error(f"फ़ाइल पढ़ी नहीं जा सकी: {e}")
        missing = [c for c in ("Application Number", "Student Name") if c not in df.columns]
        if missing:
            return st.error("ये column ज़रूरी हैं: " + ", ".join(missing))
        st.dataframe(df, hide_index=True, use_container_width=True)
        if st.button(f"📤 {len(df)} रिकॉर्ड जाँच में भेजें", type="primary"):
            n = add_pending(df)
            done(f"{n} भेजे गए, {len(df) - n} छोड़े गए (दोहरे या अधूरे)।")


def page_approve():
    df = load(PENDING)
    if df.empty:
        return st.info("जाँच के लिए कोई आवेदन बाकी नहीं है।")
    every = st.checkbox("सभी चुनें")
    view = df[BASIC].copy()
    view.insert(0, "चुनें", every)
    picked = st.data_editor(view, disabled=BASIC, hide_index=True, use_container_width=True, key=f"ap{every}")
    ids = picked.index[picked["चुनें"]]
    a, b = st.columns(2)
    if a.button(f"✅ Approve ({len(ids)})", type="primary", disabled=not len(ids), use_container_width=True):
        ok = df.loc[ids].assign(Status="Admitted")
        save(pd.concat([load(), ok], ignore_index=True).fillna(""))
        save(df.drop(ids), PENDING)
        done(f"{len(ids)} प्रवेश Approve हुए।")
    if b.button(f"🗑️ Reject ({len(ids)})", disabled=not len(ids), use_container_width=True):
        save(df.drop(ids), PENDING)
        done(f"{len(ids)} आवेदन हटाए गए।")


def page_list():
    df = search(load(), "list")
    st.dataframe(df[BASIC + ["Unique ID", "Roll No.", "Status"]], hide_index=True, use_container_width=True)


def page_number(col):
    df = load()
    blank = df[df[col].str.strip() == ""].sort_values(["Degree", "Branch", "Student Name"])
    st.metric(f"बिना {col} वाले students", len(blank))
    a, b = st.columns(2)
    prefix = a.text_input("Prefix", "2026", key=col + "p")
    start = b.number_input("शुरू का नंबर", 1, value=1, key=col + "n")
    used, numbers, n = set(df[col]), [], int(start)
    while len(numbers) < len(blank):
        value = f"{prefix}{n:04d}"
        if value not in used:
            numbers.append(value)
        n += 1
    st.dataframe(blank[BASIC].assign(**{col: numbers}), hide_index=True, use_container_width=True)
    if st.button(f"✅ {col} जारी करें", type="primary", disabled=blank.empty):
        df.loc[blank.index, col] = numbers
        save(df)
        done(f"{len(numbers)} {col} जारी हुए।")


def page_scholarship():
    edit_marks(["Scholarship Name", "Payment Date"], "sch")


def page_promotion():
    df = load()
    a, b = st.columns(2)
    degree = a.selectbox("Degree", sorted(set(df["Degree"]) - {""}))
    year = b.selectbox("अभी का Year", YEARS[:-1])
    group = df[(df["Degree"] == degree) & (df["Current Year"] == year)]
    st.dataframe(group[BASIC + ["Result Status"]], hide_index=True, use_container_width=True)
    passed = group[group["Result Status"] == "Pass"]
    nxt = YEARS[YEARS.index(year) + 1]
    if st.button(f"⬆️ {len(passed)} Pass students को {nxt} में भेजें", type="primary", disabled=passed.empty):
        df.loc[passed.index, ["Current Year", "Promotion Status", "Result Status"]] = [nxt, "Promoted", ""]
        save(df)
        done("Promotion हो गया।")


def page_cce():
    edit_marks(["CCE Marks Obtained", "CCE Attendance Status"], "cce")


def page_result():
    st.caption("Result Status में Pass, Fail या ATKT लिखें।")
    edit_marks(["Marks Obtained", "Result Status"], "res")


def page_dashboard():
    df = load()
    for col, label, value in zip(st.columns(3), ["कुल प्रवेश", "जाँच बाकी", "Roll No. बाकी"],
                                 [len(df), len(load(PENDING)), int((df["Roll No."] == "").sum())]):
        col.metric(label, value)
    if len(df):
        st.bar_chart(df["Degree"].replace("", "अन्य").value_counts(), color="#FF8A4C")


def page_download():
    df = load()
    degree = st.selectbox("Degree", ["सभी"] + sorted(set(df["Degree"]) - {""}))
    if degree != "सभी":
        df = df[df["Degree"] == degree]
    st.download_button(f"📥 Excel डाउनलोड ({len(df)})", excel(df), "students.xlsx", type="primary")


def page_master():
    df = load()
    new = st.data_editor(df, num_rows="dynamic", use_container_width=True, key="master")
    sure = st.checkbox("मैंने बदलाव जाँच लिए हैं")
    if st.button("💾 Master Data Save करें", type="primary", disabled=not sure):
        save(new)
        done("Master Data save हो गया।")
    st.download_button("📦 पूरा Backup (CSV)", df.to_csv(index=False).encode("utf-8-sig"), "backup.csv")


PAGES = {"नया प्रवेश": page_new, "Excel Upload": page_upload, "जाँच व Approve": page_approve, "प्रवेश सूची": page_list,
         "Unique ID": lambda: page_number("Unique ID"), "Roll No.": lambda: page_number("Roll No."),
         "Enrollment No.": lambda: page_number("Enrollment No."), "Scholarship": page_scholarship,
         "Promotion": page_promotion, "CCE Marks": page_cce, "Result": page_result,
         "Dashboard": page_dashboard, "Download": page_download, "Master Data": page_master}


def buttons(options, current, key):
    for col, (value, label) in zip(st.columns(len(options)), options):
        if col.button(label, key=key + value, type="primary" if value == current else "secondary", use_container_width=True):
            ss[key] = value
            st.rerun()



def logo_html(path, css):
    if not path or not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    kind = "jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "png"
    return f"<details class='{css}'><summary><img src='data:image/{kind};base64,{data}' alt='logo'></summary></details>"


def sky(small=False):
    try:  # पुरानी app में Super Admin की चुनी हुई logo / नाम settings
        with open("pre_login_view_config.json", encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    # "Pratap Singh logo.png", "logo pratap.png" जैसी कोई भी pratap वाली image
    path = next((p for p in sorted(os.listdir("."))
                 if "pratap" in p.lower() and p.lower().endswith((".png", ".jpg", ".jpeg"))), cfg.get("logo_path", ""))
    logo = logo_html(path, "logo") or "<div class='logo' style='font-size:60px;line-height:110px'>🏛️</div>"
    name = cfg.get("system_title", "")
    if not name or "Database" in name:
        name = "Admission Portal"
    st.markdown(f"<div class='sky{' small' if small else ''}'><div class='title'><span>{cfg.get('header_mantra', 'ॐ श्री गुरवे नमः')}</span>"
                f"<b>{name}</b><span>🌅 नया प्रवेश · सत्र 2026-27</span></div><span class='bird' style='animation-delay:-3s'>︶︶</span>"
                f"<div class='sunwrap'><div class='rays'></div><div class='sun'></div>{logo}</div>"
                "<div class='hill'></div><div class='hill two'></div>" + "</div>", unsafe_allow_html=True)


if "user" not in ss:
    sky()
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        if not ss.get("show_login"):
            if st.button("☀️ Login करें", type="primary", use_container_width=True):
                ss.show_login = True
                st.rerun()
            st.markdown("<div class='steps'><span>📝 आवेदन</span><span>✅ जाँच</span><span>🆔 नंबर</span>"
                        "<span>🎒 सेवाएँ</span><span>📊 परिणाम</span></div>", unsafe_allow_html=True)
        else:
            with st.container(key="login_box"), st.form("login"):
                st.subheader("🌅 स्वागत है")
                user = st.selectbox("👤 User", list(USERS))
                password = st.text_input("🔑 Password", type="password")
                if st.form_submit_button("Login करें", type="primary", use_container_width=True):
                    try:  # Streamlit Secrets का password हो तो वही चलेगा
                        real = st.secrets["passwords"][user]
                    except Exception:
                        real = USERS[user][0]
                    if password == real:
                        ss.user = user
                        st.rerun()
                    st.error("गलत password")
    st.stop()

sky(small=True)
left, right = st.columns([4, 1])
left.markdown(f"👤 **{ss.user}**")
if right.button("Logout", use_container_width=True):
    ss.clear()
    st.rerun()

depts = USERS[ss.user][1]
dept = ss.get("dept") if ss.get("dept") in depts else depts[0]
if len(depts) > 1:
    buttons([(d, MENU[d][0]) for d in depts], dept, "dept")
pages = MENU[dept][1]
page = ss.get("page") if ss.get("page") in pages else pages[0]
buttons([(p, f"{i}. {p}") for i, p in enumerate(pages, 1)], page, "page")
st.subheader(page)
if "flash" in ss:
    st.success(ss.pop("flash"))
PAGES[page]()
