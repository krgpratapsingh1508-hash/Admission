"""Admission Portal  |  चलाएँ: streamlit run app.py"""
import base64
import contextlib
import html
import io
import json
import os
import re
import shutil
import sqlite3
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd
import html as _html_mod
import math
import re as _re_deg
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Admission Portal", page_icon="🎓", layout="wide")

MASTER, PENDING = "shared_student_database.csv", "merge_stage_database.csv"
COLS = ["Academic Year", "Admission Year", "Admission Session", "Application Number", "Admission Date", "Student Name",
        "Father Name", "Mother Name", "Date of Birth", "Gender", "Category", "Mobile Number", "Email ID",
        "Address", "Degree", "Branch", "Subject", "Duration", "Current Year", "Unique ID", "Roll No.", "Enrollment No.",
        "Scholarship Name", "Payment Date", "CCE Marks Obtained", "CCE Attendance Status",
        "Promotion Status", "Marks Obtained", "Result Status", "Status"]
BASIC = ["Application Number", "Student Name", "Father Name", "Degree", "Branch", "Current Year"]
FILE_TYPES = ['admission file', 'admission fee file', 'unique id file', 'roll no file', 'enrollment file', 'promotion file', 'result file']
YEARS = ["1st Year", "2nd Year", "3rd Year", "4th Year"]

COLLEGE = "Govt. Kamla Raja Girls Post Graduate (Autonomous) College, Gwalior (M.P.)"


def college_name():
    """Settings में नाम बदला हो तो वही, वरना college का पूरा नाम।"""
    name = read_json("pre_login_view_config.json").get("system_title", "")
    return COLLEGE if not name or "Database" in name or name in ("Admission Portal", "College Name") else name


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
    "Reports": ("🗂️ Reports", ["UG Panel", "PG Panel", "Dashboard", "Download"]),
    "Master": ("👑 Super Panel", ["Master Data", "Subject Tools", "Settings", "Backup"]),
}

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;800&display=swap');
.stApp{background:linear-gradient(180deg,#FFF3C4 0,#FFFDF5 360px);color:#3B1C32;color-scheme:light}
[data-testid="stHeader"]{background:transparent}
.stApp p,.stApp label,.stApp input,.stApp button,.stApp h1,.stApp h3{font-family:'Mukta',sans-serif!important}
.stApp h3,.stApp label p,.stApp [data-testid="stMetric"] *{color:#3B1C32!important}
.block-container{max-width:1050px;padding-top:3.5rem}
/* सूर्योदय */
.sky{position:relative;overflow:hidden;border-radius:26px;height:420px;text-align:center;margin-bottom:14px;
 background:linear-gradient(180deg,#CDEBFF 0,#FFF6CF 55%,#FFD166 100%)}
.sky .title{position:relative;z-index:3;padding:16px 12px 0}
.stApp .sky .title b{display:block;color:#7A2E0E;font-size:clamp(17px,4.6vw,25px);font-weight:800;line-height:1.3}.stApp .sky .title span{color:#9A4A12;font-weight:600}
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
.bird{position:absolute;top:175px;color:#7A2E0E;font-size:22px;animation:fly 14s linear infinite}
.hill{position:absolute;z-index:2;border-radius:50% 50% 0 0;height:110px;width:80%;bottom:-48px;left:-22%;background:#7CB342}
.hill.two{left:45%;background:#558B2F;bottom:-60px}
.sky.small{height:320px}.sky.small .sunwrap{bottom:14px;width:130px;height:130px;margin-left:-65px}
.sky.small .logo{top:15px;left:15px;width:100px;height:100px}.sky.small .logo:not([open]) img{width:100px;height:100px}
@keyframes rise{from{bottom:-170px}}
@keyframes up{from{transform:translateY(120px);opacity:0}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes fly{from{left:-10%}to{left:108%}}
.stApp .road{text-align:center;color:#7A2E0E!important;font-weight:800;margin:18px 0 6px}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:14px;margin:10px 0 18px}
.step{position:relative;background:#fff;border-radius:20px;padding:18px 10px 14px;text-align:center;border-bottom:5px solid #FFA62B;box-shadow:0 8px 22px rgba(180,100,20,.14)}
.step i{position:absolute;top:8px;left:12px;font-style:normal;font-weight:800;color:#F08A00}
.step em{display:block;width:58px;height:58px;line-height:58px;margin:0 auto 8px;border-radius:50%;font-style:normal;font-size:28px;background:radial-gradient(circle,#fff,#FFE08A)}
.step b{display:block;font-size:19px;color:#7A2E0E}.step small{color:#6B5340}
.stApp button[data-testid^="stBaseButton-primary"] p{font-size:18px}
[data-testid="stForm"]{background:#fff;border:0;border-top:6px solid #FFA62B;border-radius:22px;padding:22px;box-shadow:0 14px 40px rgba(180,67,108,.18)}
.st-key-login_box [data-testid="stForm"]{animation:up 1s ease-out both}
.stApp input,.stApp textarea,.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp [data-baseweb="select"]>div{background:#FFFBF5!important;color:#3B1C32!important;-webkit-text-fill-color:#3B1C32}
.stApp [data-baseweb="select"] *,[data-baseweb="popover"] li{color:#3B1C32!important;-webkit-text-fill-color:#3B1C32}
[data-baseweb="popover"] ul{background:#fff!important}
.stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button{background:#fff!important;color:#3B1C32;border:1.5px solid #FFC98A;border-radius:14px;min-height:48px}
.stButton button p,[data-testid="stFormSubmitButton"] button p{color:inherit!important;font-weight:600}
.stApp button[data-testid^="stBaseButton-primary"]{background:linear-gradient(90deg,#FFC94D,#FF8A4C)!important;color:#3B1C32!important;border:0!important;box-shadow:0 6px 16px rgba(249,115,22,.3)}
[data-testid="stMetric"]{background:#fff;border:1px solid #FFD9A8;border-top:4px solid #FF8A4C;border-radius:16px;padding:12px}
.st-key-login_box [data-testid="stForm"]{padding:0 0 22px;border:2px solid #FFD38A;border-radius:28px;overflow:hidden}
.st-key-login_box [data-testid="stForm"] [data-testid="stElementContainer"]:not(:first-child){padding:0 24px;box-sizing:border-box}
.lhead{background:linear-gradient(135deg,#FFD166,#FF8A4C);text-align:center;padding:20px 12px 16px}
.lhead em{display:block;width:62px;height:62px;line-height:62px;margin:0 auto 6px;border-radius:50%;background:#fff;font-style:normal;font-size:30px;box-shadow:0 0 0 8px rgba(255,255,255,.35)}
.stApp .lhead b{display:block;font-size:24px;color:#5A1F06}.stApp .lhead span{color:#6B2D0C;font-weight:600}
.st-key-login_box [data-baseweb="select"]>div,.st-key-login_box [data-baseweb="input"]{border:2px solid #FFD38A!important;border-radius:14px!important;min-height:52px;overflow:hidden}
.st-key-login_box [data-baseweb="input"] button{background:transparent!important;border:0!important}
.st-key-login_box [data-testid="InputInstructions"]{display:none}
.meadow{height:120px;margin-top:22px;border-radius:0 0 26px 26px;background:radial-gradient(120% 100% at 15% 100%,#7CB342 55%,transparent 56%),radial-gradient(130% 90% at 90% 100%,#558B2F 55%,transparent 56%),linear-gradient(transparent,#FFEFB8);
 display:flex;align-items:flex-end;justify-content:center;padding-bottom:14px}
.stApp .meadow span{color:#fff;font-weight:800;text-shadow:0 1px 4px #2E4A14}
.list{max-height:460px;overflow:auto;border-radius:18px;border:2px solid #FFD38A;background:#fff;box-shadow:0 8px 22px rgba(180,100,20,.12)}
.list table{width:100%;border-collapse:collapse;margin:0;white-space:nowrap}
.list th{position:sticky;top:0;background:linear-gradient(90deg,#FFD166,#FF9F55);color:#5A1F06;padding:12px 14px;text-align:left;border:0}
.list td{padding:10px 14px;border:0;border-bottom:1px solid #FFE9C7;color:#3B1C32}
.list tr:nth-child(even) td{background:#FFF9EC}.list tr:hover td{background:#EEF7DF}
.list td i{display:inline-block;min-width:28px;text-align:center;border-radius:20px;background:#E5F2D0;color:#3F6B1F;font-style:normal;font-weight:800}
.list tr td.bad{background:#FFD9D6!important;color:#8A1C12;font-weight:700}
.list tr td.blank{background:#D6EEFF!important}
.list tr td.ok2{background:#DDF2C8!important;font-weight:700}
.list .none{text-align:center;padding:30px}
.years{background:#E5F2D0;color:#3F6B1F;font-weight:800;border-radius:30px;text-align:center;padding:9px}
.dept{background:linear-gradient(90deg,#558B2F,#7CB342);color:#fff;font-weight:800;font-size:18px;border-radius:12px;padding:8px 16px}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:18px}
[data-testid="stDataFrame"],[data-testid="stDataEditor"]{border:2px solid #FFD38A;border-radius:16px;overflow:hidden}
button[data-baseweb="tab"]{background:#fff!important;border:1.5px solid #FFD38A!important;border-radius:30px!important;padding:6px 18px!important;margin-right:8px}
button[data-baseweb="tab"][aria-selected="true"]{background:#7CB342!important;border-color:#7CB342!important}
button[data-baseweb="tab"][aria-selected="true"] p{color:#fff!important}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none}
.stApp [class*="st-key-on_"] .stButton button{background:linear-gradient(90deg,#7CB342,#558B2F)!important;border:0!important;box-shadow:0 5px 12px rgba(85,139,47,.3)}
.stApp [class*="st-key-on_"] .stButton button p{color:#fff!important}
.stApp [class*="st-key-off_"] .stButton button{background:#FFF3DC!important;border:2px dashed #E59A3C!important}
[class*="st-key-on_p"],[class*="st-key-off_p"]{margin-top:28px}
[data-testid="stDataFrame"]{position:relative}
[data-testid="stDataFrame"]::after{content:"";position:absolute;top:0;left:0;right:0;height:37px;z-index:20;touch-action:pan-y}
.st-key-seltable [data-testid="stDataFrame"]::after{left:46px}  /* "सभी चुनें" वाला box खुला रहे */
.p15h{font-size:20px;font-weight:700;color:#6B1A2E;padding-bottom:8px;border-bottom:4px double #C9A24B;margin:6px 0 14px}
.p15i{background:#EAF3FF;border-radius:10px;padding:14px 16px;color:#14489B;margin-bottom:12px}.p15i code{background:transparent;color:#14489B}
.stApp .st-key-p15tool button[data-testid^="stBaseButton-primary"]{background:#7B2038!important;border-radius:6px!important;box-shadow:none}
.stApp .st-key-p15tool button[data-testid^="stBaseButton-primary"] p{color:#fff!important;font-size:15px}
.hb1,.hb2,.hb3{color:#fff;font-weight:800;border-radius:14px;margin:12px 0 10px;box-shadow:0 8px 22px rgba(26,60,110,.25)}
.hb1{font-size:23px;padding:16px 22px;background:linear-gradient(135deg,#1a3c6e,#2f5fb3 60%,#5b4bdb)}
.hb2{font-size:20px;padding:13px 20px;background:linear-gradient(135deg,#1f4d8f,#3468c4 60%,#6a5be0)}
.hb3{font-size:18px;padding:11px 18px;background:linear-gradient(135deg,#2b5aa8,#4a6fd6 60%,#6a5be0)}
.stApp .list.n5{border-color:#1a3c6e}.stApp .list.n5 th{background:#1a3c6e;color:#fff}
.stApp .list.n5 tr:nth-child(even) td{background:#f1f5fc}
.stApp .st-key-n5 [data-testid="stMetric"]{border-color:#b7c7ee;border-top:5px solid #5b4bdb;background:#eef3ff}
.stApp .st-key-n5 button[data-testid^="stBaseButton-primary"]{background:linear-gradient(135deg,#1a3c6e,#5b4bdb)!important}
.stApp .st-key-n5 button[data-testid^="stBaseButton-primary"] p{color:#fff!important}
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
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
        sheet = writer.sheets["Sheet1"]
        sheet.freeze_panes = "A2"
        if len(df.columns):
            sheet.auto_filter.ref = sheet.dimensions
        for n, col in enumerate(df.columns, 1):
            sheet.cell(1, n).font = Font(bold=True, color="5A1F06")
            sheet.cell(1, n).fill = PatternFill("solid", fgColor="FFD166")
            sheet.column_dimensions[get_column_letter(n)].width = min(max(len(str(col)) + 4, 14), 40)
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
    list_tools(new)


def table(df, limit=300):
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in ["#"] + list(df.columns))
    rows = "".join("<tr><td><i>%d</i></td>%s</tr>" % (n, "".join(f"<td>{html.escape(str(v))}</td>" for v in row))
                   for n, row in enumerate(df.head(limit).fillna("").values.tolist(), 1))
    if not rows:
        rows = f"<tr><td colspan='{len(df.columns) + 1}' class='none'>🌼 अभी कोई रिकॉर्ड नहीं</td></tr>"
    st.markdown(f"<div class='list'><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>", unsafe_allow_html=True)
    st.caption(f"कुल {len(df)} रिकॉर्ड" + (f" · पहले {limit} दिख रहे हैं" if len(df) > limit else ""))
    list_tools(df)


def switch(key, on_text, off_text, default=False):
    """Toggle/checkbox की जगह रंगीन button: दबाने पर on/off बदलता है।"""
    state = "sw_" + key
    value = ss.get(state, default)
    with st.container(key=("on_" if value else "off_") + key):
        if st.button(on_text if value else off_text, key="btn_" + key, use_container_width=True):
            ss[state] = not value
            st.rerun()
    return value


def list_tools(df):
    """हर list के नीचे: Photo column, Print और PDF।"""
    ss["_list_no"] = ss.get("_list_no", 0) + 1
    key = f"{ss.get('page', '')}{ss['_list_no']}"
    if df.empty or not switch("lt" + key, "🖨️ Print / PDF / Photo खुला है, बंद करें", "🖨️ Print / PDF / Photo"):
        return
    df = df.drop(columns=["S.No.", "S. No.", "चुनें", "📷 Photo"], errors="ignore").reset_index(drop=True)
    columns = list(df.columns)
    if len(columns) > 8:
        basic = [c for c in BASIC + ["Subject", "Roll No."] if c in columns] or columns[:7]
        columns = st.multiselect("Print के Column", columns, default=basic, key="ltc" + key) or basic
    view = df[columns].fillna("")
    view.insert(0, "S. No.", range(1, len(view) + 1))
    printed = view.copy()
    if "Application Number" in df.columns:
        if switch("ltp" + key, "📷 Photo column चालू है", "📷 Photo column जोड़ें"):
            printed.insert(1, "Photo", [p or "" for p in student_photos(df["Application Number"], 140)])
    titles = [(college_name(), 22, "#0F2A4A"), (f"{ss.get('page', '')} सूची", 17, "#0F2A4A")]
    page = print_page(printed, titles, len(printed.columns) > 6, 11, "'Mukta', 'Noto Sans Devanagari', sans-serif", 18, college_logo())
    components.html(page, height=460, scrolling=True)  # ऊपर Print और PDF के button
    st.download_button("📥 Excel", excel(view), "list.xlsx", key="ltx" + key)


def page_new():
    with st.form("new", clear_on_submit=False):
        a, b = st.columns(2)
        r = {"Application Number": a.text_input("Application Number *"), "Student Name": b.text_input("Student Name *"),
             "Father Name": a.text_input("Father Name"), "Mother Name": b.text_input("Mother Name"),
             "Date of Birth": a.text_input("Date of Birth (DD-MM-YYYY)"), "Mobile Number": b.text_input("Mobile Number"),
             "Gender": a.selectbox("Gender", ["Male", "Female", "Other"]), "Category": b.selectbox("Category", ["General", "OBC", "SC", "ST"]),
             "Degree": a.text_input("Degree (जैसे B.A.)"), "Branch": b.text_input("Branch / Subject"),
             "Admission Session": a.selectbox("Session", read_json("portal_settings.json").get("sessions", ["2026-27"])),
             "Admission Year": b.selectbox("Admission Year", read_json("portal_settings.json").get("admission_years", ["2026"])), "Current Year": b.selectbox("Year", YEARS),
             "Address": st.text_area("Address")}
        if st.form_submit_button("✅ जमा करें", type="primary", use_container_width=True):
            if add_pending(pd.DataFrame([r])):
                st.success("जमा हो गया। अब 'जाँच व Approve' में देखें।")
            else:
                st.error("नाम व Application Number भरें; यह Number पहले से नहीं होना चाहिए।")


def read_xml_xls(data):
    """Portal की '.xls' फ़ाइल जो असल में Excel 2003 XML होती है।"""
    ns = "{urn:schemas-microsoft-com:office:spreadsheet}"
    table = next(ET.fromstring(data).iter(ns + "Table"))
    rows = []
    for row in table.findall(ns + "Row"):
        values = []
        for cell in row.findall(ns + "Cell"):
            values += [""] * (int(cell.get(ns + "Index", len(values) + 1)) - 1 - len(values))
            d = cell.find(ns + "Data")
            values.append("" if d is None else "".join(d.itertext()).strip())
            values += [""] * int(cell.get(ns + "MergeAcross", 0))
        rows.append(values)
    width = len(rows[0])
    body = [(r + [""] * width)[:width] for r in rows[1:] if any(r)]
    return pd.DataFrame(body, columns=[c.strip() for c in rows[0]])


def tidy(df):
    """column के नाम app के नामों से मिलाएँ (जैसे 'Date Of Birth', 'Email')।"""
    known = {c.lower().rstrip("."): c for c in COLS}
    known["email"] = "Email ID"
    return df.rename(columns=lambda c: known.get(str(c).strip().lower().rstrip("."), str(c).strip())).fillna("")


def read_any(f):
    head = f.read(600)
    f.seek(0)
    if b"urn:schemas-microsoft-com:office:spreadsheet" in head:
        return tidy(read_xml_xls(f.read()))
    return tidy(read_raw(f))


def read_raw(f):
    if f.name.lower().endswith(".csv"):
        return pd.read_csv(f, dtype=str).fillna("")
    try:
        return pd.read_excel(f, dtype=str).fillna("")  # .xlsx और असली .xls (xlrd)
    except Exception:
        # कई portal की ".xls" फ़ाइल असल में HTML table होती है
        f.seek(0)
        return pd.read_html(f, header=0)[0].fillna("").astype(str)


def file_types():
    return read_json("portal_settings.json").get("file_types", FILE_TYPES)


def excel_upload():
    st.caption("P1 की तरह: पहले File Type, Year और Session चुनें, फिर फ़ाइल डालें।")
    ps = read_json("portal_settings.json")
    a, b, c = st.columns(3)
    kind = a.selectbox("📁 File Type", ["-- चुनें --"] + file_types())
    year = b.selectbox("📆 Admission Year", ["-- चुनें --"] + ps.get("admission_years", ["2026"]))
    session = c.selectbox("⏳ Session", ["-- चुनें --"] + ps.get("sessions", ["2026-27"]))
    if "-- चुनें --" in (kind, year, session):
        return st.info("तीनों विकल्प चुनने पर Upload खुलेगा।")
    files = st.file_uploader("1 से 5 फ़ाइलें चुनें (CSV / XLSX / XLS)", type=["csv", "xlsx", "xls"], accept_multiple_files=True)
    if st.button("📤 Upload करके Approval में भेजें", type="primary", disabled=not files or len(files) > 5, use_container_width=True):
        stage, total = load(PENDING), 0
        for f in files:
            try:
                df = read_any(f)
            except Exception as e:
                st.error(f"{f.name}: फ़ाइल पढ़ी नहीं जा सकी ({e})")
                return
            if "Academic Year" not in df.columns:
                df = df.assign(**{"Academic Year": year})
            df = df.assign(**{"Uploaded File Name": f.name, "File Type": kind, "Admission Year": year, "Admission Session": session})
            if "Uploaded File Name" in stage.columns:  # वही फ़ाइल दोबारा हो तो पुरानी की जगह नई
                stage = stage[stage["Uploaded File Name"] != f.name]
            stage = pd.concat([stage, df], ignore_index=True).fillna("")
            total += len(df)
        save(stage, PENDING)
        done(f"{len(files)} फ़ाइल, {total} रिकॉर्ड 'जाँच व Approve' में भेजे गए।")


# ---------- Photo Database ----------
PHOTO_DB = "student_photos.db"


def photo_db():
    con = sqlite3.connect(PHOTO_DB)
    con.execute("CREATE TABLE IF NOT EXISTS photos (app_no TEXT PRIMARY KEY, image BLOB)")
    return con


def data_uri(source, side):
    """तस्वीर को छोटा करके table/print के लिए तैयार करें।"""
    try:
        from PIL import Image, ImageOps
        with Image.open(source) as image:
            image = ImageOps.exif_transpose(image).convert("RGB")  # phone की तिरछी photo सीधी
            image.thumbnail((side, side))
            buf = io.BytesIO()
            image.save(buf, "JPEG", quality=75)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def student_photos(numbers, side=48):
    """हर Application Number की photo (database से, वरना photos/ folder से)।"""
    with contextlib.closing(photo_db()) as con:
        stored = {n for (n,) in con.execute("SELECT app_no FROM photos")}
        folder = {os.path.splitext(n)[0]: n for n in os.listdir("photos")} if os.path.isdir("photos") else {}
        result = []
        for number in (str(n).strip() for n in numbers):
            if number in stored:
                blob = con.execute("SELECT image FROM photos WHERE app_no=?", (number,)).fetchone()[0]
                result.append(data_uri(io.BytesIO(blob), side))
            else:
                result.append(data_uri(os.path.join("photos", folder[number]), side) if number in folder else None)
    return result


ID_COLUMNS = ["Application Number", "Admission Application Number", "Enrollment No.", "Application Enrollment No.",
              "Roll No.", "Unique ID"]


def plain(value):
    """मिलान के लिए '/', '-', space हटाएँ: 'JA/23-037' और 'JA23037' एक ही।"""
    return re.sub(r"[^0-9a-z]", "", str(value).lower())


def photo_names(df):
    """फ़ाइल का नाम -> Application Number. दो students से मिलने वाला नाम छोड़ा जाता है।"""
    found = {}
    for col in ID_COLUMNS:
        if col in df.columns:
            for value, number in zip(df[col], df["Application Number"]):
                if plain(value) and str(number).strip():
                    found.setdefault(plain(value), set()).add(str(number).strip())
    return {key: numbers.pop() for key, numbers in found.items() if len(numbers) == 1}


def save_photos(files, known):
    """Images या ZIP से photos save करें। लौटाता है: (save हुईं, छूटे नाम)।"""
    items = []
    for f in files:
        if f.name.lower().endswith(".zip"):
            with zipfile.ZipFile(f) as z:
                items += [(os.path.basename(n), z.read(n)) for n in z.namelist() if n.lower().endswith((".jpg", ".jpeg", ".png"))]
        else:
            items.append((f.name, f.getvalue()))
    saved, skipped = 0, []
    with contextlib.closing(photo_db()) as con, con:
        for name, raw in items:
            number = known.get(plain(os.path.splitext(name)[0]))
            small = data_uri(io.BytesIO(raw), 400) if number else None
            if not small:
                skipped.append(name)
                continue
            con.execute("INSERT OR REPLACE INTO photos VALUES (?, ?)", (number, base64.b64decode(small.split(",")[1])))
            saved += 1
    return saved, skipped


def photo_upload():
    p15_heading("📷 Photo Upload", "Photo का नाम student का <b>Application No., Enrollment No., Roll No.</b> या <b>Unique ID</b> रखें, जैसे <code>226057241.jpg</code>। "
                "बहुत सारी photo हों तो एक <b>ZIP</b> बनाकर डालें।")
    if "photo_note" in ss:
        st.warning(ss.pop("photo_note"))
    files = st.file_uploader("Photos या ZIP चुनें", type=["jpg", "jpeg", "png", "zip"], accept_multiple_files=True, key="photofiles")
    if st.button("💾 Photos Database में Save करें", type="primary", disabled=not files, use_container_width=True):
        known = photo_names(pd.concat([load(), load(PENDING)], ignore_index=True).fillna(""))
        saved, skipped = save_photos(files, known)
        if skipped:
            ss.photo_note = f"{len(skipped)} photo save नहीं हुईं (नाम नहीं मिला या दो students से मिलता है): " + ", ".join(skipped[:10])
        done(f"{saved} photo save हो गईं।")
    with contextlib.closing(photo_db()) as con:
        rows = con.execute("SELECT app_no, image FROM photos").fetchall()
    st.info(f"Database में अभी {len(rows)} photo हैं।")
    if rows:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for number, image in rows:
                z.writestr(f"{number}.jpg", image)
        time_download("📦 सभी Photo का Backup (ZIP)", buf.getvalue(), "zip", "Admission Master Database Photos")


def page_upload():
    excel_upload()
    st.divider()
    photo_upload()


def is_pg(degree):
    d = str(degree).lower().replace(".", "").replace(" ", "")
    return d.startswith(("m", "pg", "llm", "postgrad"))


def page_approve():
    stage = load(PENDING)
    if stage.empty:
        return st.info("Approval के लिए कोई फ़ाइल बाकी नहीं है।")
    if "Uploaded File Name" not in stage.columns:
        stage["Uploaded File Name"] = ""
    stage["Uploaded File Name"] = stage["Uploaded File Name"].replace("", "Manual Entry")
    name = st.selectbox("📄 फ़ाइल चुनें", list(stage["Uploaded File Name"].unique()))
    data = stage[stage["Uploaded File Name"] == name]
    with st.expander("✂️ Approve से पहले Degree, Branch या Column हटाएँ"):
        no_degree = st.multiselect("ये Degree छोड़ें", sorted(set(data["Degree"]) - {""}))
        no_branch = st.multiselect("ये Branch छोड़ें", sorted(set(data["Branch"]) - {""}))
        no_cols = st.multiselect("ये Column न लें", [c for c in data.columns if c not in ("Application Number", "Student Name", "Uploaded File Name")])
    data = data[~data["Degree"].isin(no_degree) & ~data["Branch"].isin(no_branch)].drop(columns=no_cols)
    data = data.loc[:, (data != "").any()]  # पूरी खाली columns न दिखाएँ
    list_tools(data)
    direct, merge = st.tabs(["✅ सीधे Approve", "🔀 Merge करके Approve"])
    master = load()

    with direct:
        key = data.get("Application Number", pd.Series("", index=data.index)).str.strip()
        fresh = data[(key != "") & ~key.isin(set(master["Application Number"].str.strip())) & ~key.duplicated()]
        pg = fresh.get("Degree", pd.Series("", index=fresh.index)).map(is_pg).astype(bool)
        for tab, part in zip(st.tabs([f"🎓 UG ({(~pg).sum()})", f"📜 PG ({pg.sum()})"]), (fresh[~pg], fresh[pg])):
            with tab:
                table(part[[c for c in BASIC if c in part.columns]], limit=100)
        if len(data) > len(fresh):
            st.warning(f"{len(data) - len(fresh)} रिकॉर्ड पहले से Master में हैं, दोहरे हैं या बिना Application Number के हैं। इनके लिए Merge इस्तेमाल करें।")
        if st.button(f"🚀 {len(fresh)} रिकॉर्ड Approve करें", type="primary", disabled=fresh.empty, use_container_width=True):
            save(pd.concat([master, fresh.assign(Status="Admitted")], ignore_index=True).fillna(""))
            save(stage.drop(fresh.index), PENDING)
            done(f"{len(fresh)} प्रवेश Approve हुए।")

    with merge:
        st.caption("मिलान वाले column से पुराने students ढूँढकर चुने हुए column उनमें भरे जाएँगे।")
        cols = list(data.columns)
        a, b = st.columns(2)
        main_key = a.selectbox("Master का मिलान column", list(master.columns), index=list(master.columns).index("Application Number"))
        file_key = b.selectbox("फ़ाइल का मिलान column", cols, index=cols.index("Application Number") if "Application Number" in cols else 0)
        take = st.multiselect("कौन से column लाने हैं", [c for c in cols if c not in (file_key, "Uploaded File Name")])
        src = data[data[file_key].str.strip() != ""].drop_duplicates(file_key)
        src.index = src[file_key].str.strip()
        keys = master[main_key].str.strip()
        hit = keys.isin(src.index) & (keys != "")
        st.metric("मिले हुए students", int(hit.sum()))
        if hit.any() and take:
            table(master.loc[hit, ["Application Number", "Student Name"]].assign(**{c: keys[hit].map(src[c]) for c in take if c not in ("Application Number", "Student Name")}), limit=100)
        if st.button("🔀 Merge करके Approve करें", type="primary", disabled=not (take and hit.any()), use_container_width=True):
            for c in take:
                new = keys[hit].map(src[c]).fillna("")
                if c not in master.columns:
                    master[c] = ""
                master.loc[new.index[new != ""], c] = new[new != ""]
            save(master)
            save(stage.drop(data.index[data[file_key].str.strip().isin(set(keys[hit]))]), PENDING)
            done(f"{int(hit.sum())} students का data merge हुआ।")

    if switch("del" + name, "✅ पक्का, इस फ़ाइल को हटाना है", "🗑️ फ़ाइल हटाने की पुष्टि करें"):
        if st.button(f"💥 '{name}' हटाएँ", use_container_width=True):
            save(stage[stage["Uploaded File Name"] != name], PENDING)
            done("फ़ाइल हटा दी गई।")


def college_logo():
    """GitHub में रखी 'college logo.jpg/png' फ़ाइल, प्रिंट header के लिए।"""
    name = next((p for p in sorted(os.listdir("."))
                 if p.lower().replace(" ", "").replace("_", "").replace("-", "").startswith("collegelogo")
                 and p.lower().endswith((".png", ".jpg", ".jpeg"))), "")
    if not name:
        return ""
    with open(name, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f"data:image/{'png' if name.lower().endswith('png') else 'jpeg'};base64,{data}"


def print_page(table_df, titles, landscape, size, font, row_height, logo=""):
    """प्रिंट / PDF के लिए पूरा पन्ना: heading हर पेज की table के साथ।"""
    e = lambda v: html.escape(str(v))
    heads = "".join(f"<th>{e(c)}</th>" for c in table_df.columns)
    def cell(c, v):
        if c == "Photo":  # फ़ोटो न हो तो चिपकाने के लिए खाली box
            return f"<td class='c'>{f'<img class=photo src={v}>' if v else '<div class=photo></div>'}</td>"
        return f"<td class='{'c' if c == 'S. No.' or str(v).isdigit() else ''}'>{e(v)}</td>"

    rows = "".join("<tr>" + "".join(cell(c, v) for c, v in zip(table_df.columns, row)) + "</tr>" for row in table_df.values.tolist())
    top = "".join(f"<div style='font-size:{int(s)}px;color:{c};font-weight:700;line-height:1.5'>{e(t)}</div>" for t, s, c in titles if t.strip())
    if logo:  # logo बाईं तरफ़, text बीच में
        top = f"<img class='logo' src='{logo}' alt=''><div class='text'>{top}</div><span class='logo'></span>"
    return f"""<!DOCTYPE html><html><head><meta charset='utf-8'><style>
@page{{size:A4 {'landscape' if landscape else 'portrait'};margin:9mm}}
body{{font-family:{font};margin:0;color:#000;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.photo{{width:55px;height:65px;object-fit:cover;display:inline-block}}div.photo{{border:1px dashed #999}}
.logo{{width:85px;height:85px;object-fit:contain;flex:none}}.text{{flex:1}}
.head{{display:flex;align-items:center;gap:12px;justify-content:center;border:2px solid #0F2A4A;background:#EEF2F8;border-radius:6px;padding:14px;text-align:center;margin-bottom:12px}}
@page{{@bottom-center{{content:"Page No. " counter(page) " / " counter(pages);font-size:10px;font-family:Arial,sans-serif}}}}
table{{width:100%;border-collapse:collapse;font-size:{size}px;margin-top:8px}}
th,td{{border:1px solid #111;vertical-align:top;padding:4px 6px;text-align:left}}th{{background:#f2f2f2;text-align:center}}td{{height:{row_height}px}}td.c{{text-align:center}}
thead{{display:table-header-group}}tr{{page-break-inside:avoid}}
.noprint{{display:flex;gap:10px;flex-wrap:wrap}}button{{flex:1;min-width:200px;padding:13px;font-size:17px;font-weight:700;border:0;border-radius:12px;background:#0F2A4A;color:#fff;margin-bottom:10px;cursor:pointer}}
@media print{{.noprint{{display:none}}}}
</style></head><body><div class="noprint"><button onclick="printList()">🖨️ Print List</button>
<button onclick="printList()">📄 PDF Save करें</button></div>
<script>
function printList() {{
  try {{
    var parent = window.parent.document, frame = parent.createElement('iframe');
    frame.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0';
    parent.body.appendChild(frame);
    var doc = frame.contentWindow.document;
    doc.open(); doc.write('<!DOCTYPE html>' + document.documentElement.outerHTML); doc.close();
    setTimeout(function () {{ frame.contentWindow.focus(); frame.contentWindow.print(); }}, 400);
    setTimeout(function () {{ parent.body.removeChild(frame); }}, 60000);
  }} catch (error) {{ window.focus(); window.print(); }}
}}
</script>
<div class="head">{top}</div>
<table><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table></body></html>"""


def page_list():
    df = load()
    if df.empty:
        return st.info("अभी कोई प्रवेश नहीं है।")
    if "Remark" not in df.columns:
        df["Remark"] = ""
    ps = read_json("portal_settings.json")
    subject = df["Subject"].where(df["Subject"] != "", subject_names(df))
    level = df["Degree"].map(is_pg).map({True: "Post Graduate", False: "Under Graduate"})

    p15_heading("🔍 List के Filter", "जो चाहिए वही चुनें; 'All' का मतलब सभी।")
    a, b, c = st.columns(3)
    year = a.selectbox("1. Admission Year", ["All"] + sorted(set(df["Admission Year"]) - {""}))
    ugpg = b.selectbox("2. UG / PG", ["All", "Under Graduate", "Post Graduate"])
    scope = df.index[((df["Admission Year"] == year) | (year == "All")) & ((level == ugpg) | (ugpg == "All"))]
    sub = c.selectbox("3. Subject", ["All"] + sorted(set(subject[scope]) - {""}))
    keep = df.loc[scope]
    if sub != "All":
        keep = keep[subject[scope] == sub]
    a, b = st.columns(2)
    col = a.selectbox("4. किसी और Column से Filter", ["None"] + list(df.columns))
    extra = ""  # print header की लाइन 5
    if col != "None":
        value = b.selectbox(f"5. '{col}' का मान", ["All"] + sorted(set(keep[col]) - {""}))
        if value != "All":
            keep = keep[keep[col] == value]
            extra = f"{col} :- {value}"
    if switch("paydate", "📆 Payment Date से Filter चालू", "📆 Payment Date से Filter करें"):
        a, b = st.columns(2)
        start, end = a.date_input("कब से"), b.date_input("कब तक")
        paid = pd.to_datetime(keep["Payment Date"], dayfirst=True, errors="coerce", format="mixed")
        keep = keep[(paid >= pd.Timestamp(start)) & (paid <= pd.Timestamp(end))]
    keep = search(keep, "list")

    titles = []
    with st.expander("✍️ प्रिंट हेडर कस्टमाइज़र (Print Header Text Customizer)"):
        college = college_name()
        saved = ps.get("header_lines", {})
        lines = [("1", "लाइन 1 (College का नाम)", college, 22), ("2", "लाइन 2", "प्रवेश सूची", 17),
                 ("ugpg", "लाइन 3 (चुना हुआ UG / PG)", ugpg, 15), ("subject", "लाइन 4 (चुना हुआ Subject)", f"Subject: {sub}", 15),
                 ("extra", "लाइन 5 (दूसरे Column का Filter)", extra, 15),
                 ("3", "अगली line", "", 14), ("4", "आख़िरी line", "", 13)]
        store = {}
        for key, label, default, default_size in lines:
            if (key == "ugpg" and ugpg == "All") or (key == "subject" and sub == "All") or (key == "extra" and not extra):
                continue
            old = saved.get(key if key != "ugpg" else "ugpg" + ugpg, [default, default_size, "#0F2A4A"])
            a, b, c = st.columns([6, 2, 1])
            if key == "1" and (old[0] in ("", "College Name", "Admission Portal") or "Database" in old[0]):
                old = [college, *old[1:]]
            if key in ("subject", "ugpg", "extra"):  # list से चुना UG/PG और Subject अपने आप आए
                old = [default, *old[1:]]
            text = a.text_input(label, old[0], key=f"ph{key}{ugpg if key == 'ugpg' else sub if key == 'subject' else extra if key == 'extra' else ''}")
            size_ = b.number_input("Size", 8, 40, int(old[1]), key="phs" + key)
            colour = c.color_picker("रंग", old[2], key="phc" + key)
            store[key if key != "ugpg" else "ugpg" + ugpg] = [text, int(size_), colour]
            titles.append((text, size_, colour))
        if st.button("Header याद रखें"):
            write_json("portal_settings.json", header_lines={**saved, **store})
            done("Header save हो गया।")

    p15_heading("👁️ Column, क्रम और रूप", "यही चुनाव screen, Excel और Print तीनों पर लागू होता है।")
    basic = ["Application Number", "Student Name", "Father Name", "Mother Name", "Category", "Mobile Number", "Subject", "Remark"]
    columns = st.multiselect("Columns", list(df.columns), default=[c for c in ps.get("print_columns", basic) if c in df.columns], key="pcols")
    columns = columns or ["Application Number", "Student Name"]
    a, b, c = st.columns(3)
    order = a.selectbox("🔀 क्रम", ["Student Name", "Application Number", "Roll No.", "Unique ID", "Subject", "जैसा Data में है"])
    landscape = b.selectbox("🖨️ पन्ना", ["Landscape (आड़ा)", "Portrait (खड़ा)"]).startswith("Land")
    font = c.selectbox("🔤 Font", ["'Mukta', 'Noto Sans Devanagari', sans-serif", "Arial, sans-serif", "'Times New Roman', serif"],
                       format_func=lambda f: f.split(",")[0].strip("'"))
    a, b = st.columns(2)
    size = a.number_input("Font size", 6, 24, 11)
    row_height = b.number_input("Row की ऊँचाई (लिखने की जगह)", 14, 80, 18)
    if "Remark" in columns and not switch("premark", "📝 Remark column Print में आएगा", "📝 Remark column Print में नहीं आएगा", True):
        columns = [c for c in columns if c != "Remark"]

    if order in keep.columns:
        keep = keep.sort_values(order, key=lambda s: s.str.lower(), kind="stable")
    labels = ps.get("print_labels", {})
    with st.expander("🔤 Column के छपने वाले नाम बदलें"):
        names = st.data_editor(pd.DataFrame({"Column": columns, "छपने वाला नाम": [labels.get(c, c) for c in columns]}),
                               disabled=["Column"], hide_index=True, use_container_width=True, key="plabels")
        if st.button("नाम और Columns याद रखें"):
            write_json("portal_settings.json", print_labels={**labels, **dict(zip(names["Column"], names["छपने वाला नाम"]))},
                       print_columns=columns)
            done("नाम और columns save हो गए।")
    with st.expander("📝 Remark लिखें"):
        notes = st.data_editor(keep[["Application Number", "Student Name", "Remark"]], disabled=["Application Number", "Student Name"],
                               hide_index=True, use_container_width=True, key=f"rem{hash(tuple(keep.index))}")
        if st.button("💾 Remark Save करें", type="primary"):
            df.loc[notes.index, "Remark"] = notes["Remark"].fillna("")
            save(df)
            done("Remark save हो गए।")

    view = keep.assign(Subject=subject[keep.index])[columns].rename(columns=labels)
    view.insert(0, "S. No.", range(1, len(view) + 1))
    st.success(f"सूची में {len(view)} students")
    with_photo = switch("photo", "📷 Photo column चालू है", "📷 Photo column जोड़ें")
    if with_photo:
        st.caption("Photo डालने के लिए: Excel Upload → 📷 Photo Upload")
    logo = college_logo()
    if not logo:
        st.warning("Header में college logo के लिए GitHub में 'college logo.jpg' फ़ाइल app.py के साथ रखें।")
    printed = view.copy()
    if with_photo:
        printed.insert(1, "Photo", [p or "" for p in student_photos(df.loc[keep.index, "Application Number"], 140)])
    page = print_page(printed, titles, landscape, int(size), font, int(row_height), logo)
    components.html(page, height=560, scrolling=True)
    a, b = st.columns(2)
    a.download_button("📥 Excel", excel(view), "admission_list.xlsx", use_container_width=True)
    b.download_button("📄 Print File (HTML)", page.encode("utf-8"), "admission_list.html", use_container_width=True)


def number_print(col, only_filled=False):
    """Print सूची (photo column के साथ); only_filled: सिर्फ़ जिनमें col भरा है।"""
    df = load()
    if df.empty:
        return st.info("अभी कोई प्रवेश नहीं है।")
    subject = df["Subject"].where(df["Subject"] != "", subject_names(df))
    a, b, c = st.columns(3)
    if only_filled:
        df = df[df[col].str.strip() != ""]
        if df.empty:
            return st.info(f"अभी किसी student के {col} column में कुछ नहीं लिखा है।")
        subject = subject[df.index]
        state = a.selectbox(col, ["सभी"] + sorted(set(df[col])), key="np_state" + col)
    else:
        state = a.selectbox("कौन से students", ["सभी", f"{col} वाले", f"बिना {col} वाले"], key="np_state" + col)
    ugpg = b.selectbox("UG / PG", ["All", "Under Graduate", "Post Graduate"], key="np_level" + col)
    pg = df["Degree"].map(is_pg).astype(bool)
    keep = df if ugpg == "All" else df[pg == (ugpg == "Post Graduate")]
    sub = c.selectbox("Subject", ["All"] + sorted(set(subject[keep.index]) - {""}), key="np_sub" + col)
    if sub != "All":
        keep = keep[subject[keep.index] == sub]
    if state != "सभी":
        keep = keep[keep[col] == state] if only_filled else keep[(keep[col].str.strip() != "") == (state == f"{col} वाले")]
    keep = search(keep, "np_q" + col).sort_values([col, "Student Name"], kind="stable")

    basic = [col, "Application Number", "Student Name", "Father Name", "Subject"] + (["Payment Date"] if only_filled else [])
    columns = st.multiselect("Columns", list(df.columns), default=basic, key="np_cols" + col) or basic
    a, b = st.columns(2)
    with a:
        with_photo = switch("np_photo" + col, "📷 Photo column चालू है", "📷 Photo column जोड़ें")
    landscape = b.selectbox("🖨️ पन्ना", ["Portrait (खड़ा)", "Landscape (आड़ा)"], key="np_page" + col).startswith("Land")

    view = keep.assign(Subject=subject[keep.index])[columns]
    view.insert(0, "S. No.", range(1, len(view) + 1))
    printed = view.copy()
    if with_photo:
        printed.insert(1, "Photo", [p or "" for p in student_photos(keep["Application Number"], 140)])
    titles = [(college_name(), 22, "#0F2A4A"), ("Scholarship सूची" if only_filled else f"{col} सूची", 17, "#0F2A4A")]
    titles += [(ugpg, 15, "#0F2A4A")] if ugpg != "All" else []
    titles += [(f"Subject: {sub}", 15, "#0F2A4A")] if sub != "All" else []
    titles += [(f"{col} :- {state}", 15, "#0F2A4A")] if only_filled and state != "सभी" else []
    st.success(f"सूची में {len(view)} students")
    page = print_page(printed, titles, landscape, 11, "'Mukta', 'Noto Sans Devanagari', sans-serif", 18, college_logo())
    components.html(page, height=520, scrolling=True)  # ऊपर Print और PDF के button
    a, b = st.columns(2)
    a.download_button("📥 Excel", excel(view), "number_list.xlsx", use_container_width=True, key="np_x" + col)
    b.download_button("📄 Print File (HTML)", page.encode("utf-8"), "number_list.html", use_container_width=True, key="np_h" + col)


def page_number(col):
    number_print(col)
    st.divider()
    if switch("issue" + col, f"🔢 {col} जारी करने वाला हिस्सा खुला है", f"🔢 {col} जारी करना हो तो खोलें"):
        issue_number(col)


def issue_number(col):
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
    table(blank[BASIC].assign(**{col: numbers}))
    if st.button(f"✅ {col} जारी करें", type="primary", disabled=blank.empty):
        df.loc[blank.index, col] = numbers
        save(df)
        done(f"{len(numbers)} {col} जारी हुए।")


def page_scholarship():
    number_print("Scholarship Name", only_filled=True)
    st.divider()
    if switch("schedit", "✍️ Scholarship भरने वाला हिस्सा खुला है", "✍️ Scholarship का नाम भरना हो तो खोलें"):
        edit_marks(["Scholarship Name", "Payment Date"], "sch")


def page_promotion():
    df = load()
    a, b = st.columns(2)
    degree = a.selectbox("Degree", sorted(set(df["Degree"]) - {""}))
    year = b.selectbox("अभी का Year", YEARS[:-1])
    group = df[(df["Degree"] == degree) & (df["Current Year"] == year)]
    table(group[BASIC + ["Result Status"]])
    passed = group[group["Result Status"] == "Pass"]
    nxt = YEARS[YEARS.index(year) + 1]
    if st.button(f"⬆️ {len(passed)} Pass students को {nxt} में भेजें", type="primary", disabled=passed.empty):
        df.loc[passed.index, ["Current Year", "Promotion Status", "Result Status"]] = [nxt, "Promoted", ""]
        save(df)
        done("Promotion हो गया।")


# ---------- CCE (पुराने P7 के काम) ----------
# ---------- पुराने P7 की Foil Sheets (code जस का तस) ----------
PRINT_FONT_FAMILIES = {
    "Arial (Default)": "Arial, sans-serif",
    "Times New Roman": "Times New Roman, Times, serif",
    "Calibri": "Calibri, Arial, sans-serif",
    "Verdana": "Verdana, Geneva, sans-serif",
    "Tahoma": "Tahoma, Geneva, sans-serif",
    "Mangal (हिंदी)": "Mangal, Noto Sans Devanagari, Nirmala UI, Arial, sans-serif",
    "Courier New": "Courier New, monospace",
}


def p7_foil(master):
    live = master.copy()
    if True:
        if True:
            if True:
                p7_authorized_db = live
                # आपके द्वारा मांगे गए सटीक 22 कॉलम का फ़्रेमवर्क
                cce_requested_cols = [
                    "Admission Year", "Admission Session", "Eligibility Name", "Admission Application Number", 
                    "Admission Date", "Unique ID", "Roll No.", "Application Enrollment No.", "Enrollment No.", 
                    "Student Name", "Father Name", "Mother Name", "Date of Birth", "Category", "Subject",
                    "Branch", "Minor Subjects", "Vocational Subjects", "MDC Subjects", "PW/Ap/CE Subjects",
                    "Duration", "Mobile Number", "Email ID", "Address", "Current Year", "Status",
                    "CCE Marks Obtained", "CCE Attendance Status"
                ]

                # स्पेलिंग्स और विसंगतियों को ठीक करने के लिए ट्रांसलेशन मैप
                column_mapping_fixes = {
                    "Unique Id": "Unique ID", "Student Abc Id": "Unique ID", "Unique ID": "Unique ID",
                    "Date Of Birth": "Date of Birth", "Date of Birth": "Date of Birth",
                    "Duretion": "Duration", "Duration": "Duration",
                    "Email Id": "Email ID", "Email ID": "Email ID", 
                    "Year": "Current Year", "Current Year": "Current Year",
                    "Application Number": "Admission Application Number", "Admission Application Number": "Admission Application Number",
                    "Enrollment No": "Enrollment No.", "Enrollment No.": "Enrollment No."
                }
                
                filtered_cce = p7_authorized_db.copy()
                filtered_cce = filtered_cce.rename(columns=column_mapping_fixes)

                if "Application Number" in filtered_cce.columns and "Admission Application Number" not in filtered_cce.columns:
                    filtered_cce["Admission Application Number"] = filtered_cce["Application Number"]
                if "Year" in filtered_cce.columns and "Current Year" not in filtered_cce.columns:
                    filtered_cce["Current Year"] = filtered_cce["Year"]

                for col in cce_requested_cols:
                    if col not in filtered_cce.columns: 
                        filtered_cce[col] = ""
                
                # केवल वही 22 कॉलम छाँटें
                render_df = filtered_cce[cce_requested_cols].copy()
                render_df = render_df.loc[:, ~render_df.columns.duplicated()].copy()

                # 🎓 render_df me "Degree" column nahi hota, isliye Format 4 ke Degree filter ke liye alag se bacha ke rakho
                _fc_unique = filtered_cce.loc[:, ~filtered_cce.columns.duplicated()]
                if "Degree" in _fc_unique.columns:
                    p7_degree_series = _fc_unique["Degree"].reindex(render_df.index)
                else:
                    p7_degree_series = pd.Series("", index=render_df.index)
                
                # डिस्प्ले रीनेम मैप
                display_rename_map = {
                    "Unique ID": "Unique Id",
                    "Email ID": "Email Id",
                    "Duration": "Duretion",
                    "Current Year": "Year"
                }
                render_df = render_df.rename(columns=display_rename_map)
                
                if "S. No." in render_df.columns: 
                    render_df = render_df.drop(columns=["S. No."])
                render_df.insert(0, "S. No.", range(1, len(render_df) + 1))
                

                st.markdown('<div class="print-hide">', unsafe_allow_html=True)
                st.subheader("📄 2. Generate University Official Blank Foil Sheets")
                
                foil_format_type = st.selectbox(
                    "📄 Select Foil Format Type:",
                    options=[
                        "University Official Blank Foil Sheets (Side-by-Side)",
                        "CCE Mark Entry (Detailed Marks View)",
                        "CCE List (Internal Evaluation - Multi Paper)",
                        "CCE List - Signature Format (CCE-1 to CCE-4 + Total)"
                    ],
                    key="p7_foil_format_type_selector"
                )
                p7_is_sig_format = (foil_format_type == "CCE List - Signature Format (CCE-1 to CCE-4 + Total)")

                # 🔠 Font Resize — sabhi 4 print formats ke table/data text par lagu hota hai
                p7_font_scale = st.number_input(
                    "🔠 Print Font Size (%) — 100% = default size:",
                    min_value=60, max_value=160, value=int(st.session_state.get("p7_print_font_scale", 100)),
                    step=5, key="p7_print_font_scale"
                )
                _p7fs = lambda px: round(px * p7_font_scale / 100.0, 1)
                p7_font_choice = st.selectbox("🔤 Table Text Font Family:", list(PRINT_FONT_FAMILIES.keys()), key="p7_print_font_family")
                p7_ff = PRINT_FONT_FAMILIES[p7_font_choice]

                # 🆕 Format 4: sab se pehle Degree puchho (Class Line me aayega)
                p7_sig_class_line = ""
                p7_sig_paper_line = ""
                if p7_is_sig_format:
                    p7_sig_degree_choice = st.selectbox(
                        "🎓 Degree चुनें (Class Line में आएगा):",
                        options=["B. SC.", "B. A.", "B. COM.", "M. SC.", "M. A.", "M. COM.", "BBA", "BCA", "Other (खुद लिखें)"],
                        key="p7_sig_degree_choice"
                    )
                    if p7_sig_degree_choice.startswith("Other"):
                        p7_sig_class_line = st.text_input("✍️ Degree खुद लिखें:", key="p7_sig_degree_custom").strip()
                    else:
                        p7_sig_class_line = p7_sig_degree_choice

                # 🎓 Degree ke hisab se list chhantne ke helper (Format 4)
                import re as _re_deg
                def _p7_degree_key(raw):
                    n = _re_deg.sub(r"[^a-z]", "", str(raw).lower())
                    if not n or n == "nan":
                        return ""
                    long_names = [
                        ("bachelorofscience", "bsc"), ("bachelorofarts", "ba"), ("bachelorofcommerce", "bcom"),
                        ("bachelorofbusiness", "bba"), ("bachelorofcomputer", "bca"),
                        ("masterofscience", "msc"), ("masterofarts", "ma"), ("masterofcommerce", "mcom"),
                    ]
                    for _full, _k in long_names:
                        if n.startswith(_full):
                            return _k
                    for _k in ("bsc", "bcom", "bba", "bca", "msc", "mcom", "ba", "ma"):
                        if n.startswith(_k):
                            return _k
                    return ""

                def _p7_deg_keys(df_in):
                    # Degree column se key nikalo; khali/na-pehchani ho to Subject column ("M.Sc. (Chemistry)") se
                    src = p7_degree_series.reindex(df_in.index).fillna("").astype(str)
                    keys = src.map(_p7_degree_key)
                    if "Subject" in df_in.columns:
                        _sk = df_in["Subject"].fillna("").astype(str).map(_p7_degree_key)
                        keys = keys.where(keys != "", _sk)
                    return keys

                def _p7_apply_degree(df_in, key):
                    if not key:
                        return df_in
                    _keys = _p7_deg_keys(df_in)
                    if not (_keys != "").any():
                        return df_in   # data me Degree pehchana nahi gaya => filter nahi lagega
                    return df_in[_keys == key]

                p7_deg_key = _p7_degree_key(p7_sig_class_line) if p7_is_sig_format else ""
                p7_deg_df = _p7_apply_degree(render_df, p7_deg_key) if p7_is_sig_format else render_df
                if p7_is_sig_format and p7_deg_key:
                    if (_p7_deg_keys(render_df) != "").any():
                        st.caption(f"🎓 {p7_sig_class_line} के कुल {len(p7_deg_df)} students मिले (बाकी degrees की list नहीं आएगी)")
                    else:
                        st.warning("⚠️ Data में Degree पहचानी नहीं गई, इसलिए Degree filter नहीं लग पाया — सभी degrees के students दिखेंगे।")

                # 🟢 P7: Subject Filter se pehle "Column Scroll List" — user pehle yeh chunega
                # ki kis column (Subject / Branch / Minor Subjects / MDC Subjects /
                # Vocational Subjects / PW/Ap/CE Subjects) ke aadhar par filter karna hai,
                # us column ke unique values ki list neeche dropdown me aa jaayegi.
                p7_filter_column_options = [
                    "Subject", "Branch", "Minor Subjects", "Vocational Subjects",
                    "MDC Subjects", "PW/Ap/CE Subjects"
                ]
                # UG degree (B.A./B.Sc./B.Com./BBA/BCA) => Branch/Minor/MDC/Vocational/PW-Ap-CE ; PG degree (M.A./M.Sc./M.Com.) => sirf Subject
                if p7_is_sig_format and p7_deg_key in ("ba", "bsc", "bcom", "bba", "bca"):
                    p7_filter_column_options = [c for c in p7_filter_column_options if c != "Subject"]
                elif p7_is_sig_format and p7_deg_key in ("ma", "msc", "mcom"):
                    p7_filter_column_options = ["Subject"]
                p7_available_filter_columns = [c for c in p7_filter_column_options if c in render_df.columns]
                if not p7_available_filter_columns:
                    p7_available_filter_columns = ["Subject"]

                selected_filter_column = st.selectbox(
                    "🗂️ Select Column to Filter By (Subject / Branch / Minor / MDC / Vocational / PW-Ap-CE):",
                    options=p7_available_filter_columns,
                    format_func=lambda c: "Branch (Major)" if c == "Branch" else c,
                    key="p7_foil_filter_column_select"
                )

                col_p7_1, col_p7_2 = st.columns(2)
                with col_p7_1:
                    if selected_filter_column in p7_deg_df.columns:
                        unique_subjects = sorted(list(set(p7_deg_df[selected_filter_column].dropna().astype(str).str.strip())))
                    else:
                        unique_subjects = []
                    selected_subject = st.selectbox(f"📚 Select {'Branch (Major)' if selected_filter_column == 'Branch' else selected_filter_column} Filter:", options=["All Subjects"] + [s for s in unique_subjects if s != ""], key="p7_foil_subject_filter")
                with col_p7_2:
                    custom_year_options = [
                        "All Years", "1st Sem.", "2nd Sem.", "3rd Sem.", "4th Sem.", "5th Sem.", "6th Sem.", 
                        "7th Sem.", "8th Sem.", "9th Sem.", "10th Sem.", "11th Sem.", "12th Sem.",
                        "1st Year", "2nd Year", "3rd Year", "4th Year", "5th Year", "6th Year"
                    ]
                    chosen_option = st.selectbox("📅 Select Semester / Year Scope:", options=custom_year_options, key="p7_foil_year_filter")
                    
                # 🆕 Format 4: Paper Line — chune hue Column ke hisab se scroll list (Major - I, II, III / Minor - I, II ...)
                if p7_is_sig_format:
                    # ✏️ yahan list badal sakte hain: {column: (prefix, [paper numbers])}
                    p7_paper_kind_map = {
                        "Branch": ("MAJOR", ["I", "II", "III"]),
                        "Minor Subjects": ("MINOR", ["I", "II"]),
                        "MDC Subjects": ("MDC", []),
                        "Vocational Subjects": ("VOCATIONAL", []),
                        "PW/Ap/CE Subjects": ("PW/Ap/CE Subjects", []),
                    }
                    _kind, _nums = p7_paper_kind_map.get(selected_filter_column, ("", []))
                    _auto_opt = "Auto (बिना Paper No.)"
                    _custom_opt = "Custom (खुद लिखें)"
                    if _nums:
                        _paper_opts = [_auto_opt] + [f"{_kind} - {n}" for n in _nums] + [_custom_opt]
                    elif _kind:
                        _paper_opts = [_kind, _custom_opt]  # bina number wali list (MDC / VOCATIONAL / PW/Ap/CE Subjects)
                    else:
                        _paper_opts = [_auto_opt, _custom_opt]
                    _paper_pick = st.selectbox(
                        "📘 Paper Line चुनें:",
                        options=_paper_opts,
                        key=f"p7_sig_paper_sel_{selected_filter_column}"
                    )
                    if _paper_pick == _custom_opt:
                        p7_sig_paper_line = st.text_input(
                            "✍️ Paper Line खुद लिखें (जैसे: MAJOR - III ( CHEMISTRY )):",
                            key="p7_sig_paper_line"
                        ).strip()
                    elif _paper_pick == _auto_opt:
                        p7_sig_paper_line = ""
                    else:
                        _sub_part = "" if selected_subject == "All Subjects" else f" ( {selected_subject.upper()} )"
                        p7_sig_paper_line = f"{_paper_pick}{_sub_part}"

                max_marks = "20"

                if st.button("🔄 Generate Foil Sheet Now", type="primary", use_container_width=True, key="p7_foil_generate_btn"):
                    st.session_state.cce_foil_generated = True
                st.markdown('</div>', unsafe_allow_html=True)
                        
                if st.session_state.get("cce_foil_generated", False):
                    foil_data_df = render_df.copy()
                    if p7_is_sig_format:
                        foil_data_df = _p7_apply_degree(foil_data_df, p7_deg_key).copy()
                    
                    # 📚 सेमेस्टर-टू-ईयर लाइव मैपिंग इंजन
                    sem_to_year_map = {
                        "1st Sem.": "1st Year", "2nd Sem.": "1st Year",
                        "3rd Sem.": "2nd Year", "4th Sem.": "2nd Year",
                        "5th Sem.": "3rd Year", "6th Sem.": "3rd Year",
                        "7th Sem.": "4th Year", "8th Sem.": "4th Year",
                        "9th Sem.": "5th Year", "10th Sem.": "5th Year",
                        "11th Sem.": "6th Year", "12th Sem.": "6th Year"
                    }
                    target_db_year = sem_to_year_map.get(chosen_option, chosen_option)
                    
                    # 1. पहले चुने गए Column (Subject / Branch / Minor / MDC / Vocational / PW-Ap-CE) के आधार पर फ़िल्टर करें
                    if selected_subject != "All Subjects" and selected_filter_column in foil_data_df.columns:
                        foil_data_df = foil_data_df[foil_data_df[selected_filter_column].astype(str).str.strip() == selected_subject]
                    
                    # 🟢 2. Semester / Year Scope के आधार पर फ़िल्टर करें
                    # 🟢 Fix: पहले यहाँ "Year == साल" के साथ "Status == 'Regular Student'" (exact match)
                    # की भी जरूरत पड़ती थी, और EX-STUDENT वाली condition कभी सही मैच ही नहीं करती थी
                    # (EX-STUDENT का Year हमेशा सीधा "EX-STUDENT" सेट होता है, "2nd Year" जैसा नहीं) —
                    # यही वजह थी कि P10 जैसा ही यह Semester/Year Scope सिस्टम भी काम नहीं कर रहा था।
                    # अब सीधा सिर्फ "Year" कॉलम से मैच किया जाता है।
                    if chosen_option != "All Years":
                        foil_data_df = foil_data_df[
                            foil_data_df["Year"].astype(str).str.strip().str.upper() ==
                            str(target_db_year).strip().upper()
                        ]
                    
                    # 🆕 Asli Roll No. pehle hi bacha lo (Signature Format me khali roll khali hi dikhega)
                    if "Roll No." in foil_data_df.columns:
                        foil_data_df["_orig_roll"] = foil_data_df["Roll No."].fillna("").astype(str).str.strip().replace({"nan": "", "None": ""})
                    else:
                        foil_data_df["_orig_roll"] = ""

                    # 🟢 3. रोल नंबर खाली होने पर स्टूडेंट नेम रिप्लेसमेंट नियम (ONLY FOR 1st YEAR FILTER)
                    if not foil_data_df.empty and "Roll No." in foil_data_df.columns:
                        def apply_roll_name_rule(row):
                            roll_val = str(row.get("Roll No.", "")).strip()
                            is_in_first_year_scope = (target_db_year == "1st Year")
                            
                            if is_in_first_year_scope and (roll_val == "" or roll_val.lower() == "nan"):
                                return str(row.get("Student Name", "")).strip().upper()
                            return roll_val

                        foil_data_df["Roll No."] = foil_data_df.apply(apply_roll_name_rule, axis=1)

                    # 🔢 4. शॉर्टिंग इंजन: नाम और रोल नंबर दोनों को वर्णानुक्रम/बढ़ते क्रम में व्यवस्थित रखना
                    if not foil_data_df.empty and "Roll No." in foil_data_df.columns:
                        foil_data_df["_sort_key"] = pd.to_numeric(foil_data_df["Roll No."], errors='coerce')
                        foil_data_df = foil_data_df.sort_values(
                            by=["_sort_key", "Roll No."], 
                            ascending=[True, True]
                        ).drop(columns=["_sort_key"]).reset_index(drop=True)
                        
                    records_list = foil_data_df.to_dict(orient="records")

                    if len(records_list) == 0:
                        st.warning(f"🔍 चयनित {selected_filter_column} और '{chosen_option}' ({target_db_year}) के आधार पर कोई डेटा नहीं मिला।")
                    else:
                        def num_to_words(m_str):
                            m_str = str(m_str).strip()
                            if not m_str or m_str.lower() == "nan": return ""
                            words_dict = {
                                "0": "ZERO", "1": "ONE", "2": "TWO", "3": "THREE", "4": "FOUR", "5": "FIVE",
                                "6": "SIX", "7": "SEVEN", "8": "EIGHT", "9": "NINE", "10": "TEN",
                                "11": "ELEVEN", "12": "TWELVE", "13": "THIRTEEN", "14": "FOURTEEN", "15": "FIFTEEN",
                                "16": "SIXTEEN", "17": "SEVENTEEN", "18": "EIGHTEEN", "19": "NINETEEN", "20": "TWENTY"
                            }
                            return words_dict.get(m_str, m_str) + " ONLY"

                        # --- फ़ॉर्मेट 1: Standard Side-By-Side Blank Foil (Vertical Half-Split Pagination) ---
                        if foil_format_type == "University Official Blank Foil Sheets (Side-by-Side)":
                            
                            chunk_size = 35 # प्रति फॉयल ब्लॉक की सटीक रोल नंबर सीमा
                            total_students = len(records_list)
                            
                            # 🟢 चेक करें कि क्या लिस्ट में वास्तव में किसी छात्र का नाम रोल नंबर वाले कॉलम में आया है
                            # यदि कोई रोल नंबर खाली था और उसकी जगह टेक्स्ट (नाम) आया है, तो यह True हो जाएगा
                            has_names_in_roll_col = any(not str(row.get("Roll No.", "")).strip().isdigit() for row in records_list if str(row.get("Roll No.", "")).strip() != "")
                            
                            # 🟢 यदि नाम आया है तभी हेडर "Roll No./ Student Name" होगा, अन्यथा केवल "Roll No." रहेगा
                            column_header_text = "Roll No./ Student Name" if has_names_in_roll_col else "Roll No."
                            
                            # 🎯 ड्रॉपडाउन विकल्प के टेक्स्ट को कस्टमाइज़ करने का आंतरिक इंजन
                            def format_scope_label(raw_opt):
                                raw_str = str(raw_opt).strip().lower()
                                if "sem" in raw_str:
                                    num_part = raw_str.split("sem")[0].strip()
                                    return f"{num_part} Sem."
                                elif "year" in raw_str:
                                    num_part = raw_str.split("year")[0].strip()
                                    return f"{num_part} Year"
                                return raw_opt

                            formatted_scope = format_scope_label(chosen_option)
                            
                            # 🔄 कुल छात्रों की संख्या के आधार पर आवश्यक कुल पेजों की गणना (Vertical Split Logic)
                            import math
                            total_pages_needed = math.ceil(total_students / (chunk_size * 2))
                            if total_pages_needed == 0:
                                total_pages_needed = 1
                                
                            half_total_capacity = total_pages_needed * chunk_size
                            left_side_students = records_list[0:half_total_capacity]
                            right_side_students = records_list[half_total_capacity:]
                            
                            pages_html = ""
                            
                            # प्रत्येक लूप एक पूरा A4 पेज (बायां + दायां ब्लॉक) जनरेट करेगा
                            for p_num in range(total_pages_needed):
                                
                                # ⬅️ वर्तमान पेज का बायां हिस्सा (Left Side Vertical Slice)
                                l_start = p_num * chunk_size
                                l_end = l_start + chunk_size
                                current_left_chunk = left_side_students[l_start:l_end]
                                
                                # ➡️ वर्तमान पेज का दायां हिस्सा (Right Side Vertical Slice)
                                r_start = p_num * chunk_size
                                r_end = r_start + chunk_size
                                current_right_chunk = right_side_students[r_start:r_end]
                                
                                # 🛠️ फंक्शन: सिंगल ब्लॉक (लेफ्ट या राइट) की टेबल रो रेंडर करना
                                def generate_vertical_rows(absolute_start_idx, data_subset):
                                    html_rows = ""
                                    for i in range(chunk_size):
                                        if i < len(data_subset):
                                            row = data_subset[i]
                                            roll_no = str(row.get("Roll No.", "")).strip()
                                            s_no = absolute_start_idx + i + 1
                                        else:
                                            # खाली रो ताकि टेबल का ढांचा (Height) छोटा-बड़ा न हो
                                            roll_no = "&nbsp;"
                                            s_no = absolute_start_idx + i + 1
                                            
                                        # 🟢 डायनेमिक स्टाइलिंग इंजन: 
                                        # यदि शुद्ध नंबर (Roll No) है, तो Center align रहेगा।
                                        # यदि रोल नंबर गायब है और नाम आया है, तो Left align हो जाएगा।
                                        is_numeric_roll = roll_no.isdigit() or roll_no == "&nbsp;"
                                        
                                        if is_numeric_roll:
                                            td_style = f"font-family: {p7_ff}; font-size: {_p7fs(11)}px; text-align: center; letter-spacing: 0.5px; padding: 4px 2px;"
                                        else:
                                            td_style = f"font-family: {p7_ff}; font-size: {_p7fs(10)}px; text-align: left !important; padding: 4px 2px 4px 6px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 140px; letter-spacing: 0px;"
                                            
                                        html_rows += f"""
                                        <tr>
                                            <td style='border: 1px solid #000; padding: 4px; font-weight: bold; text-align: center;'>{s_no}</td>
                                            <td style='border: 1px solid #000; {td_style}'>{roll_no}</td>
                                            <td style='border: 1px solid #000; padding: 4px;'>&nbsp;</td>
                                            <td style='border: 1px solid #000; padding: 4px;'>&nbsp;</td>
                                        </tr>
                                        """
                                    return html_rows

                                # 📄 सिंगल A4 पेज टेम्पलेट विथ कस्टमाइज्ड वर्टिकल अलाइनमेंट रूल्स
                                pages_html += f"""
                                <div class='a4-page-wrapper' style='page-break-after: always; box-sizing: border-box; width: 100%; display: flex; justify-content: space-between; gap: 2%; margin-bottom: 30px; background: #fff;'>
                                    
                                    <!-- ⬅️ लेफ्ट फॉयल ब्लॉक -->
                                    <div class='foil-block' style='width: 49%; border: 1px solid #000; padding: 12px; box-sizing: border-box; display: flex; flex-direction: column;'>
                                        <div class='top-meta' style='display: flex; flex-direction: column; align-items: flex-end; font-size: 11px; font-weight: bold; margin-bottom: 5px; width: 100%; text-align: right;'>
                                            <div style='margin-bottom: 2px;'>Paper Code...................</div>
                                            <div>Bundle No.....................</div>
                                        </div>
                                        <div class='header-block' style='text-align: center; border-top: 1.5px solid #000; border-bottom: 1.5px solid #000; padding-top: 6px; padding-bottom: 6px; margin-top: 5px; margin-bottom: 8px;'>
                                            <h2 style='margin: 0; font-size: 16px; font-weight: bold;'>GOVT. K.R.G. POST-GRADUATE AUTONOMOUS COLLEGE, GWALIOR (M.P.)</h2>
                                        </div>
                                        <div class='info-row' style='display: flex; justify-content: space-between; font-size: 11px; font-weight: bold; border-bottom: 1px solid #000; padding-bottom: 4px; margin-bottom: 4px;'>
                                            <span>Examination :- CCE</span>
                                            <span>{selected_subject.upper()} {formatted_scope}</span>
                                        </div>
                                        <div class='info-row' style='font-size: 11px; font-weight: bold; border-bottom: 1px solid #000; padding-bottom: 4px; margin-bottom: 4px; display: flex; justify-content: space-between;'>
                                            <span>Subject: ..........................</span>
                                            <span>Paper: ............................</span>                                            
                                        </div>
                                        <div class='info-row' style='display: flex; justify-content: space-between; font-size: 11px; font-weight: bold; border-bottom: 1px solid #000; padding-bottom: 4px; margin-bottom: 4px;'>
                                            <span>Maximum Marks: ........................</span>
                                            <span>Min Pass Marks: ............</span>
                                        </div>
                                        <div class='foil-label' style='text-align: center; font-weight: bold; font-size: 12px; margin-bottom: 5px; letter-spacing: 2px;'>FOIL</div>
                                        <table style='width: 100%; border-collapse: collapse; font-family: {p7_ff}; font-size: {_p7fs(10)}px; margin-bottom: 8px;'>
                                            <thead>
                                                <tr>
                                                    <th colspan='2' style='border: 1px solid #000; text-align: center; font-weight: bold; padding: 2px;'>1</th>
                                                    <th colspan='2' style='border: 1px solid #000; text-align: center; font-weight: bold; padding: 2px;'>2</th>
                                                </tr>
                                                <tr>
                                                    <th rowspan='2' style='border: 1px solid #000; text-align: center; width: 15%; padding: 2px;'>Code No.</th>
                                                    <th rowspan='2' style='border: 1px solid #000; text-align: center; width: 35%; padding: 2px;'>{column_header_text}</th>
                                                    <th colspan='2' style='border: 1px solid #000; text-align: center; padding: 2px;'>Marks Obtained</th>
                                                </tr>
                                                <tr>
                                                    <th style='border: 1px solid #000; text-align: center; width: 20%; padding: 2px;'>In Fig</th>
                                                    <th style='border: 1px solid #000; text-align: center; width: 30%; padding: 2px;'>In Words</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {generate_vertical_rows(l_start, current_left_chunk)}
                                            </tbody>
                                        </table>
                                        <div class='note-box' style='border: 1px solid #000; padding: 5px; font-size: 9px; line-height: 1.2; margin-bottom: 10px; text-align: justify;'>
                                            <b>Note:</b> Roll Number and Marks awarded to the candidate may be entered under respective columns very carefully. Marks and Roll Number should be legible.
                                        </div>
                                        <div class='footer-sign' style='font-size: 10px; line-height: 1.6; font-weight: bold;'>
                                            <div>Signature of Examiner........................................................</div>
                                            <div>Name of Examiner...........................................................</div>
                                            <div style='display: flex; justify-content: space-between; margin-top: 3px;'>
                                                <span>Place............................................</span>
                                                <span style='padding: 2px; font-size: 9px;'>Date: ____/____/________</span>
                                            </div>
                                        </div>
                                    </div>

                                    <!-- ➡️ राइट फॉयल ब्लॉक (वर्टिकल क्रम में लेफ्ट साइड की पूरी सिरीज़ खत्म होने के बाद के रोल नंबर) -->
                                    <div class='foil-block' style='width: 49%; border: 1px solid #000; padding: 12px; box-sizing: border-box; display: flex; flex-direction: column;'>
                                        <div class='top-meta' style='display: flex; flex-direction: column; align-items: flex-end; font-size: 11px; font-weight: bold; margin-bottom: 5px; width: 100%; text-align: right;'>
                                            <div style='margin-bottom: 2px;'>Paper Code...................</div>
                                            <div>Bundle No.....................</div>
                                        </div>
                                        <div class='header-block' style='text-align: center; border-top: 1.5px solid #000; border-bottom: 1.5px solid #000; padding-top: 6px; padding-bottom: 6px; margin-top: 5px; margin-bottom: 8px;'>
                                            <h2 style='margin: 0; font-size: 16px; font-weight: bold;'>GOVT. K.R.G. POST-GRADUATE AUTONOMOUS COLLEGE, GWALIOR (M.P.)</h2>
                                        </div>
                                        <div class='info-row' style='display: flex; justify-content: space-between; font-size: 11px; font-weight: bold; border-bottom: 1px solid #000; padding-bottom: 4px; margin-bottom: 4px;'>
                                            <span>Examination :- CCE</span>
                                            <span>{selected_subject.upper()} {formatted_scope}</span>
                                        </div>
                                        <div class='info-row' style='font-size: 11px; font-weight: bold; border-bottom: 1px solid #000; padding-bottom: 4px; margin-bottom: 4px; display: flex; justify-content: space-between;'>
                                            <span>Subject: ..........................</span>
                                            <span>Paper: ............................</span>
                                        </div>
                                        <div class='info-row' style='display: flex; justify-content: space-between; font-size: 11px; font-weight: bold; border-bottom: 1px solid #000; padding-bottom: 4px; margin-bottom: 4px;'>
                                            <span>Maximum Marks: ........................</span>
                                            <span>Min Pass Marks: ............</span>
                                        </div>
                                        <div class='foil-label' style='text-align: center; font-weight: bold; font-size: 12px; margin-bottom: 5px; letter-spacing: 2px;'>FOIL</div>
                                        <table style='width: 100%; border-collapse: collapse; font-family: {p7_ff}; font-size: {_p7fs(10)}px; margin-bottom: 8px;'>
                                            <thead>
                                                <tr>
                                                    <th colspan='2' style='border: 1px solid #000; text-align: center; font-weight: bold; padding: 2px;'>1</th>
                                                    <th colspan='2' style='border: 1px solid #000; text-align: center; font-weight: bold; padding: 2px;'>2</th>
                                                </tr>
                                                <tr>
                                                    <th rowspan='2' style='border: 1px solid #000; text-align: center; width: 15%; padding: 2px;'>Code No.</th>
                                                    <th rowspan='2' style='border: 1px solid #000; text-align: center; width: 35%; padding: 2px;'>{column_header_text}</th>
                                                    <th colspan='2' style='border: 1px solid #000; text-align: center; padding: 2px;'>Marks Obtained</th>
                                                </tr>
                                                <tr>
                                                    <th style='border: 1px solid #000; text-align: center; width: 20%; padding: 2px;'>In Fig</th>
                                                    <th style='border: 1px solid #000; text-align: center; width: 30%; padding: 2px;'>In Words</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {generate_vertical_rows(half_total_capacity + r_start, current_right_chunk)}
                                            </tbody>
                                        </table>
                                        <div class='note-box' style='border: 1px solid #000; padding: 5px; font-size: 9px; line-height: 1.2; margin-bottom: 10px; text-align: justify;'>
                                            <b>Note:</b> Roll Number and Marks awarded to the candidate may be entered under respective columns very carefully. Marks and Roll Number should be legible.
                                        </div>
                                        <div class='footer-sign' style='font-size: 10px; line-height: 1.6; font-weight: bold;'>
                                            <div>Signature of Examiner........................................................</div>
                                            <div>Name of Examiner...........................................................</div>
                                            <div style='display: flex; justify-content: space-between; margin-top: 3px;'>
                                                <span>Place............................................</span>
                                                <span style='padding: 2px; font-size: 9px;'>Date: ____/____/________</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                """

                            # 🏛️ 3. पूर्ण एकीकृत एचटीएमएल संरचना (A4 Portrait Frame)
                            clean_foil_template = f"""
                            <html>
                            <head>
                                <style>
                                    @page {{ 
                                        size: A4 portrait; 
                                        margin: 8mm; 
                                    }}
                                    body {{ 
                                        font-family: Arial, sans-serif; 
                                        margin: 0; 
                                        padding: 20px; 
                                        background-color: #f0f2f5; 
                                        display: flex;
                                        flex-direction: column;
                                        align-items: center;
                                    }}
                                    .a4-page-wrapper {{ 
                                        box-sizing: border-box; 
                                        width: 210mm; 
                                        min-height: 297mm; 
                                        padding: 15mm; 
                                        margin-bottom: 30px; 
                                        background: #ffffff !important; 
                                        box-shadow: 0 4px 12px rgba(0,0,0,0.15); 
                                        display: flex; 
                                        justify-content: space-between; 
                                        gap: 3%;
                                        page-break-after: always; 
                                    }}
                                    .foil-block {{ 
                                        width: 48.5%; 
                                        border: 1px solid #000; 
                                        padding: 12px; 
                                        box-sizing: border-box; 
                                        display: flex; 
                                        flex-direction: column; 
                                        background: #ffffff !important;
                                    }}
                                    
                                    /* 🟢 कॉलेज के नाम के ऊपर और नीचे एक जैसी समान मजबूत बॉर्डर रेखा का नियम */
                                    .header-block {{
                                        text-align: center; 
                                        border-top: 1.5px solid #000 !important; 
                                        border-bottom: 1.5px solid #000 !important; 
                                        padding-top: 6px !important;
                                        padding-bottom: 6px !important; 
                                        margin-top: 5px !important;
                                        margin-bottom: 8px !important;
                                    }}
                                    
                                    @media print {{
                                        body {{ 
                                            background-color: #fff; 
                                            padding: 0; 
                                        }}
                                        .a4-page-wrapper {{ 
                                            width: 100%; 
                                            min-height: auto; 
                                            padding: 0; 
                                            margin-bottom: 0; 
                                            box-shadow: none; 
                                            page-break-after: always !important; 
                                        }}
                                    }}
                                </style>
                            </head>
                            <body>
                                {pages_html}
                            </body>
                            </html>
                            """
                            
                            safe_html_string = clean_foil_template.replace("\\", "\\\\").replace("`", "'").replace("\n", " ").replace("\r", "")
                            
                            # स्क्रीन प्रीव्यू के लिए स्वतंत्र आईफ्रेम (स्वच्छ सैंडबॉक्स व्यू)
                            st.components.v1.html(clean_foil_template, height=800, scrolling=True)
                            
                            st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)
                            
                            # 🖨️ मुख्य सुरक्षित प्रिंटर गेटवे बटन
                            components.html(
                                f"""
                                <html>
                                <body>
                                    <script>
                                    function printFoilSheet() {{
                                        var iframe = window.parent.document.createElement('iframe');
                                        iframe.style.position = 'fixed'; iframe.style.right = '0'; iframe.style.bottom = '0';
                                        iframe.style.width = '0'; iframe.style.height = '0'; iframe.style.border = '0';
                                        window.parent.document.body.appendChild(iframe);
                                        
                                        var doc = iframe.contentWindow.document;
                                        doc.open(); doc.write(`{safe_html_string}`); doc.close();
                                        iframe.contentWindow.focus(); iframe.contentWindow.print();
                                        
                                        setTimeout(function() {{ window.parent.document.body.removeChild(iframe); }}, 1000);
                                    }}
                                    </script>
                                    <button onclick="printFoilSheet()" style="
                                        width: 100%; background-color: #28a745; color: white; padding: 14px; 
                                        border: none; border-radius: 6px; font-weight: bold; cursor: pointer; font-size: 16px;
                                        font-family: sans-serif; box-shadow: 0 4px 6px rgba(40, 167, 69, 0.2);">
                                        🖨️ Click Here to Print Official Blank Foil Sheet (A4 Size)
                                    </button>
                                </body>
                                </html>
                                """,
                                height=60
                            )

                        # --- फ़ॉर्मेट 2: DETAILED MARKS VIEW (Display Fixed विथ Iframe) ---
                        elif foil_format_type == "CCE Mark Entry (Detailed Marks View)":
                            f2_rows_per_page = 35
                            f2_total_pages = max(1, -(-len(records_list) // f2_rows_per_page))
                            f2_pages_html = ""
                            for _pi, _ps in enumerate(range(0, len(records_list), f2_rows_per_page), start=1):
                                _chunk = records_list[_ps:_ps + f2_rows_per_page]
                                f2_pages_html += f"""
                                <div class="wrapper">
                                    <div class="title">GOVT. K.R.G. POST-GRADUATE (AUTO.) COLLEGE, GWALIOR (M.P.)</div>
                                    <div class="meta-row">
                                        <span>Examination: CCE</span>
                                        <span>SCOPE: {chosen_option.upper()} ({target_db_year.upper()})</span>
                                    </div>
                                    <div class="sub-row">Subject: {selected_subject.upper()}</div>
                                    <table>
                                        <thead>
                                            <tr>
                                                <th style="width: 10%;">Code No.</th>
                                                <th style="width: 20%;">Roll Number</th>
                                                <th style="width: 15%;">CCE Marks</th>
                                                <th style="width: 15%;">Attendance</th>
                                                <th style="width: 40%;">In Words</th>
                                            </tr>
                                        </thead>
                                        <tbody>"""
                                for _j, row in enumerate(_chunk):
                                    idx = _ps + _j
                                    tot = str(row.get("CCE Marks Obtained", "")).strip()
                                    att = str(row.get("CCE Attendance Status", "")).strip()
                                    f2_pages_html += f"""
                                            <tr>
                                                <td style="font-weight: bold;">{idx + 1}</td>
                                                <td style="font-size: {_p7fs(13)}px;">{row.get("Roll No.", "")}</td>
                                                <td style="font-weight: bold; color: blue;">{tot if tot else "&nbsp;"}</td>
                                                <td>{att if att else "&nbsp;"}</td>
                                                <td style="text-align: left; padding-left: 10px;">{num_to_words(tot) if tot else ""}</td>
                                            </tr>"""
                                f2_pages_html += f"""
                                        </tbody>
                                    </table>
                                    <div class="pgno">Page {_pi} of {f2_total_pages}</div>
                                </div>"""
                            mark_entry_html = f"""
                            <html>
                            <head>
                                <meta charset="utf-8">
                                <style>
                                    body {{ font-family: Arial, sans-serif; margin: 10px; background-color: #fff; color: #000; }}
                                    .bar {{ text-align: right; margin-bottom: 8px; }}
                                    .bar button {{ padding: 6px 14px; font-weight: bold; cursor: pointer; }}
                                    .wrapper {{ width: 100%; max-width: 850px; margin: 0 auto 20px auto; border: 1px solid #000; padding: 15px; box-sizing: border-box; page-break-after: always; }}
                                    .wrapper:last-child {{ page-break-after: auto; }}
                                    .title {{ text-align: center; border-bottom: 1px solid #000; padding-bottom: 5px; margin-bottom: 5px; font-weight: bold; font-size: 14px; }}
                                    .meta-row {{ display: flex; justify-content: space-between; font-size: 12px; font-weight: bold; padding: 3px 0; }}
                                    .sub-row {{ font-size: 12px; font-weight: bold; padding: 3px 0; border-bottom: 1px solid #000; margin-bottom: 8px; }}
                                    table {{ width: 100%; border-collapse: collapse; font-size: {_p7fs(12)}px; font-family: {p7_ff}; text-align: center; }}
                                    th, td {{ border: 1px solid #000; padding: 5px; }}
                                    th {{ background-color: #f2f2f2; font-weight: bold; }}
                                    .pgno {{ text-align: center; font-size: 11px; font-weight: bold; margin-top: 8px; }}
                                    @page {{ size: A4; margin: 10mm; }}
                                    @media print {{ .bar {{ display: none; }} body {{ margin: 0; }} .wrapper {{ margin: 0 auto; }} }}
                                </style>
                            </head>
                            <body>
                                <div class="bar"><button onclick="window.print()">🖨️ Print</button></div>
                                {f2_pages_html}
                            </body>
                            </html>
                            """
                            st.components.v1.html(mark_entry_html, height=650, scrolling=True)

                        # --- फ़ॉर्मेट 3: MULTI-PAPER ASSESSMENT LIST (Display Fixed विथ Iframe) ---
                        elif foil_format_type == "CCE List (Internal Evaluation - Multi Paper)":
                            f3_rows_per_page = 30
                            f3_total_pages = max(1, -(-len(records_list) // f3_rows_per_page))
                            f3_pages_html = ""
                            for _pi, _ps in enumerate(range(0, len(records_list), f3_rows_per_page), start=1):
                                _chunk = records_list[_ps:_ps + f3_rows_per_page]
                                f3_pages_html += f"""
                                <div class="wrapper">
                                    <div class="center-txt">GOVT. K.R.G. POST-GRADUATE AUTONOMOUS COLLEGE, GWALIOR (M.P.)</div>
                                    <div class="center-txt" style="font-size: 13px;">Scope: {chosen_option.upper()} | Mapped Year: {target_db_year}</div>
                                    <div class="border-bottom">CCE List (Internal Evaluation Master Log)</div>
                                    <table>
                                        <thead>
                                            <tr style="font-weight: bold;">
                                                <th style="width: 8%;">S. No.</th>
                                                <th style="width: 16%;">Roll No.</th>
                                                <th style="width: 24%; text-align: left;">Name</th>
                                                <th style="width: 24%; text-align: left;">Father Name</th>
                                                <th style="width: 14%;">CCE Obtained</th>
                                                <th style="width: 14%;">Status</th>
                                                <th style="width: 14%;">Sign</th>
                                            </tr>
                                        </thead>
                                        <tbody>"""
                                for _j, row in enumerate(_chunk):
                                    idx = _ps + _j
                                    s_name = str(row.get("Student Name", "")).upper()
                                    f_name = str(row.get("Father Name", "")).upper()
                                    cce_live = str(row.get("CCE Marks Obtained", "")).strip()
                                    att_live = str(row.get("CCE Attendance Status", "")).strip()
                                    f3_pages_html += f"""
                                            <tr>
                                                <td style="font-weight: bold;">{idx + 1}</td>
                                                <td>{row.get("_orig_roll", "")}</td>
                                                <td style="text-align: left;">{s_name}</td>
                                                <td style="text-align: left;">{f_name}</td>
                                                <td style="font-weight: bold; color: blue;">{cce_live if cce_live else "&nbsp;"}</td>
                                                <td>{att_live if att_live else "&nbsp;"}</td>
                                                <td>&nbsp;</td>
                                            </tr>"""
                                f3_pages_html += f"""
                                        </tbody>
                                    </table>
                                    <div class="pgno">Page {_pi} of {f3_total_pages}</div>
                                </div>"""
                            multi_paper_html = f"""
                            <html>
                            <head>
                                <meta charset="utf-8">
                                <style>
                                    body {{ font-family: Arial, sans-serif; margin: 10px; background-color: #fff; color: #000; }}
                                    .bar {{ text-align: right; margin-bottom: 8px; }}
                                    .bar button {{ padding: 6px 14px; font-weight: bold; cursor: pointer; }}
                                    .wrapper {{ width: 100%; max-width: 950px; margin: 0 auto 20px auto; border: 1px solid #000; padding: 15px; box-sizing: border-box; page-break-after: always; }}
                                    .wrapper:last-child {{ page-break-after: auto; }}
                                    .center-txt {{ text-align: center; font-weight: bold; font-size: 14px; margin-bottom: 4px; }}
                                    .border-bottom {{ text-align: center; font-weight: bold; font-size: 13px; margin-bottom: 4px; border-bottom: 1px solid #000; padding-bottom: 5px; }}
                                    table {{ width: 100%; border-collapse: collapse; font-size: {_p7fs(12)}px; font-family: {p7_ff}; text-align: center; table-layout: fixed; }}
                                    th, td {{ border: 1px solid #000; padding: 5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
                                    th {{ background-color: #f2f2f2; font-weight: bold; }}
                                    .pgno {{ text-align: center; font-size: 11px; font-weight: bold; margin-top: 8px; }}
                                    @page {{ size: A4; margin: 10mm; }}
                                    @media print {{ .bar {{ display: none; }} body {{ margin: 0; }} .wrapper {{ margin: 0 auto; }} }}
                                </style>
                            </head>
                            <body>
                                <div class="bar"><button onclick="window.print()">🖨️ Print</button></div>
                                {f3_pages_html}
                            </body>
                            </html>
                            """
                            st.components.v1.html(multi_paper_html, height=650, scrolling=True)

                        # --- फ़ॉर्मेट 4: CCE LIST - SIGNATURE FORMAT (CCE-1..CCE-4 + TOTAL) ---
                        elif foil_format_type == "CCE List - Signature Format (CCE-1 to CCE-4 + Total)":
                            import html as _html_mod
                            _roman = {"1st Year": "I", "2nd Year": "II", "3rd Year": "III",
                                      "4th Year": "IV", "5th Year": "V", "6th Year": "VI"}
                            _yr_txt = _roman.get(str(target_db_year), str(target_db_year).upper())
                            _deg = ""
                            for _c in ("Degree", "Eligibility Name"):
                                if _c in foil_data_df.columns and not foil_data_df[_c].dropna().empty:
                                    _deg = str(foil_data_df[_c].dropna().astype(str).iloc[0]).strip()
                                    if _deg: break
                            _deg_in = p7_sig_class_line.strip().upper()
                            if not _deg_in:
                                _deg_in = _deg.upper()
                            if chosen_option != "All Years":
                                sig_class_line = f"{_deg_in} {_yr_txt} YEAR".strip()
                            else:
                                sig_class_line = _deg_in
                            if p7_sig_paper_line.strip():
                                sig_paper_line = p7_sig_paper_line.strip()
                            else:
                                _subj_txt = "" if selected_subject == "All Subjects" else selected_subject.upper()
                                _paper_kind = {
                                    "Branch": "MAJOR", "Minor Subjects": "MINOR", "MDC Subjects": "MDC",
                                    "Vocational Subjects": "VOCATIONAL", "PW/Ap/CE Subjects": "PW/Ap/CE Subjects"
                                }.get(selected_filter_column, "")
                                if _subj_txt:
                                    sig_paper_line = f"{_paper_kind} ( {_subj_txt} )".strip()
                                else:
                                    sig_paper_line = _paper_kind
                            sig_title_line = f"CCE LIST - {sig_paper_line}".strip(" -") if sig_paper_line else "CCE LIST"

                            sig_rows_per_page = 30
                            sig_max_each = "10"
                            sig_max_total = "30"
                            _esc = lambda v: _html_mod.escape(str(v if v is not None else "").strip())
                            _nan = lambda v: "" if str(v).strip().lower() == "nan" else _esc(v)

                            # Agar Roll No. column me data hai to Admission No. column nahi aayega
                            sig_has_roll = any(str(_r.get("_orig_roll", "")).strip() not in ("", "nan", "None") for _r in records_list)
                            sig_show_adm = not sig_has_roll
                            _adm_th = '<th rowspan="2" class="c-adm" style="width:11%;">Admission No.</th>' if sig_show_adm else ""
                            _name_w = "19%" if sig_show_adm else "25%"
                            _tbl_cls = "sg" if sig_show_adm else "sg noadm"

                            def _sig_table(chunk, start_idx, page_no, total_pages, sign=False):
                                # sign=True => Sign. List: TOTAL nahi, CCE columns chaude, rows double unchi
                                # Dono lists ki columns ki chaudai ek jaisi (marks list me TOTAL ke liye 6% nikalkar barabar ghataai gayi)
                                _b_sno, _b_adm, _b_roll, _b_nm = 4.0, 9.0, 9.0, 14.0
                                _b_cce = 12.5 if sig_show_adm else 14.75
                                _tot_w = 6.0
                                _k = 100.0 / (100.0 + _tot_w)
                                _pc = lambda v: f"{round(v, 2)}%"
                                if sign:
                                    _w_sno, _w_adm, _w_roll, _w_nm = _pc(_b_sno), _pc(_b_adm), _pc(_b_roll), _pc(_b_nm)
                                    _w_cce = _pc(_b_cce)
                                    _grp_txt = "SIGNATURE"
                                    _tot_th = ""
                                    _cls = "page pg-sign"
                                else:
                                    _w_sno, _w_adm, _w_roll, _w_nm = _pc(_b_sno * _k), _pc(_b_adm * _k), _pc(_b_roll * _k), _pc(_b_nm * _k)
                                    _w_cce = _pc(_b_cce * _k)
                                    _grp_txt = "MARKS"
                                    _tot_th = f'<th rowspan="2" class="c-tot" style="width:{_pc(_tot_w * _k)};">TOTAL<br>({sig_max_total})</th>'
                                    _cls = "page pg-marks"
                                _adm_head = f'<th rowspan="2" style="width:{_w_adm};">Admission No.</th>' if sig_show_adm else ""
                                _cce_head = "".join(
                                    f'<th style="width:{_w_cce};">CCE-{k}<br>({sig_max_each})</th>' for k in (1, 2, 3, 4)
                                )
                                t = f"""
                                <div class="{_cls}">
                                <div class="c1">GOVT. KAMLARAJA GIRLS POST-GRADUATE AUTONOMOUS COLLEGE, GWALIOR (M.P.)</div>
                                <div class="c2">{_esc(sig_class_line)}</div>
                                <div class="c2">{_esc(sig_title_line)}</div>
                                <table class="sg">
                                  <thead>
                                    <tr>
                                      <th rowspan="2" style="width:{_w_sno};">S. No.</th>
                                      {_adm_head}
                                      <th rowspan="2" style="width:{_w_roll};">Roll No.</th>
                                      <th rowspan="2" style="width:{_w_nm};">Student Name</th>
                                      <th rowspan="2" style="width:{_w_nm};">Father Name</th>
                                      <th colspan="4">{_grp_txt}</th>
                                      {_tot_th}
                                    </tr>
                                    <tr>
                                      {_cce_head}
                                    </tr>
                                  </thead>
                                  <tbody>"""
                                for j, r in enumerate(chunk):
                                    adm_td = f"<td>{_nan(r.get('Admission Application Number', ''))}</td>" if sig_show_adm else ""
                                    if sign:
                                        _blank_cells = '<td></td><td></td><td></td><td></td>'
                                    else:
                                        _blank_cells = '<td class="ed"></td><td class="ed"></td><td class="ed"></td><td class="ed"></td><td class="tot"></td>'
                                    t += f"""
                                    <tr>
                                      <td>{start_idx + j + 1}</td>
                                      {adm_td}
                                      <td>{_nan(r.get("_orig_roll", ""))}</td>
                                      <td class="l">{_nan(r.get("Student Name", ""))}</td>
                                      <td class="l">{_nan(r.get("Father Name", ""))}</td>
                                      {_blank_cells}
                                    </tr>"""
                                t += f"""
                                  </tbody>
                                </table>
                                <div class="pgno">Page {page_no} of {total_pages}</div>
                                </div>"""
                                return t

                            sig_pages_html = ""
                            _sig_total_pages = max(1, -(-len(records_list) // sig_rows_per_page))
                            for _pi, _ps in enumerate(range(0, len(records_list), sig_rows_per_page), start=1):
                                sig_pages_html += _sig_table(records_list[_ps:_ps + sig_rows_per_page], _ps, _pi, _sig_total_pages)

                            # 📝 Sign. List pages: rows double unchi hone se ek page par kam rows (14)
                            sign_rows_per_page = 14
                            sign_pages_html = ""
                            _sign_total_pages = max(1, -(-len(records_list) // sign_rows_per_page))
                            for _pi, _ps in enumerate(range(0, len(records_list), sign_rows_per_page), start=1):
                                sign_pages_html += _sig_table(records_list[_ps:_ps + sign_rows_per_page], _ps, _pi, _sign_total_pages, sign=True)

                            sig_full_html = f"""
                            <html>
                            <head>
                              <meta charset="utf-8">
                              <style>
                                body {{ font-family: Arial, sans-serif; margin: 8px; background:#fff; color:#000; }}
                                .bar {{ text-align:right; margin-bottom:8px; }}
                                .bar button {{ padding:6px 14px; font-weight:bold; cursor:pointer; margin-left:6px; }}
                                .bar #modeLbl {{ font-size:12px; font-weight:bold; margin-right:8px; }}
                                body.entry td.ed {{ background:#fffbe0; outline:1px dashed #c9a400; outline-offset:-2px; }}
                                body.entry td.ed:focus {{ background:#fff3b0; outline:2px solid #0b57d0; }}
                                td.tot {{ font-weight:bold; }}
                                /* 📝 Sign. List: alag pages — marks wale aur sign wale sets me se ek hi dikhta hai */
                                #signSet {{ display:none; }}
                                body.signmode #signSet {{ display:block; }}
                                body.signmode #marksSet {{ display:none; }}
                                .pg-sign td {{ height:50px; }}
                                .page {{ max-width: 900px; margin: 0 auto 20px auto; }}
                                .page + .page {{ page-break-before: always; }}
                                .c1 {{ text-align:center; font-weight:bold; font-size:15px; }}
                                .c2 {{ text-align:center; font-weight:bold; font-size:13px; margin-top:3px; }}
                                table {{ width:100%; border-collapse:collapse; margin-top:8px; font-size:{_p7fs(11)}px; font-family:{p7_ff}; text-align:center; table-layout:fixed; }}
                                th, td {{ border:1px solid #000; padding:4px 3px; height:20px; overflow:hidden; word-wrap:break-word; }}
                                th {{ font-weight:bold; }}
                                td.l {{ text-align:left; }}
                                .pgno {{ text-align:center; font-size:11px; font-weight:bold; margin-top:8px; }}
                                @page {{ size: A4; margin: 10mm; }}
                                @media print {{ .bar {{ display:none; }} body {{ margin:0; }} .page {{ margin:0; }} }}
                              </style>
                            </head>
                            <body>
                              <div class="bar">
                                <span id="modeLbl">Mode: 🖨️ Print Ready</span>
                                <button id="modeBtn" type="button">✏️ Data Entry Mode</button>
                                <button id="signBtn" type="button">📝 Sign. List</button>
                                <button type="button" onclick="window.print()">🖨️ Print</button>
                              </div>
                              <div id="marksSet">{sig_pages_html}</div>
                              <div id="signSet">{sign_pages_html}</div>
                              <script>
                                var cells = Array.prototype.slice.call(document.querySelectorAll('td.ed'));
                                var btn = document.getElementById('modeBtn');
                                var lbl = document.getElementById('modeLbl');
                                var editing = false;
                                var signing = false;
                                var signBtn = document.getElementById('signBtn');
                                function setSign(on) {{
                                  if (on && editing) {{ setMode(false); }}
                                  signing = on;
                                  document.body.classList.toggle('signmode', on);
                                  signBtn.textContent = on ? '↩️ Marks List (वापस)' : '📝 Sign. List';
                                  btn.disabled = on;
                                  lbl.textContent = on ? 'Mode: 📝 Sign. List' : 'Mode: 🖨️ Print Ready';
                                }}
                                signBtn.addEventListener('click', function() {{ setSign(!signing); }});
                                function setMode(on) {{
                                  editing = on;
                                  cells.forEach(function(td) {{ td.contentEditable = on ? 'true' : 'false'; }});
                                  document.body.classList.toggle('entry', on);
                                  btn.textContent = on ? '✅ Done (Print ke liye)' : '✏️ Data Entry Mode';
                                  lbl.textContent = on ? 'Mode: ✏️ Data Entry' : 'Mode: 🖨️ Print Ready';
                                  if (on && cells.length) {{ cells[0].focus(); }}
                                }}
                                btn.addEventListener('click', function() {{ setMode(!editing); }});
                                cells.forEach(function(td, i) {{
                                  td.addEventListener('keydown', function(e) {{
                                    if (e.key === 'Enter') {{
                                      e.preventDefault();
                                      var nxt = cells[i + 4];   // ek row neeche, usi column me
                                      if (nxt) {{ nxt.focus(); }}
                                    }}
                                  }});
                                  td.addEventListener('input', function() {{ calcTotal(td.parentElement); }});
                                }});
                                // TOTAL = CCE-1..CCE-4 me se sabse zyada 3 marks ka jod (khud nikalta hai)
                                function calcTotal(tr) {{
                                  var eds = tr.querySelectorAll('td.ed');
                                  var tot = tr.querySelector('td.tot');
                                  var nums = [];
                                  eds.forEach(function(c) {{
                                    var v = parseFloat((c.textContent || '').trim());
                                    if (!isNaN(v)) {{ nums.push(v); }}
                                  }});
                                  if (!nums.length) {{ tot.textContent = ''; return; }}
                                  nums.sort(function(a, b) {{ return b - a; }});
                                  var sum = nums.slice(0, 3).reduce(function(a, b) {{ return a + b; }}, 0);
                                  tot.textContent = String(Math.round(sum * 100) / 100);
                                }}
                                window.addEventListener('beforeprint', function() {{ if (editing) {{ setMode(false); }} }});
                              </script>
                            </body>
                            </html>
                            """
                            st.components.v1.html(sig_full_html, height=650, scrolling=True)


def page_cce():
    df = load()
    if df.empty:
        return st.info("अभी कोई प्रवेश नहीं है।")
    part = ss.get("ccepart", "entry")
    buttons([("entry", "📝 1. CCE अंक भरें"), ("foil", "📄 2. Foil Sheet बनाएँ")], part, "ccepart")
    if part == "foil":
        return p7_foil(df)
    p15_heading("🎯 Subject चुनें", "अंक भरने के लिए विषय चुनें।")
    a, b = st.columns(2)
    kinds = [c for c in ["Branch"] + list(CHECK) if c in df.columns]
    column = a.selectbox("Subject किस column से", kinds)
    subject = b.selectbox("📚 Subject", sorted(set(df[column]) - {""}) or [""])
    a, b = st.columns(2)
    year = a.selectbox("📅 Year", ["All"] + sorted(set(df["Current Year"]) - {""}))
    degree = b.selectbox("🎓 Degree", ["All"] + sorted(set(df[df[column] == subject]["Degree"]) - {""}))
    keep = df[(df[column] == subject) & ((df["Current Year"] == year) | (year == "All")) & ((df["Degree"] == degree) | (degree == "All"))]
    roll = keep["Roll No."].str.strip()
    keep = keep.assign(_r=pd.to_numeric(roll, errors="coerce")).sort_values(["_r", "Roll No.", "Student Name"]).drop(columns="_r")
    st.success(f"{len(keep)} students")
    if keep.empty:
        return

    maximum = st.number_input("अधिकतम अंक", 1, 100, 20)
    cols = ["Roll No.", "Application Number", "Student Name", "Father Name", "CCE Marks Obtained", "CCE Attendance Status", "Remark"]
    if "Remark" not in df.columns:
        df["Remark"] = ""
    view = keep.reindex(columns=cols).fillna("")
    new = st.data_editor(view, disabled=cols[:4], hide_index=True, use_container_width=True, key=f"cce{column}{subject}{year}{degree}",
                         column_config={"CCE Marks Obtained": st.column_config.TextColumn(f"CCE Marks (Max {maximum})"),
                                        "CCE Attendance Status": st.column_config.SelectboxColumn("Attendance", options=["Present", "Absent", "Detained"])})
    if st.button("💾 Save Grid Changes to Master", type="primary", use_container_width=True):
        new = new.fillna("")
        marks = new["CCE Marks Obtained"].str.strip()
        wrong = marks[(marks != "") & ~(pd.to_numeric(marks, errors="coerce").between(0, maximum))]
        if len(wrong):
            st.error(f"{len(wrong)} अंक गलत हैं (0 से {maximum} तक भरें): " + ", ".join(new.loc[wrong.index, "Student Name"].head(5)))
        else:
            df.loc[new.index, cols[4:]] = new[cols[4:]]
            save(df)
            done("CCE अंक save हो गए।")
    list_tools(new)
    


def page_result():
    st.caption("Result Status में Pass, Fail या ATKT लिखें।")
    edit_marks(["Marks Obtained", "Result Status"], "res")


SUBJECT_COLS = [("Branch", "📘 Major / Branch"), ("Minor Subjects", "📗 Minor"), ("Vocational Subjects", "🛠️ Vocational"),
                ("MDC Subjects", "🧩 MDC"), ("PW/Ap/CE Subjects", "🤝 PW / Ap / CE")]


def degree_groups(df):
    """N5 जैसे डिग्री-वाइज़ समूह।"""
    deg = df["Degree"].str.lower().str.replace(r"[.\s]", "", regex=True)
    both = deg + (df["Branch"] + df["Subject"]).str.lower()
    pg = deg.map(is_pg).astype(bool)
    bsc, bcom = deg.str.startswith("bsc"), deg.str.startswith("bcom")
    bio, comp = both.str.contains("biotech"), both.str.contains("computer")
    groups = {"सभी": deg == deg, "UG": ~pg & (deg != ""), "PG": pg, "B.A.": deg.str.match(r"ba($|\(|hons)"),
              "B.Sc.": bsc & ~bio, "B.Sc. Biotech": bsc & bio, "B.H.Sc.": deg.str.startswith("bhsc"),
              "B.Com.": bcom & ~comp, "B.Com. Computer": bcom & comp}
    return groups


# N5 के रंग: लाल = गलत, नीला = खाली, पीला = Branch, हरा = सही
N5_COLOUR = {"bad": "background:#f8d7da;color:#721c24;border:2px solid #dc3545", "blank": "background:#d1ecf1;color:#0c5460;border:2px solid #17a2b8",
             "branch": "background:#fff3cd;color:#856404;border:1px solid #ffc107", "ok": "background:#d4edda;color:#155724;border:1px solid #28a745"}


def n5_table(df, styles):
    """styles[r][c] में रंग की कुंजी; बाकी cells सफ़ेद/हल्के नीले।"""
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    body = ""
    for r, row in enumerate(df.head(300).values.tolist()):
        cells = "".join(f"<td style='{N5_COLOUR.get(styles[r][c], '').replace(';', '!important;') + ('!important' if styles[r][c] else '')}{';font-weight:700' if styles[r][c] else ''}'>{html.escape(str(v))}</td>"
                        for c, v in enumerate(row))
        body += f"<tr>{cells}</tr>"
    st.markdown(f"<div class='list n5'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>", unsafe_allow_html=True)
    if len(df) > 300:
        st.caption(f"स्क्रीन पर पहले 300 · कुल {len(df)}")


def page_dashboard():
    with st.container(key="n5"):
        df = load()
        for col in CHECK:
            if col not in df.columns:
                df[col] = ""
        groups = degree_groups(df)
        names = list(groups)
        chosen = ss.get("degree") if ss.get("degree") in names else "सभी"
        st.markdown("<div class='hb1'>📊 Dashboard · डिग्री-वाइज़ लाइव काउंटर</div>", unsafe_allow_html=True)
        for row in (names[:5], names[5:]):
            buttons([(n, f"{n} ({int(groups[n].sum())})") for n in row], chosen, "degree")
        part = df[groups[chosen]]
        if part.empty:
            return st.info("इस Degree का अभी कोई student नहीं है।")
        saved = read_json("subject_rules.json")
        rules = saved.get("rules", {})
        marks = check_rows(part, groups, rules, set(saved.get("approved", [])), [])
        a, b, c = st.columns(3)
        a.metric("👥 कुल छात्र", len(part))
        b.metric("🔵 खाली Cell", sum(k == "blank" for m in marks.values() for k in m.values()))
        c.metric("🔴 गलत विषय", sum(k == "bad" for m in marks.values() for k in m.values()))
        st.markdown(f"<div class='hb2'>🎓 {html.escape(chosen)} डैशबोर्ड</div>", unsafe_allow_html=True)
        view = ss.get("view", "summary")
        buttons([("summary", "📊 विषय Summary"), ("students", "👥 Students की पूरी List")], view, "view")

        if view == "students":
            part = search(part, "dash_q")
            columns = BASIC + [c for c, _ in SUBJECT_COLS if c not in BASIC and c in part.columns]
            styles = []
            for i in part.index[:300]:
                m = marks[i]
                styles.append([("branch" if c == "Branch" and m.get(c) == "bad" else {"ok2": "ok"}.get(m.get(c), m.get(c, ""))) for c in columns])
            n5_table(part[columns], styles)
            list_tools(part[columns])
            return

        sheets = []
        for col, title in SUBJECT_COLS:
            if col not in part.columns:
                continue
            count = part[col].replace("", "(खाली)").value_counts().rename_axis("विषय").reset_index(name="Students")
            wrong = {str(part.at[i, col]) for i, m in marks.items() if m.get(col) == "bad" and i in part.index}
            kinds = ["blank" if v == "(खाली)" else "bad" if v in wrong else "branch" if col == "Branch" else "ok" for v in count["विषय"]]
            sheets.append(count.assign(प्रकार=col))
            st.markdown(f"<div class='hb3'>{title} · {len(count)} विषय</div>", unsafe_allow_html=True)
            n5_table(count, [[k, k] for k in kinds])
            list_tools(count)
        if sheets:
            st.download_button("📥 Summary डाउनलोड", excel(pd.concat(sheets, ignore_index=True)), "summary.xlsx", type="primary")


CHECK = {"Minor Subjects": "Minor", "MDC Subjects": "MDC", "Vocational Subjects": "Vocational", "PW/Ap/CE Subjects": "PW/Ap/CE"}
UG_DEGREES = ["B.A.", "B.Sc.", "B.Sc. Biotech", "B.H.Sc.", "B.Com.", "B.Com. Computer"]
MARK = {"bad": ("❌ गलत", "FFD9D6"), "blank": ("🔵 खाली", "D6EEFF"), "ok2": ("✅ मंज़ूर", "DDF2C8")}


def check_rows(df, groups, rules, approved, exempt):
    """हर student के cells पर निशान: गलत, खाली या मंज़ूर।"""
    norm = lambda x: str(x).lower().replace(".", "").replace(" ", "")
    marks = {}
    for i, row in df.iterrows():
        degree = next((d for d in UG_DEGREES if groups[d].get(i, False)), "")
        cell = {}
        for col in ["Branch"] + list(CHECK):
            value = str(row.get(col, "")).strip()
            valid = {norm(x) for x in rules.get(degree, {}).get(col, [])}
            if not value:
                if col not in exempt:
                    cell[col] = "blank"
            elif valid and norm(value) not in valid:
                cell[col] = "ok2" if row["Application Number"] in approved else "bad"
        marks[i] = cell
    return marks


def marked_excel(df, marks):
    from openpyxl.styles import PatternFill
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False)
        sheet = writer.sheets["Sheet1"]
        for r, i in enumerate(df.index, 2):
            for col, kind in marks[i].items():
                if col in df.columns:
                    sheet.cell(r, df.columns.get_loc(col) + 1).fill = PatternFill("solid", fgColor=MARK[kind][1])
    return buf.getvalue()


def check_page(level):
    df = load()
    pg = df["Degree"].map(is_pg).astype(bool)
    df = df[(pg if level == "PG" else ~pg) & (df["Degree"] != "")]
    if df.empty:
        return st.info(f"{level} का अभी कोई student नहीं है।")
    for col in CHECK:
        if col not in df.columns:
            df = df.assign(**{col: ""})
    saved = read_json("subject_rules.json")
    rules, approved = saved.get("rules", {}), set(saved.get("approved", []))
    groups = degree_groups(df)

    with st.expander("⚙️ विषय नियम व खाली की छूट"):
        if level == "UG":
            degree = st.selectbox("Degree", UG_DEGREES)
            rows = df[groups[degree]]
            picked = {}
            for col, label in CHECK.items():
                old = rules.get(degree, {}).get(col, [])
                options = sorted((set(rows[col]) | set(old)) - {""})
                picked[col] = st.multiselect(f"मान्य {label}", options, default=old, key=f"r{degree}{col}")
            if st.button(f"🔒 {degree} के नियम लॉक करें", type="primary"):
                write_json("subject_rules.json", rules={**rules, degree: picked})
                done(f"{degree} के नियम save हो गए।")
        skip = st.multiselect("इन columns का खाली होना ठीक है", ["Branch"] + list(CHECK),
                              default=saved.get("exempt_" + level, list(CHECK) if level == "PG" else []), key="ex" + level)
        if st.button("छूट Save करें"):
            write_json("subject_rules.json", **{"exempt_" + level: skip})
            done("छूट save हो गई।")

    marks = check_rows(df, groups, rules, approved, saved.get("exempt_" + level, list(CHECK) if level == "PG" else []))
    sets = {"all": list(df.index)}
    for kind in MARK:
        sets[kind] = [i for i in df.index if kind in marks[i].values()]
    sets["good"] = [i for i in df.index if not marks[i]]
    labels = {"all": "👥 सभी", "good": "🌿 सही", **{k: v[0] for k, v in MARK.items()}}
    show = ss.get("show" + level, "all")
    buttons([(k, f"{labels[k]} ({len(sets[k])})") for k in ("all", "good", "bad", "blank", "ok2")], show, "show" + level)

    part = search(df.loc[sets[show]], "chk" + level)
    cols = ["Application Number", "Student Name", "Degree", "Branch"] + list(CHECK)
    body = ""
    for n, (i, row) in enumerate(part.head(200).iterrows(), 1):
        cells = "".join(f"<td class='{marks[i].get(c, '')}'>{html.escape(str(row[c])) or '—'}</td>" for c in cols)
        body += f"<tr><td><i>{n}</i></td>{cells}</tr>"
    head = "".join(f"<th>{CHECK.get(c, c)}</th>" for c in cols)
    st.markdown(f"<div class='list'><table><thead><tr><th>#</th>{head}</tr></thead><tbody>{body}</tbody></table></div>", unsafe_allow_html=True)
    st.caption(f"कुल {len(part)} रिकॉर्ड · स्क्रीन पर पहले {min(len(part), 200)} · लाल = गलत, नीला = खाली, हरा = मंज़ूर")
    st.download_button(f"📥 रंगीन Excel ({len(part)})", marked_excel(part[cols], marks), f"{level}_check.xlsx", type="primary")

    list_tools(part[cols])
    wrong = {f"{df.at[i, 'Application Number']} · {df.at[i, 'Student Name']}": df.at[i, "Application Number"] for i in sets["bad"]}
    if wrong:
        chosen = st.multiselect("गलत विषय को सही मानना है तो student चुनें", list(wrong), key="ok" + level)
        if st.button("✅ मंज़ूर करें", disabled=not chosen):
            write_json("subject_rules.json", approved=sorted(approved | {wrong[c] for c in chosen}))
            done(f"{len(chosen)} students मंज़ूर हुए।")


def page_download():
    df = load()
    degree = st.selectbox("Degree", ["सभी"] + sorted(set(df["Degree"]) - {""}))
    if degree != "सभी":
        df = df[df["Degree"] == degree]
    st.download_button(f"📥 Excel डाउनलोड ({len(df)})", excel(df), "students.xlsx", type="primary")


# ---------- Super Panel (पुराने P15 के काम) ----------
def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def write_json(path, **changes):
    data = {**read_json(path), **changes}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def thumbnail(path, side=48):
    """छोटी तस्वीर, ताकि हज़ारों rows में भी table हल्की रहे।"""
    try:
        from PIL import Image
        with Image.open(path) as image:
            image = image.convert("RGB")
            image.thumbnail((side, side))
            buf = io.BytesIO()
            image.save(buf, "JPEG", quality=70)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def photos(numbers):
    """photos/<Application Number>.jpg हो तो वही, वरना college का logo।"""
    images = [p for p in sorted(os.listdir(".")) if p.lower().endswith((".png", ".jpg", ".jpeg"))]
    logo = next((p for p in images if "college" in p.lower()), next((p for p in images if "pratap" in p.lower()), ""))
    default = thumbnail(logo) if logo else None
    return [picture or default for picture in student_photos(numbers)]


def page_master():
    df = load()
    lock = switch("lock", "🔒 Data Lock है, खोलने के लिए दबाएँ", "🔓 Data खुला है, Lock करने के लिए दबाएँ", False)
    pending = ss.setdefault("trash", set())  # Save होने तक सिर्फ़ छुपी हुई rows
    view = search(df.drop(index=[i for i in pending if i in df.index]), "master_q")
    with st.expander("🔎 Filter, Sort और Column चुनें"):
        for col in st.multiselect("किन column पर Filter लगाना है", list(df.columns), key="fcols"):
            values = st.multiselect(f"{col} में क्या दिखाएँ", sorted(set(df[col])), key="f_" + col, format_func=lambda v: v or "(खाली)")
            if values:
                view = view[view[col].isin(values)]
        a, b = st.columns(2)
        by = a.selectbox("Sort किस column से", ["-- नहीं --"] + list(df.columns))
        order = b.selectbox("क्रम", ["A → Z / छोटे से बड़ा", "Z → A / बड़े से छोटा"])
        if by in df.columns:
            number = pd.to_numeric(view[by], errors="coerce")
            keys = number if number.notna().sum() >= (view[by] != "").sum() else view[by].str.lower()
            view = view.loc[keys.sort_values(ascending=order.startswith("A"), kind="stable").index]
        show = st.multiselect("सिर्फ़ ये column दिखाएँ (खाली = सभी)", list(df.columns), key="showcols")
        if show:
            view = view[show]
        col = st.selectbox("गिनती / जोड़ किस column का", list(view.columns))
        numbers = pd.to_numeric(view[col], errors="coerce").dropna()
        st.info(f"भरे हुए: {(view[col] != '').sum()} · खाली: {(view[col] == '').sum()} · अलग-अलग: {view[col].nunique()}"
                + (f" · जोड़: {numbers.sum():,.0f} · औसत: {numbers.mean():,.1f}" if len(numbers) else ""))
    st.download_button(f"📥 यही List Excel में ({len(view)})", excel(view), "filtered.xlsx")
    grid = view.copy()
    grid.insert(0, "S.No.", range(1, len(grid) + 1))
    grid.insert(1, "📷 Photo", photos(df.loc[view.index, "Application Number"]))
    first = [c for c in ["S.No.", "📷 Photo", "Academic Year", "Admission Year", "Admission Session"] if c in grid.columns]
    grid = grid[first + [c for c in grid.columns if c not in first]]
    pictures = {"📷 Photo": st.column_config.ImageColumn("📷 Photo", width="small")}
    mode = "view" if lock else ss.get("mode", "delete")
    if not lock:
        buttons([("delete", "🗑️ Delete Table"), ("edit", "✏️ Edit Table")], mode, "mode")
    edited = view
    version = f"{hash((tuple(view.index), tuple(view.columns)))}{len(pending)}"
    if mode == "view":
        st.dataframe(grid, column_config=pictures, hide_index=True, use_container_width=True, height=460)
    elif mode == "delete":
        st.caption("🔴 जिस रो को डिलीट करना है, उसे नीचे टेबल में क्लिक करके सिलेक्ट करें (रो लाल हो जाएगी), फिर Delete बटन दबाएं।")
        with st.container(key="seltable"):
            event = st.dataframe(grid, column_config=pictures, hide_index=True, use_container_width=True, height=460,
                                 on_select="rerun", selection_mode="multi-row", key="del" + version)
        picked = [view.index[p] for p in event.selection.rows if p < len(view)]
        if st.button(f"🗑️ Delete Selected Rows ({len(picked)})", type="primary", disabled=not picked, use_container_width=True):
            pending.update(picked)
            st.rerun()
    else:
        new = st.data_editor(grid, column_config=pictures, disabled=["S.No.", "📷 Photo"], hide_index=True,
                             use_container_width=True, height=460, key="grid" + version)
        edited = new.drop(columns=["S.No.", "📷 Photo"])
    if not lock:
        b, c = st.columns(2)
        if b.button(f"↩️ Undo Pending Deletes ({len(pending)})", disabled=not pending, use_container_width=True):
            pending.clear()
            st.rerun()
        if c.button("➕ खाली Row", use_container_width=True):
            save(pd.concat([df, pd.DataFrame([{k: "" for k in df.columns}])], ignore_index=True))
            done("सबसे नीचे एक खाली row जुड़ गई।")
        if pending:
            st.warning(f"{len(pending)} rows अभी सिर्फ़ छुपी हैं। 'Save' दबाने पर हमेशा के लिए हटेंगी।")
        if st.button("💾 Save Grid Changes to Master", type="primary", use_container_width=True):
            df.loc[edited.index, edited.columns] = edited
            save(df.drop(index=[i for i in pending if i in df.index]))
            pending.clear()
            done("Save हो गया।")
    if st.button("↩️ पिछली Save वापस लाएँ", disabled=lock or not os.path.exists(MASTER + ".bak")):
        shutil.copy(MASTER + ".bak", MASTER)
        pending.clear()
        done("पिछला data वापस आ गया।")

    list_tools(edited)

    with st.expander("➕ Column जोड़ें, हटाएँ या आगे-पीछे करें"):
        name = st.text_input("नए column का नाम").strip()
        if st.button("Column जोड़ें", disabled=lock or not name or name in df.columns):
            df[name] = ""
            save(df)
            done("Column जुड़ गया।")
        extra = [c for c in df.columns if c not in COLS]
        old = st.selectbox("हटाने वाला column (मुख्य column नहीं हटते)", extra)
        if st.button("🗑️ Column हटाएँ", disabled=lock or not extra):
            save(df.drop(columns=old))
            done("Column हट गया।")
        src = st.selectbox("किस column का नाम बदलना है (मुख्य column नहीं)", extra, key="ren_from")
        fresh = st.text_input("बदला हुआ नाम", key="ren_to").strip()
        if st.button("✏️ नाम बदलें", disabled=lock or not src or not fresh or fresh in df.columns):
            save(df.rename(columns={src: fresh}))
            done("Column का नाम बदल गया।")
        move = st.selectbox("खिसकाने वाला column", list(df.columns))
        spot = st.number_input("नया स्थान", 1, len(df.columns), 1)
        if st.button("↔️ खिसकाएँ", disabled=lock):
            order = [c for c in df.columns if c != move]
            order.insert(int(spot) - 1, move)
            save(df[order])
            done("क्रम बदल गया।")

    with st.expander("🔁 Find & Replace"):
        col = st.selectbox("Column", ["सभी Column"] + list(df.columns), key="fr_col")
        find, repl = st.text_input("ढूँढें"), st.text_input("इससे बदलें")
        how = st.selectbox("मिलान का तरीका", ["शब्द कहीं भी हो", "पूरा Cell बिल्कुल वही हो"])
        case = switch("case", "🔠 बड़े-छोटे अक्षर का फ़र्क़ चालू", "🔡 बड़े-छोटे अक्षर का फ़र्क़ बंद")
        targets = list(df.columns) if col == "सभी Column" else [col]
        pattern = re.escape(find)
        if how.startswith("पूरा"):
            pattern = f"^{pattern}$"
        hits = {c: df[c].str.contains(pattern, case=case, regex=True) for c in targets} if find else {}
        total = sum(int(h.sum()) for h in hits.values())
        st.caption(f"{total} cells मिले")
        if st.button("बदलें", disabled=lock or not total):
            for c, h in hits.items():
                df.loc[h, c] = df.loc[h, c].str.replace(pattern, lambda _: repl, case=case, regex=True)
            save(df)
            done(f"{total} cells बदल दिए गए।")


def p15_heading(text, note):
    st.markdown(f"<div class='p15h'>{text}</div><div class='p15i'>{note}</div>", unsafe_allow_html=True)


def page_subject():
    df = load()
    with st.container(key="p15tool"):
        p15_heading("🎓 Degree + Branch → Subject Auto-Generator (Bracket → Duration)",
                    "🔓 इस बटन को दबाने पर: Degree कॉलम के <code>(...)</code> ब्रैकेट में नंबर लिखा है तो वह उसी रो के Duration कॉलम में "
                    "सेट होगा और Degree से ब्रैकेट हट जाएगा। फिर Subject कॉलम में <code>Degree (Branch)</code> लिखा जाएगा। उदाहरण: "
                    "Degree = <code>M.Sc.</code>, Branch = <code>Home Science</code> → Subject = <code>M.Sc. (Home Science)</code>")
        if st.button("🚀 Process Degree/Branch → Subject & Duration (All Rows)", type="primary", disabled=df.empty, use_container_width=True):
            number = df["Degree"].str.extract(r"\([^)\d]*(\d+(?:\.\d+)?)[^)]*\)")[0]
            df.loc[number.notna(), "Duration"] = number.dropna()
            df["Degree"] = df["Degree"].str.replace(r"\([^)]*\)", "", regex=True).str.replace(r"\s{2,}", " ", regex=True).str.strip()
            subject = subject_names(df)
            df.loc[subject != "", "Subject"] = subject[subject != ""]
            save(df)
            done(f"{int((subject != '').sum())} रिकॉर्ड्स process हुए, {int(number.notna().sum())} में Duration भरी गई।")

        st.divider()
        p15_heading("📚 Bulk Subject-Wise Duration Settings (Admin Control)",
                    "🔓 <b>अनलॉक मोड सक्रिय:</b> किसी भी विषय के सामने <b>Select Duration</b> पर दबाकर उसकी अवधि बदलें। UG = 3, PG = 2 पहले से भरा है।")
        names = subject_names(df)
        names = names[names != ""]
        if names.empty:
            return st.info("अभी कोई Degree वाला student नहीं है।")
        saved = read_json("portal_settings.json").get("durations", {})
        rows = [[name, str(saved.get(name) or default_duration(df.at[i, "Degree"], df.at[i, "Duration"]))]
                for i, name in names.drop_duplicates().sort_values().items()]
        table_df = pd.DataFrame(rows, columns=["Subject Name", "Select Duration"])
        options = sorted({"1", "2", "3", "4", "5", "6"} | set(table_df["Select Duration"]))
        new = st.data_editor(table_df, hide_index=True, use_container_width=True, disabled=["Subject Name"], key="durgrid",
                             height=35 * (len(table_df) + 1) + 3,  # पूरी list, बिना अंदर के scroll
                             column_config={"Select Duration": st.column_config.SelectboxColumn("Select Duration", options=options, required=True)})
        if st.button("💾 Apply & Update Bulk Subject Durations", type="primary", use_container_width=True):
            chosen = dict(zip(new["Subject Name"], new["Select Duration"]))
            df.loc[names.index, "Duration"] = names.map(chosen)
            save(df)
            write_json("portal_settings.json", durations=chosen)
            done(f"{len(chosen)} विषय, {len(names)} students की Duration update हो गई।")


def subject_names(df):
    """हर row के लिए 'Degree (Branch)'।"""
    degree = df["Degree"].str.replace(r"\([^)]*\)", "", regex=True).str.strip()
    branch = df["Branch"].str.strip()
    both = degree + " (" + branch + ")"
    return both.where((degree != "") & (branch != ""), degree.where(degree != "", branch))


def default_duration(degree, current):
    written = re.search(r"\([^)\d]*(\d+)", degree)
    if written:
        return written.group(1)
    number = re.search(r"\d+", str(current))
    if number:
        return number.group(0)
    plain = degree.lower().replace(".", "").replace(" ", "")
    if "llb" in plain and plain.startswith(("ba", "bcom", "bba", "bsc")):
        return "5"
    return "2" if is_pg(degree) else "3"


def page_settings():
    cfg, ps = read_json("pre_login_view_config.json"), read_json("portal_settings.json")
    one, two, three, four = st.tabs(["📢 Notice", "🖼️ Header", "🔤 नाम व Hide", "📋 Lists"])
    with one:
        notice = st.text_area("सूचना पटल", read_json("notice_board_schema.json").get("notice_text", ""), height=160)
        show = switch("notice", "👁️ Login page पर दिख रहा है", "🙈 Login page से छिपा है", ps.get("show_notice", True))
        if st.button("Notice Publish करें", type="primary"):
            write_json("notice_board_schema.json", notice_text=notice)
            write_json("portal_settings.json", show_notice=show)
            done("Notice publish हो गया।")
    with two:
        mantra = st.text_input("Mantra", cfg.get("header_mantra", "ॐ श्री गुरवे नमः"))
        title = st.text_input("College / Portal का नाम", college_name())
        if st.button("Header Save करें", type="primary"):
            write_json("pre_login_view_config.json", header_mantra=mantra, system_title=title)
            done("Header save हो गया।")
    with three:
        names, hidden = dict(ps.get("names", {})), []
        for d, (label, pages) in MENU.items():
            if d == "Master":
                continue
            with st.container(border=True):
                st.markdown(f"<div class='dept'>{label}</div>", unsafe_allow_html=True)
                for n, p in enumerate(pages, 1):
                    a, b = st.columns([3, 1])
                    names[p] = a.text_input(f"{n}. {p}", ps.get("names", {}).get(p, p), key="nm" + p).strip() or p
                    with b:
                        visible = switch("p%d%s" % (n, d), "👁️ दिख रहा", "🙈 छिपा है", p not in ps.get("hidden", []))
                    if not visible:
                        hidden.append(p)
        if st.button("Panel Settings Save करें", type="primary", use_container_width=True):
            write_json("portal_settings.json", names=names, hidden=hidden)
            done("Panel settings save हो गईं।")
    with four:
        lists = {}
        for key, label, default in (("sessions", "Academic Sessions", "2026-27"), ("admission_years", "Academic Years", "2026"),
                                    ("file_types", "File Types", "\n".join(FILE_TYPES))):
            with st.container(border=True):
                text = st.text_area(f"📋 {label} (हर line में एक)", "\n".join(ps.get(key, default.split("\n"))))
            lists[key] = [x.strip() for x in text.splitlines() if x.strip()] or default.split("\n")
        if st.button("Lists Save करें", type="primary"):
            write_json("portal_settings.json", **lists)
            done("Lists save हो गईं।")


def read_backup(f):
    if not f.name.lower().endswith(".zip"):
        return read_any(f)
    parts = []
    with zipfile.ZipFile(f) as z:
        names = [n for n in z.namelist() if n.lower().endswith((".xlsx", ".xls", ".csv"))]
        master = [n for n in names if n.endswith("Master Data.xlsx")]
        for name in master or names:
            item = io.BytesIO(z.read(name))
            item.name = name
            parts.append(read_any(item))
    return pd.concat(parts, ignore_index=True).fillna("")


def time_download(label, data, extension, prefix="Admission Master Database"):
    """Button दबाने के ठीक उसी समय की तारीख़ और time (भारत) फ़ाइल के नाम में लगता है।"""
    if not data:
        return
    if len(data) > 15_000_000:  # बहुत बड़ी फ़ाइल (photos): साधारण download, time page खुलने का
        now = pd.Timestamp.now(tz="Asia/Kolkata")
        st.download_button(label, data, f"{prefix} {now:%d.%m.%Y} {now.hour % 12 or 12}.{now:%M %p}.{extension}")
        return
    packed = base64.b64encode(data).decode()
    components.html(f"""<button onclick="save()" style="width:100%;padding:13px;font-size:16px;font-weight:700;border:0;border-radius:12px;
background:linear-gradient(90deg,#FFC94D,#FF8A4C);color:#3B1C32;cursor:pointer">{label}</button>
<script>
function save() {{
  var t = new Date(Date.now() + 330 * 60000), two = function (n) {{ return String(n).padStart(2, '0'); }};
  var hour = t.getUTCHours();
  var name = '{prefix} ' + two(t.getUTCDate()) + '.' + two(t.getUTCMonth() + 1) + '.' + t.getUTCFullYear() + ' '
             + (hour % 12 || 12) + '.' + two(t.getUTCMinutes()) + ' ' + (hour < 12 ? 'AM' : 'PM') + '.{extension}';
  var text = atob('{packed}'), bytes = new Uint8Array(text.length);
  for (var i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
  var link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([bytes]));
  link.download = name;
  document.body.appendChild(link); link.click(); link.remove();
}}
</script>""", height=62)


def full_backup(df):
    """एक folder में: Master Data Excel, CCE Marks Excel और Photos।"""
    folder = "Admission Master Database/"
    cce_cols = ["Roll No.", "Application Number", "Student Name", "Father Name", "Degree", "Branch", "Subject",
                "Current Year", "CCE Marks Obtained", "CCE Attendance Status"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(folder + "Master Data.xlsx", excel(df))
        z.writestr(folder + "CCE Marks.xlsx", excel(df.reindex(columns=cce_cols).fillna("")))
        z.writestr(folder + "Photos/", "")  # photo न हों तब भी folder बने
        done_names = set()
        with contextlib.closing(photo_db()) as con:
            for number, image in con.execute("SELECT app_no, image FROM photos"):
                name = number.replace("/", "-") + ".jpg"
                done_names.add(name.lower())
                z.writestr(folder + "Photos/" + name, image)
        if os.path.isdir("photos"):  # GitHub वाले photos folder की भी
            for name in os.listdir("photos"):
                if name.lower().endswith((".jpg", ".jpeg", ".png")) and name.lower() not in done_names:
                    z.write(os.path.join("photos", name), folder + "Photos/" + name)
    return buf.getvalue()


def page_backup():
    df = load()
    time_download("📦 पूरा Backup (CSV)", df.to_csv(index=False).encode("utf-8-sig"), "csv")
    time_download("📥 पूरा Data (Excel)", excel(df), "xlsx")
    time_download("🗃️ पूरा Backup ZIP (Data + CCE + Photo)", full_backup(df), "zip")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for degree, part in df.groupby(df["Degree"].replace("", "other")):
            z.writestr(f"{degree.replace('/', '-')}.xlsx", excel(part))
    time_download("🗂️ Degree-wise सभी Excel (ZIP)", buf.getvalue() if len(df) else b"", "zip")

    st.markdown("<div class='dept'>📤 Backup File Upload (Data वापस लाएँ)</div>", unsafe_allow_html=True)
    password = st.text_input("🔑 Backup Upload PIN डालें", type="password", key="restore_pw")
    try:  # Secrets में BACKUP_PIN हो तो वही चलेगा
        real = str(st.secrets["BACKUP_PIN"] if "BACKUP_PIN" in st.secrets else st.secrets["backup_pin"])
    except Exception:
        real = "15081999"
    if password != real:
        if password:
            st.error("गलत PIN, Upload बंद है।")
        return
    f = st.file_uploader("Backup file चुनें (CSV / XLSX / XLS / ZIP)", type=["csv", "xlsx", "xls", "zip"], key="restore")
    if not f:
        return
    try:
        new = read_backup(f)
    except Exception as e:
        return st.error(f"फ़ाइल पढ़ी नहीं जा सकी: {e}")
    if new.empty or not {"Application Number", "Student Name"} <= set(new.columns):
        return st.error("इसमें Application Number और Student Name वाला data नहीं है।")
    st.info(f"फ़ाइल में {len(new)} रिकॉर्ड हैं, अभी Master में {len(df)} हैं।")
    sure = switch("restore", "✅ पक्का: पुराना Master data बदलेगा", "⚠️ पुराना data बदलने की पुष्टि करें")
    if st.button("💥 Backup से Data वापस लाएँ", type="primary", disabled=not sure):
        save(new)
        if f.name.lower().endswith(".zip"):  # ZIP में photos हों तो वे भी वापस
            f.seek(0)
            save_photos([f], photo_names(new))
        ss["trash"] = set()
        ss["sw_restore"] = False
        done(f"{len(new)} रिकॉर्ड वापस आ गए।")


PAGES = {"नया प्रवेश": page_new, "Excel Upload": page_upload, "जाँच व Approve": page_approve, "प्रवेश सूची": page_list,
         "Unique ID": lambda: page_number("Unique ID"), "Roll No.": lambda: page_number("Roll No."),
         "Enrollment No.": lambda: page_number("Enrollment No."), "Scholarship": page_scholarship,
         "Promotion": page_promotion, "CCE Marks": page_cce, "Result": page_result,
         "Dashboard": page_dashboard, "UG Panel": lambda: check_page("UG"), "PG Panel": lambda: check_page("PG"), "Download": page_download, "Master Data": page_master,
         "Subject Tools": page_subject, "Settings": page_settings, "Backup": page_backup}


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
    name = college_name()
    st.markdown(f"<div class='sky{' small' if small else ''}'><div class='title'><span>{cfg.get('header_mantra', 'ॐ श्री गुरवे नमः')}</span>"
                f"<b>{name}</b><span>🌅 नया प्रवेश · सत्र 2026-27</span></div><span class='bird' style='animation-delay:-3s'>︶︶</span>"
                f"<div class='sunwrap'><div class='rays'></div><div class='sun'></div>{logo}</div>"
                "<div class='hill'></div><div class='hill two'></div>" + "</div>", unsafe_allow_html=True)


if "user" not in ss:
    sky(small=ss.get("show_login", False))
    _, mid, _ = st.columns([1, 1.4, 1])
    with mid:
        if not ss.get("show_login"):
            if st.button("☀️ Login करें", type="primary", use_container_width=True):
                ss.show_login = True
                st.rerun()
        else:
            with st.container(key="login_box"), st.form("login"):
                st.markdown("<div class='lhead'><em>🔐</em><b>स्वागत है</b><span>अपना User चुनकर Login करें</span></div>", unsafe_allow_html=True)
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
    if ss.get("show_login"):
        _, mid, _ = st.columns([1, 1.4, 1])
        if mid.button("← वापस", use_container_width=True):
            ss.show_login = False
            st.rerun()
    else:
        cards = "".join(f"<div class='step'><i>{n}</i><em>{icon}</em><b>{title}</b><small>{text}</small></div>" for n, (icon, title, text) in enumerate([
            ("📝", "आवेदन", "फ़ॉर्म या Excel से"), ("✅", "जाँच", "देखें और Approve करें"), ("🆔", "नंबर", "ID, Roll, Enrollment"),
            ("🎒", "सेवाएँ", "Scholarship, Promotion"), ("📊", "परिणाम", "CCE और Result")], 1))
        st.markdown(f"<h4 class='road'>प्रवेश से परिणाम तक</h4><div class='steps'>{cards}</div>", unsafe_allow_html=True)
        notice = read_json("notice_board_schema.json").get("notice_text", "")
        if notice and read_json("portal_settings.json").get("show_notice", True):
            with st.container(border=True):
                st.markdown("**📢 सूचना पटल**")
                st.markdown(notice)
    st.markdown("<div class='meadow'><span>🌱 शिक्षा की नई सुबह</span></div>", unsafe_allow_html=True)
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
ps = read_json("portal_settings.json")
hidden = [] if ss.user == "Master Admin" else ps.get("hidden", [])
pages = [p for p in MENU[dept][1] if p not in hidden]
if not pages:
    st.info("इस विभाग के panel अभी बंद हैं।")
    st.stop()
names = ps.get("names", {})
page = ss.get("page") if ss.get("page") in pages else pages[0]
buttons([(p, f"{i}. {names.get(p, p)}") for i, p in enumerate(pages, 1)], page, "page")
st.subheader(names.get(page, page))
if "flash" in ss:
    st.success(ss.pop("flash"))
ss["_list_no"] = 0
PAGES[page]()
