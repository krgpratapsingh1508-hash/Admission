"""Admission Portal  |  चलाएँ: streamlit run app.py"""
import base64
import contextlib
import datetime
import html
import io
import json
import os
import re
import shutil
import sqlite3
import tempfile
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
COLS = ["Academic Year", "Admission Year", "Admission Session", "Admission Application Number", "Student Abc Id", "Student Name", "Father Name",
        "Mother Name", "Date of Birth", "Gender", "Category", "Mobile Number", "Email ID", "Address", "Eligibility",
        "Subject Code", "Subject", "Degree", "Branch", "Minor Subjects", "MDC Subjects", "Vocational Subjects",
        "PW/Ap/CE Subjects", "Duration", "Current Year", "Admission Fee", "Scholarship Name", "Admission Date", "Status",
        "Unique ID", "Roll No.", "Application Enrollment No.", "Enrollment No.", "CCE Marks Obtained",
        "CCE Attendance Status", "Marks Obtained", "Result Status", "Promotion Status", "Uploaded File Name", "File Type"]
MAX_CUSTOM = 8  # System tab से बनने वाले अपने column
BASIC = ["Admission Application Number", "Student Name", "Father Name", "Degree", "Branch", "Current Year"]
FILE_TYPES = ['admission file', 'admission fee file', 'unique id file', 'roll no file', 'enrollment file', 'promotion file', 'result file']
YEARS = ["1st Year", "2nd Year", "3rd Year", "4th Year"]

COLLEGE = "Govt. Kamla Raja Girls Post Graduate (Autonomous) College, Gwalior (M.P.)"


def session_list():
    """Lists वाले Academic Sessions, सबसे नया सबसे पहले।"""
    saved = read_json("portal_settings.json").get("sessions", [])
    return sorted({str(x).strip() for x in saved if str(x).strip()}, reverse=True) or ["2026-27"]


def session_for(year):
    """Admission Year से Session: 2025 → 2025-26, 2026 → 2026-27। साल न हो तो खाली।"""
    found = re.search(r"20\d\d", str(year))
    return f"{found[0]}-{(int(found[0]) + 1) % 100:02d}" if found else ""


def college_name():
    """Settings में नाम बदला हो तो वही, वरना college का पूरा नाम।"""
    name = read_json("pre_login_view_config.json").get("system_title", "")
    return COLLEGE if not name or "Database" in name or name in ("Admission Portal", "College Name") else name


USERS = {  # user: (password, विभाग)
    "Admin": ("admin15master", ["Admission", "Numbers", "Services", "Exam", "Reports", "Master"]),
    "Admission": ("Admission@123", ["Admission"]),
    "Number Allotment": ("Number@123", ["Numbers"]),
    "Student Services": ("Services@123", ["Services"]),
    "Examination & Result": ("Exam@123", ["Exam"]),
    "Reports & Admin": ("Reports@123", ["Reports"]),
}
MENU = {
    "Admission": ("📝 Admission", ["नया प्रवेश", "Excel Upload", "जाँच व Approve", "प्रवेश सूची"]),
    "Numbers": ("🆔 Number Allotment", ["Unique ID", "Roll No.", "Enrollment No."]),
    "Services": ("🎒 Student Services", ["Scholarship", "Promotion"]),
    "Exam": ("📊 Exam & Result", ["CCE Marks", "Result"]),
    "Reports": ("🗂️ Reports", ["UG Panel", "PG Panel", "Dashboard", "Master Excel", "Download"]),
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
[data-testid="stDataFrame"]::after{content:"";position:absolute;top:0;left:0;right:0;height:37px;z-index:20;touch-action:pan-y;background:linear-gradient(90deg,#FFD166,#FF9F55);mix-blend-mode:multiply}
.st-key-seltable [data-testid="stDataFrame"]::after{left:46px}  /* "सभी चुनें" वाला box खुला रहे */
.p15h{font-size:20px;font-weight:700;color:#6B1A2E;padding-bottom:8px;border-bottom:4px double #C9A24B;margin:6px 0 14px}
.p15i{background:#EAF3FF;border-radius:10px;padding:14px 16px;color:#14489B;margin-bottom:12px}.p15i code{background:transparent;color:#14489B}
.stApp .st-key-p15tool button[data-testid^="stBaseButton-primary"]{background:#7B2038!important;border-radius:6px!important;box-shadow:none}
.stApp .st-key-p15tool button[data-testid^="stBaseButton-primary"] p{color:#fff!important;font-size:15px}
.hb1,.hb2,.hb3{color:#fff;font-weight:800;border-radius:14px;margin:12px 0 10px;box-shadow:0 8px 22px rgba(26,60,110,.25)}
.hb1{font-size:23px;padding:16px 22px;background:linear-gradient(135deg,#1a3c6e,#2f5fb3 60%,#5b4bdb)}
.hb2{font-size:20px;padding:13px 20px;background:linear-gradient(135deg,#1f4d8f,#3468c4 60%,#6a5be0)}
.hb3{font-size:18px;padding:11px 18px;background:linear-gradient(135deg,#2b5aa8,#4a6fd6 60%,#6a5be0)}
.stApp .st-key-n5 [data-testid="stMetric"]{border-color:#b7c7ee;border-top:5px solid #5b4bdb;background:#eef3ff}
.stApp .st-key-n5 button[data-testid^="stBaseButton-primary"]{background:linear-gradient(135deg,#1a3c6e,#5b4bdb)!important}
.stApp .st-key-n5 button[data-testid^="stBaseButton-primary"] p{color:#fff!important}
[class*="st-key-open_"] details{border:0!important;background:transparent!important}
[class*="st-key-open_"] summary{border-radius:20px!important;padding:18px 16px!important;box-shadow:0 8px 22px rgba(60,30,20,.18)}
.st-key-open_dash summary{background:linear-gradient(120deg,#243447,#3B5B85)!important}
.st-key-open_str summary{background:linear-gradient(120deg,#0F766E,#22A06B)!important}
.stApp [class*="st-key-open_"] summary p{color:#fff!important;font-size:18px;font-weight:800}
.stApp [class*="st-key-open_"] summary svg,.stApp [class*="st-key-open_"] summary [data-testid="stIconMaterial"]{color:#fff!important;fill:#fff}
[class*="st-key-open_"] [data-testid="stExpanderDetails"]{padding:4px 0}
@media(prefers-reduced-motion:reduce){.sunwrap,.rays,.bird,.st-key-login_box [data-testid="stForm"]{animation:none!important}}
</style>""", unsafe_allow_html=True)
ss = st.session_state


SAME_AS = {"application number": "Admission Application Number",
           "app no": "Admission Application Number", "app no.": "Admission Application Number", "application no": "Admission Application Number",
           "application no.": "Admission Application Number", "name": "Student Name", "dob": "Date of Birth",
           "mobile no": "Mobile Number", "mobile no.": "Mobile Number", "father's name": "Father Name",
           "mother's name": "Mother Name"}


def merge_repeated(df):
    """एक heading दो बार होने से बने "Gender.1" जैसे column को असली column में मिलाएँ।
    किसी row में दोनों का data अलग हो तो column को नहीं छेड़ते।"""
    for col in list(df.columns):
        base, dot, number = str(col).rpartition(".")
        if not (dot and number.isdigit()):
            base = SAME_AS.get(str(col).strip().lower())  # जैसे "App No" = Admission Application Number
        if not base or base == col or str(col) in COLS:
            continue
        if base not in df.columns:
            if base in COLS:
                df = df.rename(columns={col: base})
            continue
        first, again = df[base].str.strip(), df[col].str.strip()
        if ((first == "") | (again == "") | (first == again)).all():
            df[base] = df[base].where(first != "", df[col])
            df = df.drop(columns=col)
    return df


def admission_year_of(df):
    """हर row का Admission Year (4 अंक), न हो तो खाली।"""
    return df["Admission Year"].str.extract(r"(20\d\d)")[0].fillna("")


def auto_status(df):
    """Status अपने आप: दाखिल student = Regular Student। उसी Admission Year और Subject (Subject column) में
    किसी का Roll No. या Enrollment No. चढ़ चुका हो, पर किसी student के दोनों खाली हों तो Dropout।
    बाद में Roll या Enrollment आ जाए तो फिर Regular Student। बाकी हाथ से लिखे Status नहीं बदलते।"""
    now = df["Status"].fillna("").str.strip().str.upper()
    empty = pd.Series("", index=df.index)
    has_roll = df.get("Roll No.", empty).fillna("").str.strip() != ""
    has_enroll = df.get("Enrollment No.", empty).fillna("").str.strip() != ""
    degree = df["Degree"].str.strip().str.upper()
    # 'B.A. (HISTORY)' और 'HISTORY' एक ही Subject गिने जाएँ
    subject = df["Subject"].str.strip().str.upper().str.replace(r"^[^(]*\((.*)\)$", r"\1", regex=True).str.strip()
    group = [admission_year_of(df), degree, subject]  # Degree से B.A. और M.A. का एक जैसा Subject अलग रहता है
    either = has_roll | has_enroll
    listed = either.groupby(group).transform("any")  # Roll या Enrollment, कोई एक list आ चुकी हो
    regular = now.isin(["", "ADMITTED", "REGULAR STUDENT", "PASSOUT"])  # PASSOUT भी अपने आप वाला है
    df.loc[regular | (either & (now == "DROPOUT")), "Status"] = "Regular Student"
    df.loc[regular & listed & ~either, "Status"] = "Dropout"
    return df


def fill_year_duration(df):
    """Current Year अपने आप: सबसे नया Admission Year = 1st Year, उससे पिछला = 2nd Year ...
    Duration पूरी होने पर "Passout" (Status EX-STUDENT हो तो "EX-STUDENT")।"""
    blank = (df["Duration"].str.strip() == "") & (df["Degree"].str.strip() != "")
    if blank.any():
        settings = read_json("portal_settings.json")
        by_year, every = settings.get("year_durations", {}), settings.get("durations", {})  # save की हुई Duration
        df.loc[blank, "Duration"] = [by_year.get(y, {}).get(n) or every.get(n) or default_duration(d, "") for y, n, d in zip(
            admission_year_of(df.loc[blank]), subject_names(df.loc[blank]), df.loc[blank, "Degree"])]
    df = auto_status(df)
    auto = df["Admission Year"].map(session_for)  # साल से Session अपने आप
    df["Admission Session"] = auto.where(auto != "", df["Admission Session"])
    admitted = pd.to_numeric(df["Admission Year"].str.extract(r"(20\d\d)")[0], errors="coerce")
    if admitted.isna().all():  # कोई Admission Year ही नहीं
        return df
    highest = int(admitted.max())
    df["Academic Year"] = str(highest)  # सबसे नया Admission Year ही सबका Academic Year
    names = {1: "1st Year", 2: "2nd Year", 3: "3rd Year"}
    values = []
    for year, duration, status in zip(admitted, pd.to_numeric(df["Duration"], errors="coerce"), df["Status"]):
        if pd.isna(year) or pd.isna(duration) or duration < 1:
            values.append("plz Fill the Duretion")
            continue
        number = highest - int(year) + 1
        if number <= int(duration):
            values.append(names.get(number, f"{number}th Year"))
        else:
            values.append("EX-STUDENT" if status.strip().upper() == "EX-STUDENT" else "Passout")
    df["Current Year"] = values
    df.loc[df["Current Year"].eq("Passout") & df["Status"].str.strip().str.upper().ne("DROPOUT"), "Status"] = "Passout"  # Passout (Dropout छोड़कर)
    df.loc[df["Status"].str.strip().str.upper() == "DROPOUT", ["Current Year", "Status"]] = "Dropout"  # Dropout दोनों में Dropout
    return df


def plain_dates(df):
    """पूरे app में तारीख एक ही format में: DD/MM/YYYY (समय हटा दिया जाता है)।"""
    months = "jan feb mar apr may jun jul aug sep oct nov dec".split()
    time = r"(?:(?:\s+|T)\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:\s*[ap]m)?)?\s*$"
    year_first = r"(?i)^\s*(\d{4})[-/](\d{1,2})[-/](\d{1,2})" + time
    day_first = r"(?i)^\s*(\d{1,2})([-/.])(\d{1,2})\2(\d{4})" + time
    named = rf"(?i)^\s*({'|'.join(months)})[a-z]*\.?\s+(\d{{1,2}}),?\s+(\d{{4}})" + time

    def fix(value):
        if not isinstance(value, str):
            return value
        if m := re.match(year_first, value):
            day, month, year = int(m[3]), int(m[2]), m[1]
        elif m := re.match(day_first, value):
            day, month, year = int(m[1]), int(m[3]), m[4]
        elif m := re.match(named, value):
            day, month, year = int(m[2]), months.index(m[1].lower()) + 1, m[3]
        else:
            return value
        return f"{day:02d}/{month:02d}/{year}" if 1 <= day <= 31 and 1 <= month <= 12 else value

    return df.apply(lambda column: column.map(fix))


def load(path=MASTER):
    if os.path.exists(path) and os.path.getsize(path):
        df = pd.read_csv(path, dtype=str).fillna("")
    else:
        df = pd.DataFrame()
    # Excel के खाली "Unnamed" column हटाएँ (जिनमें data है वे रहेंगे)
    df = df.drop(columns=[c for c in df.columns
                          if str(c).startswith("Unnamed") and (df[c].str.strip() == "").all()])
    df = plain_dates(merge_repeated(df))
    df = df.drop(columns=[c for c in df.columns if str(c).strip().lower() in ("payment fee", "payment date")])  # ये column हटा दिए
    if "Degree" in df.columns:
        df["Degree"] = df["Degree"].astype(str).str.replace(r"\s+", "", regex=True)  # Degree में space नहीं
    wanted = COLS + read_json("portal_settings.json").get("custom_columns", [])
    for c in wanted:
        if c not in df.columns:
            df[c] = ""
    df["Email ID"] = df["Email ID"].fillna("").str.lower()  # Email हमेशा small
    return fill_year_duration(df[wanted + [c for c in df.columns if c not in wanted]].copy())  # तय क्रम में


def save(df, path=MASTER):
    if os.path.exists(path):
        shutil.copy(path, path + ".bak")  # पिछली कॉपी सुरक्षित
    df = plain_dates(df.fillna(""))
    if "Email ID" in df.columns:
        df = df.assign(**{"Email ID": df["Email ID"].astype(str).str.lower()})
    df.to_csv(path, index=False)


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


def approve_new(new):
    """नए Admission Application Number वाले रिकॉर्ड सीधे Master में। लौटाता है: (जुड़े, छूटे हुए rows)।"""
    master = load()
    new = new.reset_index(drop=True).fillna("")
    key = new.get("Admission Application Number", pd.Series("", index=new.index)).astype(str).str.strip()
    ok = (key != "") & ~key.isin(set(master["Admission Application Number"].str.strip())) & ~key.duplicated()
    if ok.any():
        added = new[ok].assign(Status="Regular Student")
        save(pd.concat([master, added], ignore_index=True).fillna(""))
    return int(ok.sum()), new[~ok]


GRID_HTML = """<style>
body{margin:0;font-family:'Mukta','Noto Sans Devanagari',sans-serif;font-size:14px;color:#222}
.wrap{height:__H__px;overflow:auto;border:2px solid #FFD38A;border-radius:10px;background:#fff}
table{border-collapse:collapse;min-width:100%;white-space:nowrap}
th,td{border:1px solid #FFE9C7;padding:6px 12px;text-align:left}
thead tr.h{background:linear-gradient(90deg,#FFD166,#FF9F55)}thead tr.h th{position:sticky;top:0;background:linear-gradient(180deg,#FFD166,#FFB757);color:#5A1F06;font-weight:600;height:24px;z-index:2}
thead tr.f th{position:sticky;top:37px;background:#FFF3DC;padding:5px;z-index:2}
input,select{width:100%;min-width:90px;box-sizing:border-box;border:1px solid #FFD38A;border-radius:7px;padding:6px 8px;font:inherit;background:#fff;color:#222}
.find{position:relative}.find input{padding-right:34px}
.find select{position:absolute;right:1px;top:1px;bottom:1px;width:32px;min-width:0;border:0;padding:0;background:transparent;color:transparent;-webkit-appearance:none;appearance:none}
.find option{color:#222}.find:after{content:"▼";position:absolute;right:11px;top:50%;transform:translateY(-50%);font-size:11px;color:#8a5a00;pointer-events:none}
.find input.on{background:#FFE8A3;border-color:#E0A100}
tbody tr:nth-child(odd){background:#fff}tbody tr:nth-child(even){background:#FFF9EC}tbody tr:hover{background:#EEF7DF}
img{width:34px;height:34px;object-fit:cover;border-radius:50%;display:block}
.bar{display:flex;gap:10px;align-items:center;justify-content:space-between;padding:8px 2px}
button{border:0;border-radius:8px;padding:7px 14px;background:#FFD166;color:#5A1F06;font:inherit;font-weight:700}button:disabled{opacity:.35}
</style>
<div class="wrap"><table><thead><tr class="h"></tr><tr class="f"></tr></thead><tbody></tbody></table></div>
<div class="bar"><button id="prev">◀ पिछला</button><span id="info"></span><button id="next">अगला ▶</button></div>
<script>
const data = __DATA__, size = 100;
let page = 0, found = data.rows, order = {column: -1, way: 0};
const compare = new Intl.Collator(["hi", "en"], {numeric: true, sensitivity: "base"}).compare;
const make = (tag, text) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; return e; };
const show = v => String(v).startsWith("data:image") ? Object.assign(make("img"), {src: v}) : document.createTextNode(v);
const value = v => typeof v === "number" ? data.images[v] : v;
const inputs = data.columns.map((name, i) => {
  const head = document.querySelector(".h").appendChild(make("th", name));
  if (!name.includes("Photo")) {  // heading दबाएँ: ▲ Ascending, फिर ▼ Descending, फिर पहले जैसा
    head.style.cursor = "pointer";
    head.appendChild(make("span", " ⇅")).className = "arrow";
    head.onclick = () => {
      order = order.column !== i ? {column: i, way: 1} : order.way === 1 ? {column: i, way: -1} : {column: -1, way: 0};
      document.querySelectorAll(".arrow").forEach(a => a.textContent = " ⇅");
      if (order.column === i) head.querySelector(".arrow").textContent = order.way === 1 ? " ▲" : " ▼";
      page = 0; filter();
    };
  }
  const box = make("input"); box.placeholder = "🔎 खोजें...";
  if (name.includes("Photo")) box.style.visibility = "hidden";
  box.oninput = () => { page = 0; filter(); };
  const th = document.querySelector(".f").appendChild(make("th")), menu = make("select");
  [["", "▼ सभी"], ["blank", "⬜ खाली cell"], ["full", "✅ भरे cell"]].forEach(([v, t]) => menu.appendChild(make("option", t)).value = v);
  menu.onchange = () => { box.placeholder = menu.value ? menu.options[menu.selectedIndex].text : "🔎 खोजें..."; box.classList.toggle("on", !!menu.value); box.oninput(); };
  const find = th.appendChild(make("div"));
    find.className = "find";
    find.append(box, menu);
  box.menu = menu;
  return box;
});
function words(text) {  // "ram, sita" → इनमें से कोई भी; सिर्फ़ number हों तो space से भी अलग
  return text.toLowerCase().split(/[,;\\n\\t]+/).map(p => p.trim())
    .flatMap(p => /^[0-9 ]+$/.test(p) ? p.split(/ +/) : [p]).filter(p => p);
}
function filter() {
  const terms = inputs.map((box, i) => [i, words(box.value)]).filter(t => t[1].length);
  found = data.rows.filter(row => terms.every(([i, list]) => list.some(q => String(row[i]).toLowerCase().includes(q))));
  inputs.forEach((box, i) => {
    if (box.menu.value) found = found.filter(row => (String(row[i]).trim() === "") === (box.menu.value === "blank"));
  });
  if (order.way) found = [...found].sort((a, b) => order.way * compare(String(a[order.column]), String(b[order.column])));
  draw();
}
function draw() {
  const body = document.querySelector("tbody"); body.textContent = "";
  found.slice(page * size, (page + 1) * size).forEach(row => {
    const tr = body.appendChild(make("tr"));
    const number = data.rows.indexOf(row);
    row.forEach((v, i) => {
      const td = tr.appendChild(make("td"));
      td.appendChild(show(data.columns[i].includes("Photo") ? value(v) || "" : v));
      const colour = (data.colours || {})[number + "," + i];
      if (colour) td.style.cssText = colour;
    });
  });
  const pages = Math.max(1, Math.ceil(found.length / size));
  document.getElementById("info").textContent = found.length + " records · पेज " + (page + 1) + " / " + pages;
  document.getElementById("prev").disabled = page === 0;
  document.getElementById("next").disabled = page >= pages - 1;
}
document.getElementById("prev").onclick = () => { page--; draw(); };
document.getElementById("next").onclick = () => { page++; draw(); };
draw();
const top2 = document.querySelector(".h").offsetHeight + "px";  // search वाली line heading के ठीक नीचे
document.querySelectorAll(".f th").forEach(th => th.style.top = top2);
</script>"""


def show_list(data, **options):
    """हर list के लिए एक जैसी table: heading के नीचे हर column का search box।"""
    colours = {}
    if hasattr(data, "_compute"):  # रंग वाली (styled) table: रंग साथ रखें
        data._compute()
        colours = {f"{r},{c}": ";".join(f"{k}:{v}" for k, v in css) for (r, c), css in data.ctx.items() if css}
        data = data.data
    if not isinstance(data, pd.DataFrame) or not len(data.columns):
        return st.dataframe(data, **options)
    frame = data.fillna("").astype(str)
    images, rows = [], frame.values.tolist()
    for i, name in enumerate(frame.columns):
        if "Photo" in str(name):  # एक ही तस्वीर बार-बार न भेजें
            seen = {}
            for row in rows:
                if row[i].startswith("data:image"):
                    if row[i] not in seen:
                        seen[row[i]] = len(images)
                        images.append(row[i])
                    row[i] = seen[row[i]]
    payload = json.dumps({"columns": [str(c) for c in frame.columns], "rows": rows, "images": images, "colours": colours},
                         ensure_ascii=False).replace("</", "<\\/")
    height = options.get("height")
    height = height if isinstance(height, int) else min(460, 100 + 36 * max(len(frame), 1))
    components.html(GRID_HTML.replace("__H__", str(height)).replace("__DATA__", payload), height=height + 56)


EDIT_GRID_HTML = """<!doctype html><meta charset="utf-8"><style>
body{margin:0;font-family:'Mukta','Noto Sans Devanagari',sans-serif;font-size:14px;color:#222}
.wrap{overflow:auto;border:2px solid #FFD38A;border-radius:10px;background:#fff}
table{border-collapse:collapse;min-width:100%;white-space:nowrap}
th,td{border:1px solid #FFE9C7;padding:6px 12px;text-align:left}
thead tr.h{background:linear-gradient(90deg,#FFD166,#FF9F55)}thead tr.h th{position:sticky;top:0;background:linear-gradient(180deg,#FFD166,#FFB757);color:#5A1F06;font-weight:600;height:24px;z-index:2;cursor:pointer}
thead tr.f th{position:sticky;top:37px;background:#FFF3DC;padding:5px;z-index:2}
input,select{width:100%;min-width:90px;box-sizing:border-box;border:1px solid #FFD38A;border-radius:7px;padding:6px 8px;font:inherit;background:#fff;color:#222}
.find{position:relative}.find input{padding-right:34px}
.find select{position:absolute;right:1px;top:1px;bottom:1px;width:32px;min-width:0;border:0;padding:0;background:transparent;color:transparent;-webkit-appearance:none;appearance:none}
.find option{color:#222}.find:after{content:"▼";position:absolute;right:11px;top:50%;transform:translateY(-50%);font-size:11px;color:#8a5a00;pointer-events:none}
.find input.on{background:#FFE8A3;border-color:#E0A100}
tbody tr:nth-child(odd){background:#fff}tbody tr:nth-child(even){background:#FFF9EC}tbody tr:hover{background:#EEF7DF}
td.edit{padding:3px 5px}td.edit input,td.edit select{border-color:#E0A100;background:#FFFBEA}
.bar{display:flex;gap:10px;align-items:center;justify-content:space-between;padding:8px 2px}
button{border:0;border-radius:8px;padding:7px 14px;background:#FFD166;color:#5A1F06;font:inherit;font-weight:700}button:disabled{opacity:.35}
</style>
<div class="wrap"><table><thead><tr class="h"></tr><tr class="f"></tr></thead><tbody></tbody></table></div>
<div class="bar"><button id="prev">◀ पिछला</button><span id="info"></span><button id="next">अगला ▶</button></div>
<script>
const size = 100, edits = {};
let args, last = "", rows = [], found = [], page = 0, order = {column: -1, way: 0}, inputs = [], timer;
const compare = new Intl.Collator(["hi", "en"], {numeric: true, sensitivity: "base"}).compare;
const make = (tag, text) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; return e; };
const post = (type, extra) => window.parent.postMessage(Object.assign({isStreamlitMessage: true, type}, extra), "*");
const send = () => post("streamlit:setComponentValue", {dataType: "json", value: {edits, shown: found}});
function head() {
  args.columns.forEach((name, i) => {
    const th = document.querySelector(".h").appendChild(make("th", args.labels[name] || name));
    const arrow = th.appendChild(make("span", " ⇅"));
    arrow.className = "arrow";
    th.onclick = () => {
      order = order.column !== i ? {column: i, way: 1} : order.way === 1 ? {column: i, way: -1} : {column: -1, way: 0};
      document.querySelectorAll(".arrow").forEach(a => a.textContent = " ⇅");
      if (order.column === i) arrow.textContent = order.way === 1 ? " ▲" : " ▼";
      page = 0; filter(); send();
    };
    const box = make("input"); box.placeholder = "🔎 खोजें...";
    box.oninput = () => { page = 0; filter(); clearTimeout(timer); timer = setTimeout(send, 700); };
    const cellHead = document.querySelector(".f").appendChild(make("th")), menu = make("select");
    [["", "▼ सभी"], ["blank", "⬜ खाली cell"], ["full", "✅ भरे cell"]].forEach(([v, t]) => menu.appendChild(make("option", t)).value = v);
    menu.onchange = () => { box.placeholder = menu.value ? menu.options[menu.selectedIndex].text : "🔎 खोजें..."; box.classList.toggle("on", !!menu.value); page = 0; filter(); send(); };
    const find = cellHead.appendChild(make("div"));
    find.className = "find";
    find.append(box, menu);
    box.menu = menu;
    inputs.push(box);
  });
}
function words(text) {  // "ram, sita" → इनमें से कोई भी; सिर्फ़ number हों तो space से भी अलग
  return text.toLowerCase().split(/[,;\\n\\t]+/).map(p => p.trim())
    .flatMap(p => /^[0-9 ]+$/.test(p) ? p.split(/ +/) : [p]).filter(p => p);
}
function filter() {
  const terms = inputs.map((box, i) => [i, words(box.value)]).filter(t => t[1].length);
  found = rows.map((r, n) => n).filter(n => terms.every(([i, list]) => list.some(q => rows[n][i].toLowerCase().includes(q))));
  inputs.forEach((box, i) => {
    if (box.menu.value) found = found.filter(n => (String(rows[n][i]).trim() === "") === (box.menu.value === "blank"));
  });
  if (order.way) found.sort((a, b) => order.way * compare(rows[a][order.column], rows[b][order.column]));
  draw();
}
function cell(n, i) {
  const name = args.columns[i], td = make("td");
  if (args.locked.includes(name)) {
    if (name.includes("Photo") && rows[n][i]) td.appendChild(Object.assign(make("img"), {src: args.images[+rows[n][i]]})).style.cssText = "width:34px;height:34px;object-fit:cover;border-radius:50%";
    else td.textContent = rows[n][i];
    return td;
  }
  td.className = "edit";
  const options = args.choices[name];
  const field = make(options ? "select" : "input");
  if (options) [...new Set(["", ...options, rows[n][i]])].forEach(o => field.appendChild(make("option", o)).value = o);
  field.value = rows[n][i];
  field.dataset.column = i;
  field.onchange = () => { rows[n][i] = field.value; (edits[n] = edits[n] || {})[name] = field.value; send(); };
  field.onkeydown = e => {  // Enter: अगली row का वही खाना
    if (e.key !== "Enter") return;
    const next = td.parentNode.nextSibling;
    if (next) next.querySelector('[data-column="' + i + '"]').focus(); else field.blur();
  };
  td.appendChild(field);
  return td;
}
function draw() {
  const body = document.querySelector("tbody"); body.textContent = "";
  const pages = Math.max(1, Math.ceil(found.length / size));
  page = Math.min(page, pages - 1);
  found.slice(page * size, (page + 1) * size).forEach(n => {
    const tr = body.appendChild(make("tr"));
    args.columns.forEach((name, i) => tr.appendChild(cell(n, i)));
  });
  document.getElementById("info").textContent = found.length + " records · पेज " + (page + 1) + " / " + pages;
  document.getElementById("prev").disabled = page === 0;
  document.getElementById("next").disabled = page >= pages - 1;
}
document.getElementById("prev").onclick = () => { page--; draw(); };
document.getElementById("next").onclick = () => { page++; draw(); };
window.addEventListener("message", event => {
  if (event.data.type !== "streamlit:render") return;
  const text = JSON.stringify(event.data.args);
  if (text === last) return;  // वही data: टाइपिंग और cursor न छेड़ें
  const first = !last;
  last = text; args = event.data.args;
  rows = args.rows.map(r => r.slice());
  Object.entries(edits).forEach(([n, cells]) => Object.entries(cells).forEach(([name, v]) => rows[n][args.columns.indexOf(name)] = v));
  if (first) head();
  document.querySelector(".wrap").style.height = args.height + "px";
  filter();
  const top = document.querySelector(".h").offsetHeight + "px";  // search वाली line heading के ठीक नीचे
  document.querySelectorAll(".f th").forEach(th => th.style.top = top);
  post("streamlit:setFrameHeight", {height: args.height + 56});
});
post("streamlit:componentReady", {apiVersion: 1});
</script>"""


def grid_edit(view, key, locked, choices=None, labels=None):
    """भरने वाली table: हर column पर sort और search। लौटाता है (सारी rows, अभी दिख रही rows)।"""
    folder = os.path.join(tempfile.gettempdir(), "portal_edit_grid")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(EDIT_GRID_HTML)
    component = components.declare_component("portal_edit_grid", path=folder)
    data = view.fillna("").astype(str)
    rows = data.values.tolist()
    images = []  # एक ही तस्वीर बार-बार न भेजें
    for i, name in enumerate(data.columns):
        if "Photo" in str(name):
            seen = {}
            for row in rows:
                if row[i].startswith("data:image"):
                    if row[i] not in seen:
                        seen[row[i]] = str(len(images))
                        images.append(row[i])
                    row[i] = seen[row[i]]
                else:
                    row[i] = ""
    value = component(images=images, columns=list(data.columns), rows=rows, locked=locked, choices=choices or {}, labels=labels or {},
                      height=min(460, 100 + 42 * max(len(rows), 1)),
                      key=f"{key}{hash((tuple(data.index), str(rows)))}", default=None) or {}
    for n, cells in value.get("edits", {}).items():
        for name, text in cells.items():
            data.iat[int(n), data.columns.get_loc(name)] = text
    shown = value.get("shown")
    return data, data if shown is None else data.iloc[shown]


def search_pattern(text):
    """'ram, sita, laxman' → इनमें से कोई भी। सिर्फ़ number हों तो space से भी अलग।"""
    parts = []
    for part in re.split(r"[,;\n\t]+", text):
        part = part.strip()
        parts += part.split() if re.fullmatch(r"[\d\s]+", part) else [part]
    return "|".join(re.escape(x) for x in parts if x)


def filter_bar(df, key):
    """एक ही line में: column चुनें, खोजें, और Ascending / Descending क्रम।"""
    a, b, c, d = st.columns([2, 3, 2, 2])
    every = "सभी column"
    where = a.selectbox("🔎 किसमें खोजें", [every] + list(df.columns), key=key + "_where")
    text = b.text_input("खोजें", key=key + "_text", placeholder="ram, sita या blank (खाली)").strip()
    by = c.selectbox("↕️ Sort column", ["-- नहीं --"] + list(df.columns), key=key + "_by")
    down = d.selectbox("क्रम", ["▲ Ascending", "▼ Descending"], key=key + "_way").startswith("▼")
    words = [w.strip() for w in re.split(r"[,;\n\t]+", text) if w.strip()]
    blank = any(w.lower() in ("blank", "खाली", "ब्लैंक") for w in words)  # खाली cell खोजें
    pattern = search_pattern(",".join(w for w in words if w.lower() not in ("blank", "खाली", "ब्लैंक")))
    if pattern or blank:
        cells = df[list(df.columns) if where == every else [where]].fillna("").astype(str)
        hit = cells.apply(lambda col: col.str.contains(pattern, case=False, regex=True) if pattern
                          else pd.Series(False, index=col.index))
        if blank:
            hit |= cells.apply(lambda col: col.str.strip() == "")
        df = df[hit.any(axis=1)]
    if len(df.columns) <= 8:  # छोटी table: हर column का अलग filter, एक ही line में
        st.markdown(f"""<style>.st-key-{key}_cf [data-testid="stHorizontalBlock"]{{flex-wrap:nowrap;overflow-x:auto}}
.st-key-{key}_cf [data-testid="stColumn"]{{min-width:150px!important;flex:1 0 150px!important}}</style>""",
                    unsafe_allow_html=True)
        with st.container(key=key + "_cf"):
            for box, name in zip(st.columns(len(df.columns)), list(df.columns)):
                choices = sorted(set(df[name].fillna("").astype(str)) - {""})
                picked = box.multiselect(name, choices, key=f"{key}_col_{name}", placeholder="सभी")
                if picked:
                    df = df[df[name].fillna("").astype(str).isin(picked)]
    if by in df.columns:
        values = df[by].fillna("").astype(str)
        numbers = pd.to_numeric(values, errors="coerce")
        keys = numbers if numbers.notna().sum() >= (values != "").sum() else values.str.lower()
        df = df.loc[keys.sort_values(ascending=not down, kind="stable").index]
    return df


def search(df, key):
    q = st.text_input("🔍 नाम या Admission Application Number से खोजें", key=key)
    pattern = search_pattern(q)
    if pattern:
        hit = df["Student Name"].str.contains(pattern, case=False) | df["Admission Application Number"].str.contains(pattern, case=False)
        df = df[hit]
    df = filter_bar(df, key)
    return df


def edit_marks(columns, key):
    df = load()
    view = search(df, key + "q")[["Admission Application Number", "Student Name", "Degree"] + columns]
    new = st.data_editor(view, disabled=["Admission Application Number", "Student Name", "Degree"], hide_index=True, use_container_width=True, key=f"{key}{hash(tuple(view.index))}")
    if st.button("💾 Save करें", type="primary", key=key + "s"):
        df.loc[new.index, columns] = new[columns]
        save(df)
        done("Save हो गया।")
    list_tools(new)


def table(df, limit=300):
    show_list(df.reset_index(drop=True).rename_axis("#").rename(lambda i: i + 1).reset_index())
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
    if "Admission Application Number" in df.columns:
        if switch("ltp" + key, "📷 Photo column चालू है", "📷 Photo column जोड़ें"):
            printed.insert(1, "Photo", [p or "" for p in student_photos(df["Admission Application Number"], 140)])
    titles = [(college_name(), 22, "#0F2A4A"), (f"{ss.get('page', '')} सूची", 17, "#0F2A4A")]
    page = print_page(printed, titles, len(printed.columns) > 6, 11, "'Mukta', 'Noto Sans Devanagari', sans-serif", 18, college_logo())
    components.html(page, height=460, scrolling=True)  # ऊपर Print और PDF के button
    st.download_button("📥 Excel", excel(view), "list.xlsx", key="ltx" + key)


def page_new():
    years = read_json("portal_settings.json").get("admission_years", ["2026"])
    seen = pd.to_numeric(load()["Admission Year"].str.extract(r"(20\d\d)")[0], errors="coerce").dropna()
    with st.container(border=True):  # form नहीं, ताकि अपने आप वाले column तुरंत बदलें
        def pair():  # दो-दो की line, ताकि mobile पर भी क्रम यही रहे
            return st.columns(2)
        r = {}
        n = ss.get("new_form_no", 0)  # बदलते ही सारे खाने खाली
        a, b = pair()
        academic = a.empty()  # Admission Year चुनने के बाद नीचे भरता है
        r["Admission Year"] = b.selectbox("Admission Year", years)
        newest = max([int(x) for x in seen] + [int(y) for y in [str(r["Admission Year"])[:4]] if y.isdigit()], default="")
        r["Academic Year"] = str(newest)
        academic.text_input("Academic Year (अपने आप)", r["Academic Year"], disabled=True)
        a, b = pair()
        r["Admission Session"] = session_for(r["Admission Year"])
        a.text_input("Admission Session (अपने आप)", r["Admission Session"], disabled=True)
        r["Admission Application Number"] = b.text_input("Admission Application Number *", key=f"new{n}_Admission Application Number")
        r["Student Abc Id"] = st.text_input("Student Abc Id", key=f"new{n}_Student Abc Id")
        a, b = pair()
        r["Student Name"] = a.text_input("Student Name *", key=f"new{n}_Student Name")
        r["Father Name"] = b.text_input("Father Name", key=f"new{n}_Father Name")
        a, b = pair()
        r["Mother Name"] = a.text_input("Mother Name", key=f"new{n}_Mother Name")
        r["Date of Birth"] = b.text_input("Date of Birth (DD/MM/YYYY)", key=f"new{n}_Date of Birth")
        a, b = pair()
        r["Gender"] = a.selectbox("Gender", ["Female", "Male", "Other"], key=f"new{n}_Gender")
        r["Category"] = b.selectbox("Category", ["General", "OBC", "SC", "ST"], key=f"new{n}_Category")
        a, b = pair()
        r["Mobile Number"] = a.text_input("Mobile Number", key=f"new{n}_Mobile Number")
        r["Email ID"] = b.text_input("Email ID", key=f"new{n}_Email ID")
        r["Address"] = st.text_area("Address", key=f"new{n}_Address")
        a, b = pair()
        r["Eligibility"] = a.text_input("Eligibility (जैसे 12th)", key=f"new{n}_Eligibility")
        a, b = pair()
        r["Subject Code"] = a.text_input("Subject Code", key=f"new{n}_Subject Code")
        r["Subject"] = b.text_input("Subject", key=f"new{n}_Subject")
        a, b = pair()
        r["Degree"] = a.text_input("Degree (जैसे B.A.)", key=f"new{n}_Degree")
        r["Branch"] = b.text_input("Branch", key=f"new{n}_Branch")
        a, b = pair()
        r["Minor Subjects"] = a.text_input("Minor Subjects", key=f"new{n}_Minor Subjects")
        r["MDC Subjects"] = b.text_input("MDC Subjects", key=f"new{n}_MDC Subjects")
        a, b = pair()
        r["Vocational Subjects"] = a.text_input("Vocational Subjects", key=f"new{n}_Vocational Subjects")
        r["PW/Ap/CE Subjects"] = b.text_input("PW/Ap/CE Subjects", key=f"new{n}_PW/Ap/CE Subjects")
        a, b = pair()
        r["Admission Fee"] = a.text_input("Admission Fee", key=f"new{n}_Admission Fee")
        r["Scholarship Name"] = b.text_input("Scholarship Name", key=f"new{n}_Scholarship Name")
        a, b = pair()
        r["Admission Date"] = a.text_input("Admission Date (DD/MM/YYYY)", key=f"new{n}_Admission Date")
        r["Duration"] = b.text_input("Duration (साल)", placeholder="खाली छोड़ें तो Degree से अपने आप", key=f"new{n}_Duration")
        row = pd.DataFrame([{k: str(v).strip() for k, v in r.items()}])
        year_now = fill_year_duration(pd.concat([load(), row], ignore_index=True).fillna(""))["Current Year"].iloc[-1]
        if not (row["Degree"].iloc[0] or row["Duration"].iloc[0]):
            year_now = "Degree भरने पर दिखेगा"
        st.text_input("Current Year (अपने आप)", year_now, disabled=True)
        if st.button("✅ जमा करें", type="primary", use_container_width=True):
            r = {k: str(v).strip() for k, v in r.items()}
            if r["Student Name"] and approve_new(pd.DataFrame([r]))[0]:
                ss.new_form_no = n + 1
                done(f"{r['Student Name']} का प्रवेश Approve होकर Master में जुड़ गया।")
            else:
                st.error("नाम व Admission Application Number भरें; यह Number पहले से नहीं होना चाहिए।")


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
    known["application number"] = "Admission Application Number"
    return plain_dates(df.rename(columns=lambda c: known.get(str(c).strip().lower().rstrip("."), str(c).strip())).fillna(""))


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


# Excel के अलग-अलग heading -> app के column
ADMISSION_HEADINGS = {
    "Admission Application Number": "applicationnumber applicationno admissionapplicationnumber admissionapplicationno appno applicationid applicationformnumber applicationformno formnumber formno",
    "Student Abc Id": "studentabcid abcid abcidno abcidnumber",
    "Student Name": "studentname applicantname candidatename nameofstudent nameofapplicant name",
    "Father Name": "fathername fathersname nameoffather",
    "Mother Name": "mothername mothersname nameofmother",
    "Date of Birth": "dateofbirth dob birthdate",
    "Mobile Number": "mobilenumber mobileno mobile contactnumber contactno",
    "Email ID": "emailid email",
    "Eligibility": "eligibility eligibilityname",
    "Subject Code": "subjectcode subcode",
    "Subject": "subject subjectname",
    "Degree": "degree degreename coursename course classname class programme program programmename programname",
    "Branch": "branch branchname",
    "Current Year": "currentyear year",
    "Admission Fee": "admissionfee admissionfees",
    "Admission Date": "admissiondate dateofadmission",
    "Scholarship Name": "scholarshipname scholarship",
    "Roll No.": "rollno rollnumber",
    "Enrollment No.": "enrollmentno enrollmentnumber enrolmentno enrolmentnumber",
    "Unique ID": "uniqueid",
}


def heading_key(value):
    return re.sub(r"[^0-9a-z]", "", str(value).lower())


# Column mapping: हटाना / अपने नाम से रखना
DROP, KEEP = "❌ हटाएँ", "➕ इसी नाम से रखें"
SYSTEM = ["Academic Year", "Admission Year", "Admission Session", "Status", "File Type", "Uploaded File Name"]


def capital_data(df):
    """Upload हुई फ़ाइल का data CAPITAL में (heading और app के अपने column वैसे ही)।"""
    out = df.copy()
    for c in out.columns:
        if c == "Email ID":  # Email हमेशा small
            out[c] = out[c].fillna("").astype(str).str.lower()
        elif c not in SYSTEM and c not in NO_CASE:
            out[c] = out[c].fillna("").astype(str).str.upper()
    return out


def clean_headings(df):
    """ऊपर title की लाइनें हों तो असली heading वाली row ढूँढें, दोहरे column हटाएँ।"""
    numbers = set(ADMISSION_HEADINGS["Admission Application Number"].split())
    if not numbers & {heading_key(c) for c in df.columns}:
        for i in range(min(15, len(df))):
            heads = [str(v).strip() for v in df.iloc[i].fillna("")]
            if numbers & {heading_key(v) for v in heads}:
                df = df.iloc[i + 1:].reset_index(drop=True)
                df.columns = [h or f"Column {n}" for n, h in enumerate(heads, 1)]
                break
    return df.loc[:, ~df.columns.duplicated()].fillna("").copy()


def mapping_targets():
    """Dropdown में दिखने वाले column: app के, Excel format के और Master में पहले से मौजूद।"""
    names = COLS + [c for c, *_ in ADMISSION_FORMAT] + list(load().columns)
    return [c for c in dict.fromkeys(names) if c not in SYSTEM]


def guess_column(source, targets):
    """Heading पहचानकर बताएँ कि यह किस column में जाना चाहिए।"""
    if source in targets:
        return source
    key = heading_key(source)
    for target, words in ADMISSION_HEADINGS.items():
        if key and key in words.split():
            return target
    return next((t for t in targets if key and heading_key(t) == key), KEEP)


def apply_mapping(rows, mapping):
    """mapping = [(file का column, Master का column / KEEP / DROP), ...]"""
    out = rows[[c for c in SYSTEM if c in rows.columns]].copy()
    # जिस column का नाम पहले से सही है, उसका data पहले
    for source, target in sorted(mapping, key=lambda m: m[0] != m[1]):
        if target == DROP:
            continue
        name = source if target == KEEP else target
        values = rows[source].fillna("").astype(str).str.strip()
        if name not in out.columns:
            out[name] = values
        else:  # दो column एक में: खाली जगह भरें
            empty = out[name].fillna("").astype(str).str.strip() == ""
            out.loc[empty, name] = values[empty]
    if "Admission Application Number" in out.columns:
        out["Admission Application Number"] = out["Admission Application Number"].astype(str).str.replace(r"\.0$", "", regex=True)
    return out


def fixed_columns():
    """App के fix column, जिनके सामने file का column चुनते हैं।"""
    names = [c for c, *_ in ADMISSION_FORMAT]  # Admission format के column
    return [c for c in names if c not in SYSTEM]


def admission_columns(df):
    """अपने-आप पहचान से column बदलें (Photo का नाम मिलाने के लिए)।"""
    df = clean_headings(df)
    targets = mapping_targets()
    return apply_mapping(df, [(c, guess_column(c, targets)) for c in df.columns if c not in SYSTEM])


def fill_master(rows):
    """जो student Master में पहले से हैं, उनके सिर्फ़ खाली column भरें। लौटाता है: कितने students भरे।"""
    master = load()
    keys = master["Admission Application Number"].astype(str).str.strip()
    changed = 0
    for _, row in rows.drop_duplicates("Admission Application Number").iterrows():
        hit = master.index[(keys == row["Admission Application Number"]) & (keys != "")]
        updated = False
        for col in dict.fromkeys(COLS + list(rows.columns)):
            value = str(row.get(col, "")).strip()
            if len(hit) and col not in ("Status", "File Type", "Uploaded File Name") and value:
                if col not in master.columns:
                    master[col] = ""
                empty = hit[master.loc[hit, col].fillna("").astype(str).str.strip() == ""]
                if len(empty):
                    master.loc[empty, col] = value
                    updated = True
        changed += updated
    if changed:
        save(master)
    return changed


def pending_admissions():
    """Approve के इंतज़ार वाली admission rows (PENDING फ़ाइल से)।"""
    stage = load(PENDING)
    if "File Type" in stage.columns:
        stage = stage[stage["File Type"].fillna("").isin(["", "admission file"])]
    return stage


def pending_list():
    """Upload हुई हर फ़ाइल नीचे दिखाएँ: Approve या Delete।"""
    old = pending_admissions()
    st.subheader("📋 Approve के लिए बाकी फ़ाइलें")
    if not len(old):
        return st.info("अभी कोई फ़ाइल Approve के लिए बाकी नहीं है।")
    names = old.get("Uploaded File Name", pd.Series("", index=old.index)).fillna("").replace("", "पुरानी फ़ाइल")
    for name, rows in old.groupby(names, sort=False):
        with st.container(border=True):
            st.markdown(f"**📄 {name}** — {len(rows)} रिकॉर्ड")
            sources = [c for c in rows.columns if c not in SYSTEM and (rows[c].fillna("").astype(str).str.strip() != "").any()]
            fixed, blank = fixed_columns(), "— खाली छोड़ें —"
            guesses = {}  # app का column -> file का column (अपने-आप पहचान)
            for c in sorted(sources, key=lambda c: c not in fixed):
                guesses.setdefault(guess_column(c, fixed), c)
            st.markdown("**1️⃣ Column मिलाएँ** — हर column में अपनी file का column चुनें। एक बार चुना हुआ column दूसरी list में नहीं आएगा।")
            keys = {col: f"map_{name}_{'|'.join(sources)}_{col}" for col in fixed}
            for col, k in keys.items():
                # दोबारा लिखने से options बदलने पर भी चुनाव बना रहता है
                st.session_state[k] = st.session_state.get(k, guesses.get(col, blank))
            boxes = []
            for i, (col, k) in enumerate(keys.items()):
                if i % 2 == 0:
                    boxes = st.columns(2)
                taken = {st.session_state[other] for other in keys.values() if other != k}
                options = [blank] + [c for c in sources if c not in taken]
                if col != "Gender":
                    boxes[i % 2].selectbox(col, options, key=k)
                    continue
                left, right = boxes[i % 2].columns(2)
                source = left.selectbox(col, options, key=k)
                gender_fill = None  # file में Gender न हो या कहीं खाली हो तो दाईं तरफ़ से सब में भरें
                if source == blank or (rows[source].fillna("").astype(str).str.strip() == "").any():
                    gender_fill = right.selectbox("सब खाली में भरें", ["Female", "Male", "Other"], index=None,
                                                  placeholder="चुनें", key="gender_" + name)
            pairs = [(st.session_state[k], col) for col, k in keys.items() if st.session_state[k] in sources]
            unused = [c for c in sources if c not in {src for src, _ in pairs}]
            if unused:
                st.warning(f"ये column Master में नहीं जाएँगे: {', '.join(unused)}")
            ready = capital_data(apply_mapping(rows, pairs))  # पहले से Pending फ़ाइल भी
            if gender_fill:
                old = ready.get("Gender", pd.Series("", index=ready.index)).fillna("").astype(str).str.strip()
                ready = ready.assign(Gender=old.where(old != "", gender_fill.upper()))
            st.markdown("**2️⃣ Preview** — Approve करने पर data ऐसे जाएगा।")
            table(ready.drop(columns=["Status", "File Type", "Uploaded File Name"], errors="ignore"))
            number = ready.get("Admission Application Number", pd.Series("", index=ready.index)).astype(str).str.strip()
            if not (number != "").any():
                st.error("'Admission Application Number' के सामने file का column चुनें, तभी Approve होगा।")
            ready = ready.assign(**{"Admission Application Number": number.values})
            known = number.isin(set(load()["Admission Application Number"].astype(str).str.strip())) & (number != "")
            fresh = (number != "") & ~known & ~number.duplicated()
            st.info(f"Master में नए जुड़ेंगे: {int(fresh.sum())} · पहले से Master में: {int(known.sum())} · "
                    f"बिना Admission Application Number: {int((number == '').sum())} · दोहरे: {int((~fresh & ~known & (number != '')).sum())}")
            sure = st.selectbox("Confirmation", ["Not Confirmation", "Confirmation"], key="sure_" + name)
            a, d = st.columns(2)
            approve = a.button("✅ Approve करें", type="primary", key="ap_" + name,
                               disabled=sure != "Confirmation", use_container_width=True)
            delete = d.button("🗑️ Delete करें", key="del_" + name,
                              disabled=sure != "Confirmation", use_container_width=True)
            if approve:
                if not (number != "").any():
                    st.error("Approve नहीं हुआ: पहले Admission Application Number वाला column set करें।")
                else:
                    filled = fill_master(ready[known.values])
                    added, _ = approve_new(ready)
                    left = rows.index[(number == "").values]  # बिना Number वाले pending में ही रहें
                    save(load(PENDING).drop(rows.index.difference(left)), PENDING)
                    done(f"{name}: {added} नए प्रवेश Master में जुड़े, {filled} पुराने रिकॉर्ड का खाली data भरा गया।"
                         + (f" {len(left)} बिना Admission Application Number वाले अभी बाकी हैं।" if len(left) else ""))
            if delete:
                save(load(PENDING).drop(rows.index), PENDING)
                done(f"{name}: {len(rows)} रिकॉर्ड Delete हो गए।")


def master_list():
    """Approve के बाद Master Database में क्या है, यहीं दिखाएँ।"""
    master = load()
    st.subheader(f"✅ Master Database की list — कुल {len(master)} रिकॉर्ड")
    if not len(master):
        return st.info("Master Database अभी खाली है।")
    view = master.loc[:, (master.fillna("") != "").any()].iloc[::-1]  # नए रिकॉर्ड सबसे ऊपर
    show_list(view, hide_index=True, use_container_width=True)
    st.download_button("📥 Master list (Excel)", excel(view), "master_list.xlsx", key="upload_master_dl")


# Excel format: (column, ज़रूरी?, क्या भरें, उदाहरण)
ADMISSION_FORMAT = [
    ("Admission Application Number", True, "हर student का अलग number", "226057241"),
    ("Student Abc Id", False, "ABC ID (12 अंक)", "123456789012"),
    ("Student Name", True, "विद्यार्थी का पूरा नाम", "Asha Sharma"),
    ("Father Name", False, "पिता का नाम", "Ramesh Sharma"),
    ("Mother Name", False, "माता का नाम", "Sunita Sharma"),
    ("Date of Birth", False, "DD/MM/YYYY", "15/07/2008"),
    ("Gender", False, "Male / Female / Other", "Female"),
    ("Category", False, "General / OBC / SC / ST", "OBC"),
    ("Mobile Number", False, "10 अंक", "9999999999"),
    ("Email ID", False, "Email", "asha@example.com"),
    ("Address", False, "पूरा पता", "Gwalior"),
    ("Eligibility", False, "Eligibility Name", "12th"),
    ("Subject Code", False, "विषय का code", "101"),
    ("Subject", False, "विषय का नाम", "History"),
    ("Degree", True, "जैसे B.A., B.Sc., M.A. (UG/PG panel इसी से तय होता है)", "B.A."),
    ("Branch", False, "Major / Branch", "History"),
    ("Minor Subjects", False, "Minor विषय", "Political Science"),
    ("MDC Subjects", False, "MDC विषय", "Economics"),
    ("Vocational Subjects", False, "Vocational विषय", "Computer Application"),
    ("PW/Ap/CE Subjects", False, "Project / Apprenticeship / CE", "Community Engagement"),
    ("Admission Fee", False, "Fee की राशि", "5000"),
    ("Scholarship Name", False, "Scholarship का नाम", "Post Matric Scholarship"),
    ("Admission Date", False, "DD/MM/YYYY", "01/07/2026"),
    ("Duration", False, "कोर्स के साल", "3"),
    ("Current Year", False, "1st Year / 2nd Year / 3rd Year / 4th Year", "1st Year"),
]


def admission_format():
    """Upload के लिए खाली Excel format + भरने का तरीका।"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    book = Workbook()
    sheet = book.active
    sheet.title = "Data"
    choices = {"Gender": "Male,Female,Other", "Category": "General,OBC,SC,ST", "Current Year": ",".join(YEARS)}
    for n, (col, required, _, _) in enumerate(ADMISSION_FORMAT, 1):
        letter = get_column_letter(n)
        head = sheet.cell(1, n, col)
        head.font = Font(bold=True, color="5A1F06")
        head.fill = PatternFill("solid", fgColor="FF9F68" if required else "FFD166")
        sheet.column_dimensions[letter].width = max(len(col) + 4, 16)
        for row in range(2, 1001):
            sheet.cell(row, n).number_format = "@"  # तारीख और number जैसे लिखें वैसे रहें
        if col in choices:
            rule = DataValidation(type="list", formula1=f'"{choices[col]}"', allow_blank=True)
            sheet.add_data_validation(rule)
            rule.add(f"{letter}2:{letter}1000")
    sheet.freeze_panes = "A2"
    guide = book.create_sheet("भरने का तरीका")
    guide.append(["Column", "ज़रूरी?", "क्या भरें", "उदाहरण"])
    for col, required, text, example in ADMISSION_FORMAT:
        guide.append([col, "हाँ" if required else "नहीं", text, example])
    for letter, width in zip("ABCD", (24, 10, 55, 24)):
        guide.column_dimensions[letter].width = width
    for cell in guide[1]:
        cell.font = Font(bold=True)
    buf = io.BytesIO()
    book.save(buf)
    return buf.getvalue()


def excel_upload():
    st.caption("यहाँ सिर्फ़ Admission File upload होती है। पहले Admission Year type करें (Session अपने आप आएगा), फिर फ़ाइल डालें। Upload के बाद नीचे देखकर Approve या Delete करें।")
    st.download_button("📄 Excel Format डाउनलोड करें", admission_format(), "admission_format.xlsx", use_container_width=True)
    st.caption("'Data' sheet में पहली लाइन (heading) न बदलें, उसके नीचे data भरें। नारंगी column ज़रूरी हैं। उदाहरण दूसरी sheet में है।")
    ps = read_json("portal_settings.json")
    b, c = st.columns(2)
    year = b.text_input("📆 Admission Year (type करें)", max_chars=4, placeholder="जैसे 2026", key="adm_year_typed").strip()
    session = session_for(year) if re.fullmatch(r"20[0-9]{2}", year) else ""
    c.text_input("⏳ Session (अपने आप)", session, disabled=True)
    if not session:
        st.info("Admission Year के 4 अंक type करके Enter दबाएँ (जैसे 2026), तब Upload खुलेगा।")
        return pending_list()
    files = st.file_uploader("1 से 5 फ़ाइलें चुनें (CSV / XLSX / XLS)", type=["csv", "xlsx", "xls"],
                             accept_multiple_files=True, key=f"admfiles{ss.get('adm_upload_no', 0)}")
    if st.button("📤 Upload करें", type="primary", disabled=not files or len(files) > 5, use_container_width=True):
        frames = []
        for f in files:
            try:
                df = capital_data(clean_headings(read_any(f)))
            except Exception as e:
                st.error(f"{f.name}: फ़ाइल पढ़ी नहीं जा सकी ({e})")
                return pending_list()
            if "Academic Year" not in df.columns:
                df = df.assign(**{"Academic Year": year})
            df.to_csv("last_upload.csv", index=False)
            write_json("portal_settings.json", last_upload_name=os.path.splitext(f.name)[0])
            df = df.assign(**{"Uploaded File Name": f.name, "File Type": "admission file",
                              "Admission Year": year, "Admission Session": session, "Status": "Pending"})
            frames.append(df)
        stage = load(PENDING)
        if "Uploaded File Name" in stage.columns:  # वही फ़ाइल दोबारा डाली हो तो पुरानी बदल जाए
            same = stage["Uploaded File Name"].isin([f.name for f in files])
            if "File Type" in stage.columns:
                same &= stage["File Type"].fillna("").isin(["", "admission file"])
            stage = stage[~same]
        new = pd.concat(frames, ignore_index=True)
        save(pd.concat([stage, new], ignore_index=True).fillna(""), PENDING)
        years = ps.get("admission_years", ["2026"])
        if year not in years:  # नया साल बाकी जगह की list में भी जुड़े
            write_json("portal_settings.json", admission_years=years + [year])
        ss.adm_upload_no = ss.get("adm_upload_no", 0) + 1  # uploader खाली करें
        done(f"{len(files)} फ़ाइल के {len(new)} रिकॉर्ड Upload हुए। अब नीचे Approve या Delete करें।")
    pending_list()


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
    """हर Admission Application Number की photo (database से, वरना photos/ folder से)।"""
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


ID_COLUMNS = ["Admission Application Number", "Student Abc Id", "Enrollment No.", "Application Enrollment No.",
              "Roll No.", "Unique ID"]


def plain(value):
    """मिलान के लिए '/', '-', space हटाएँ: 'JA/23-037' और 'JA23037' एक ही।"""
    return re.sub(r"[^0-9a-z]", "", str(value).lower())


def photo_names(df):
    """फ़ाइल का नाम -> Admission Application Number. दो students से मिलने वाला नाम छोड़ा जाता है।"""
    found = {}
    for col in ID_COLUMNS:
        if col in df.columns:
            for value, number in zip(df[col], df["Admission Application Number"]):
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
    p15_heading("📷 Photo Upload", "Photo का नाम student का <b>Admission Application No., Enrollment No., Roll No.</b> या <b>Unique ID</b> रखें, जैसे <code>226057241.jpg</code>। "
                "बहुत सारी photo हों तो एक <b>ZIP</b> बनाकर डालें।")
    if "photo_note" in ss:
        st.warning(ss.pop("photo_note"))
    files = st.file_uploader("Photos या ZIP चुनें", type=["jpg", "jpeg", "png", "zip"], accept_multiple_files=True,
                             key=f"photofiles{ss.get('photo_upload_no', 0)}")
    if st.button("💾 Photos Database में Save करें", type="primary", disabled=not files, use_container_width=True):
        known = photo_names(pd.concat([load(), admission_columns(load(PENDING))], ignore_index=True).fillna(""))
        saved, skipped = save_photos(files, known)
        if skipped:
            ss.photo_note = f"{len(skipped)} photo save नहीं हुईं (नाम नहीं मिला या दो students से मिलता है): " + ", ".join(skipped[:10])
        ss.photo_upload_no = ss.get("photo_upload_no", 0) + 1  # uploader खाली करें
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
    master_list()
    st.divider()
    photo_upload()


def is_pg(degree):
    d = str(degree).lower().replace(".", "").replace(" ", "")
    return d.startswith(("m", "pg", "llm", "postgrad"))


# ---------- 3: Merge File ----------
def _upd_n(v):
    s = " ".join(str(v).split())
    return "" if s.lower() in ("nan", "none") else s

def _decode_text(raw):
    for enc in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="ignore"), "latin-1"

def _parse_spreadsheetml(text):
    """Excel 2003 'XML Spreadsheet' (.xls naam se save hui XML file)."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(text.encode("utf-8"))
    frames = []
    for ws in root.iter():
        if ws.tag.split("}")[-1] != "Worksheet":
            continue
        rows = []
        for row in ws.iter():
            if row.tag.split("}")[-1] != "Row":
                continue
            cells, col = [], 0
            for cell in row:
                if cell.tag.split("}")[-1] != "Cell":
                    continue
                idx = None
                for k, v in cell.attrib.items():
                    if k.split("}")[-1] == "Index":
                        idx = int(v)
                if idx:
                    cells += [""] * (idx - 1 - len(cells))
                data = next((d for d in cell if d.tag.split("}")[-1] == "Data"), None)
                cells.append("".join(data.itertext()) if data is not None else "")
            rows.append(cells)
        if rows:
            width = max(len(r) for r in rows)
            frames.append(pd.DataFrame([r + [""] * (width - len(r)) for r in rows]))
    return frames

def _m3_norm(v, col):
    """Match ke liye value ko ek jaisa banata hai (bade/chhote akshar, extra space, .0, date format)."""
    t = " ".join(str(_upd_n(v)).split()).casefold()
    if t.endswith(".0") and t[:-2].isdigit():
        t = t[:-2]
    if "date" in col.lower() and t:
        iso = bool(re.match(r"\d{4}-\d{1,2}-\d{1,2}", t))
        d = pd.to_datetime(t, errors="coerce", dayfirst=not iso)
        if pd.notna(d):
            t = d.strftime("%Y-%m-%d")
    return t

def _m3_raw_grid(f):
    """File ko bina heading maane, line-by-line padhta hai (sabse zyada data wali sheet)."""
    name, raw = f.name.lower(), f.getvalue()
    if name.endswith(".zip"):
        import zipfile
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            names = sorted((n for n in z.namelist() if n.lower().endswith((".xlsx", ".xls", ".csv"))
                            and not os.path.basename(n).startswith(("~$", "."))),
                           key=lambda n: (not n.lower().endswith(".xlsx"), n))
            if not names:
                raise ValueError("ZIP ke andar koi Excel / CSV file nahi mili")
            raw = z.read(names[0])
    head = raw[:4096].lstrip().lower()
    if raw[:4] == b"PK\x03\x04" or raw[:4] == b"\xd0\xcf\x11\xe0":
        engine = "openpyxl" if raw[:2] == b"PK" else "xlrd"
        frames = list(pd.read_excel(io.BytesIO(raw), engine=engine, dtype=str, header=None, sheet_name=None).values())
    elif b"urn:schemas-microsoft-com:office:spreadsheet" in raw[:8192]:
        frames = _parse_spreadsheetml(_decode_text(raw)[0])
    elif head.startswith(b"<") or b"<table" in head:
        frames = []
        for t in pd.read_html(io.StringIO(_decode_text(raw)[0])):
            if not isinstance(t.columns, pd.RangeIndex):
                top = [str(c[-1] if isinstance(c, tuple) else c) for c in t.columns]
                t = pd.concat([pd.DataFrame([top]), t.set_axis(range(t.shape[1]), axis=1)], ignore_index=True)
            frames.append(t)
    else:   # CSV / TSV: upar ki title line me kam comma hon to bhi poori line aaye
        import csv
        text = _decode_text(raw)[0]
        sample = "\n".join(text.splitlines()[:20])
        sep = max(["\t", ",", ";", "|"], key=sample.count)
        frames = [pd.DataFrame(list(csv.reader(io.StringIO(text), delimiter=sep)))]
    grids = [g.fillna("").astype(str).apply(lambda c: c.str.strip()) for g in frames]
    grids = [g for g in grids if (g != "").any().any()]
    if not grids:
        return pd.DataFrame()
    g = max(grids, key=lambda x: int((x != "").sum().sum()))
    g = g.loc[:, (g != "").any(axis=0)]
    return g.loc[(g != "").any(axis=1)]   # index = asli line no. (0 se)

def match3_update():
    ss = st.session_state
    cur = load().reset_index(drop=True)
    st.caption("जब चुने हुए सारे match column मिलेंगे, तभी Master Data में data जाएगा।")
    if ss.get("m3_wrong_last"):
        st.download_button("⬇️ Pichhle save ki galat rows (Excel)", ss["m3_wrong_last"], "galat_rows.xlsx", key="m3_wrong_last_dl")
    adm = pd.to_numeric(cur["Admission Year"], errors="coerce")
    years = sorted({int(y) for y in adm.dropna()}, reverse=True)
    if not years:
        st.info("Master Database me Admission Year nahi mila.")
        return
    y = st.selectbox("📆 1. Academic Year chunein", years, index=None, placeholder="Pehle saal chunein", key="m3_year")
    if y is None:
        return
    master_years = read_json("portal_settings.json").get("admission_years", [])
    all_years = sorted(set(years) | {int(v) for v in master_years if str(v).isdigit()}, reverse=True)
    ay = st.selectbox("🎓 2. Admission Year chunein", ["All Year"] + all_years, index=None,
                      placeholder="Admission saal ya All Year chunein", key="m3_adm_year")
    if ay is None:
        return
    pool = cur if ay == "All Year" else cur[adm == ay]
    if pool.empty:
        st.warning("Is Admission Year me koi student nahi mila.")
        return
    eli = pool["Eligibility"].fillna("").astype(str).str.strip()
    if "Eligibility Name" in pool.columns:  # पुराना data इस नाम से हो तो वह भी
        eli = eli.where(eli != "", pool["Eligibility Name"].fillna("").astype(str).str.strip())
    eligibility = st.selectbox("📚 3. Eligibility chunein", ["All Eligibility"] + sorted(set(eli) - {""}), index=None,
                               placeholder="Eligibility ya All Eligibility chunein", key="m3_eligibility")
    if eligibility is None:
        return
    if eligibility != "All Eligibility":
        pool = pool[eli == eligibility]
    deg = pool["Degree"].fillna("").astype(str).str.strip()
    degree = st.selectbox("🎓 4. Degree chunein", ["All Degree"] + sorted(set(deg) - {""}), index=None,
                          placeholder="Degree ya All Degree chunein", key="m3_degree")
    if degree is None:
        return
    if degree != "All Degree":
        pool = pool[deg == degree]
    br = pool["Branch"].fillna("").astype(str).str.strip()
    branch = st.selectbox("🌿 5. Branch chunein", ["All Branch"] + sorted(set(br) - {""}), index=None,
                          placeholder="Branch ya All Branch chunein", key=f"m3_branch_{degree}")
    if branch is None:
        return
    if branch != "All Branch":
        pool = pool[br == branch]
    st.caption(f"🔎 {len(pool)} students me khoj hogi.")

    rc = ss.get("m3_reset", 0)
    files = st.file_uploader("📤 6. File chunein (ek ya ek se zyada)", type=["csv", "xlsx", "xls", "zip"],
                             accept_multiple_files=True, key=f"m3_files_{rc}")
    if not files:
        return
    frames, meta = [], []   # meta: har row ka (file naam, line no., us file ke columns)
    heads = []
    waiting = False   # किसी file की heading line अभी चुननी बाकी
    for i, f in enumerate(files):
        try:
            g = _m3_raw_grid(f)
        except Exception as e:
            st.error(f"'{f.name}' padhne me samasya: {e}")
            return
        if g.empty:
            st.warning(f"'{f.name}' me koi data nahi mila.")
            continue
        opts = list(range(min(30, len(g))))
        st.markdown(f"**❓ '{f.name}' में किस row को Heading line मानें?**")
        preview = g.head(10).copy()
        preview.columns = [f"Col {k}" for k in range(1, preview.shape[1] + 1)]
        preview.insert(0, "Line", [n + 1 for n in preview.index])
        show_list(preview, hide_index=True, use_container_width=True)
        h = st.selectbox("Heading line चुनें", opts, index=None, placeholder="पहले Heading वाली line चुनें",
                         format_func=lambda j: f"Line {g.index[j] + 1}: " + " | ".join(v for v in g.iloc[j] if v)[:150],
                         key=f"m3_hdr_{rc}_{i}_{f.name}")
        if h is None:
            waiting = True
            continue
        names, seen_names = [], {}
        for k, v in enumerate(g.iloc[h], start=1):
            v = v or f"Khali heading {k}"
            seen_names[v] = seen_names.get(v, 0) + 1
            names.append(v if seen_names[v] == 1 else f"{v} ({seen_names[v]})")
        one = g.iloc[h + 1:].copy()
        one.columns = names
        one = one.replace(r"\s00:00:00$", "", regex=True)
        if one.empty:
            st.warning(f"'{f.name}' me heading ke neeche koi data nahi hai.")
            continue
        frames.append(one)
        heads.append(tuple(names))
        meta += [(f.name, n + 1, set(names)) for n in one.index]
    if waiting or not frames:
        return
    up = pd.concat(frames, ignore_index=True).fillna("")
    st.caption(f"📚 {len(frames)} file, kul {len(up)} rows.")
    raw = list(up.columns)
    fk = f"{rc}_{abs(hash((tuple(f.name for f in files), tuple(heads))))}"
    dbcols = [c for c in COLS if c != "Academic Year"]
    ovk = f"m3_ovr_{fk}"   # haath se kiye sudhaar: {(file row no., column): nayi value}
    ovr = ss.setdefault(ovk, {})
    for (ri, c), v in ovr.items():
        if ri < len(up) and c in up.columns:
            up.at[ri, c] = v

    st.markdown("**🔗 7. Match column chunein**")
    st.caption("Jitne column se pehchaan karni hai utne rakhein. Zyada chahiye to ➕, kam chahiye to ➖ dabayein.")
    mk = f"m3_nm_{fk}"
    ss.setdefault(mk, 3)
    pairs = []
    for i in range(ss[mk]):
        a, b = st.columns(2)
        m = a.selectbox(f"Match {i+1}: Master DB column", dbcols, index=None, placeholder="Chunein", key=f"m3_db{i}_{fk}")
        x = b.selectbox(f"Match {i+1}: apni file ki heading", raw, index=None, placeholder="Chunein", key=f"m3_f{i}_{fk}")
        pairs.append((m, x))
    ma, mb, _sp = st.columns([1, 1, 3])
    if ma.button("➕ Match column jodein", key=f"m3_madd_{fk}"):
        ss[mk] += 1
        st.rerun()
    if ss[mk] > 1 and mb.button("➖ Akhri match hatayein", key=f"m3_mdel_{fk}"):
        ss[mk] -= 1
        st.rerun()
    if any(m is None or x is None for m, x in pairs):
        return
    if len({m for m, _ in pairs}) < len(pairs) or len({x for _, x in pairs}) < len(pairs):
        st.error("Saare match column alag-alag hone chahiye.")
        return

    st.markdown("**🎯 8. Kis column ka data chahiye?**")
    st.caption("Master DB ka column chunein, phir file ka kaunsa column us me jayega. Aur column chahiye to ➕ dabayein.")
    used = {m for m, _ in pairs}
    nk = f"m3_nt_{fk}"
    ss.setdefault(nk, 1)
    src, chosen = {}, []
    for i in range(ss[nk]):
        a, b = st.columns(2)
        t = a.selectbox(f"Data {i+1}: Master DB column (jisme data jayega)",
                        [c for c in dbcols if c not in used and c not in chosen], index=None,
                        placeholder="Chunein", key=f"m3_t{i}_{fk}")
        x = b.selectbox(f"Data {i+1}: file ki heading (jahan se aayega)", raw,
                        index=raw.index(t) if t in raw else None, placeholder="Chunein",
                        key=f"m3_src{i}_{t}_{fk}")
        if t is not None:
            chosen.append(t)
            src[t] = x
    ba, bb, _sp = st.columns([1, 1, 3])
    if ba.button("➕ Ek aur column jodein", key=f"m3_add_{fk}"):
        ss[nk] += 1
        st.rerun()
    if ss[nk] > 1 and bb.button("➖ Akhri hatayein", key=f"m3_del_{fk}"):
        ss[nk] -= 1
        st.rerun()
    if len(src) < ss[nk] or any(v is None for v in src.values()):
        return
    keep = st.checkbox("File me khali ho to purani value na hatayein", value=True, key="m3_keep")

    index = {}
    for pos, r in pool.iterrows():
        k = tuple(_m3_norm(r[m], m) for m, _ in pairs)
        if all(k):
            index.setdefault(k, []).append(pos)
    seen, problems, found = {}, [], []
    status = []   # file ki har row ka (sahi?, karan)
    for (fname, n, have), r in zip(meta, up.to_dict("records")):
        k = tuple(_m3_norm(r[x], m) for m, x in pairs)
        hits = index.get(k, []) if all(k) else []
        where = {"File": fname, "File row": n}
        if len(hits) != 1:
            why = "Match value khali" if not all(k) else "Match nahi mila" if not hits else "Ek se zyada student mile"
            problems.append({**where, "Karan": why})
            status.append((False, why))
            continue
        # jis file me column hi nahi hai, us column ko chheda nahi jayega
        vals = {t: _upd_n(r[c]) if t in NO_CASE else str(_upd_n(r[c])).upper()
                for t, c in src.items() if c in have}
        if hits[0] not in seen:
            seen[hits[0]] = {}
            found.append(hits[0])
        old_vals = seen[hits[0]]
        clash = any(t in old_vals and old_vals[t] != v for t, v in vals.items())
        if clash:
            problems.append({**where, "Karan": "Student dobara, alag data"})
            status.append((False, "Student dobara, alag data (save nahi hogi)"))
            continue
        status.append((True, "Match ho gaya"))
        for t, v in vals.items():
            if not old_vals.get(t):
                old_vals[t] = v

    result, changes = cur.copy(), []
    for pos in found:
        for t, v in seen[pos].items():
            old = _upd_n(cur.at[pos, t])
            if (v == "" and keep) or v == old:
                continue
            result.at[pos, t] = v
            changes.append({"Student": _upd_n(cur.at[pos, "Student Name"]), "Column": t, "Purani value": old, "Nayi value": v})

    _fs = set(found)
    db_unmatched = [p for p in pool.index if p not in _fs]
    for box, (label, number) in zip(st.columns(4), [("Match हुए", len(found)), ("Cells बदलेंगे", len(changes)),
                                                     ("छूटी file rows", len(problems)), ("DB में बिना match", len(db_unmatched))]):
        box.metric(label, number)
    if changes:
        show_list(pd.DataFrame(changes).astype(str), hide_index=True, use_container_width=True, height=320)
    # 🟢🔴 Save se pehle poori list: sahi match = hari row, galat = laal row
    st.markdown("**📋 File ki list (save karne se pehle jaanch lein)**")
    info = pd.DataFrame([{"Result": "✅ Sahi" if ok_ else "❌ Galat", "Karan": why, "File": m[0], "Line": m[1]}
                         for (ok_, why), m in zip(status, meta)])
    view = pd.concat([info, up.rename(columns={c: f"{c} (file)" for c in info.columns if c in up.columns})
                      .reset_index(drop=True)], axis=1)
    wrong = view[view["Result"] == "❌ Galat"]
    wrong_xlsx = excel(wrong) if not wrong.empty else None
    if wrong_xlsx:
        st.download_button(f"⬇️ Galat rows Excel me export karein ({len(wrong)})", wrong_xlsx, "galat_rows.xlsx",
                           key=f"m3_wrong_{fk}")
    show = st.selectbox("Kaun si rows dekhni hain?", ["Sabhi", "Sirf sahi", "Sirf galat"], key=f"m3_show_{fk}")
    if show != "Sabhi":
        view = view[view["Result"] == ("✅ Sahi" if show == "Sirf sahi" else "❌ Galat")]
    pd.set_option("styler.render.max_elements", max(262144, view.size))
    show_list(view.style.apply(
        lambda row: ["background-color: %s; color: #000000" % ("#c6efce" if row["Result"] == "✅ Sahi" else "#ffc7ce")] * len(row),
        axis=1), hide_index=True, use_container_width=True, height=420)
    # ✏️ Galat rows yahin sudharein: value badalte hi row dobara match hoti hai aur 💚 ho jati hai
    bad_idx = [i for i, (ok_, _) in enumerate(status) if not ok_]
    if bad_idx:
        st.markdown("**✏️ Galat rows yahin sudharein**")
        st.caption("Match wali value (naam, father name wagairah) seedha table me badal dein. Sahi match hote hi row hari ho jayegi.")
        ecols = list(dict.fromkeys([x for _, x in pairs] + [c for c in src.values()]))
        ecols = [c for c in ecols if c in up.columns]
        base = up.loc[bad_idx, ecols].copy()
        base.insert(0, "Line", [meta[i][1] for i in bad_idx])
        base.insert(0, "File", [meta[i][0] for i in bad_idx])
        base.insert(0, "Karan", [status[i][1] for i in bad_idx])
        ev = ss.get(f"m3_ev_{fk}", 0)
        base = filter_bar(base, f"m3bar_{fk}")
        edited = st.data_editor(base, key=f"m3_edit_{fk}_{ev}_{hash(tuple(base.index))}", disabled=["Karan", "File", "Line"],
                                use_container_width=True, height=320)
        def _s(v):
            return "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip()
        moved = False
        for i in edited.index:
            for c in ecols:
                nv = _s(edited.at[i, c])
                if nv != _s(up.at[i, c]):
                    ovr[(int(i), c)] = nv
                    moved = True
        if moved:
            ss[f"m3_ev_{fk}"] = ev + 1
            st.rerun()
    if ovr and st.button("↩️ Haath ke sudhaar hatayein", key=f"m3_ovr_clr_{fk}"):
        ss[ovk] = {}
        ss[f"m3_ev_{fk}"] = ss.get(f"m3_ev_{fk}", 0) + 1
        st.rerun()

    # 🗄️ Master DB ki list: kaun se students ka data file se match hua, kaun sa nahi
    st.markdown("**🗄️ Master DB ki list (kis student ka data match hua)**")
    matched = set(found)
    dcols = list(dict.fromkeys(["Student Name"] + [m for m, _ in pairs] + list(src.keys())))
    dbv = pool[dcols].copy()
    dbv.insert(0, "Result", ["✅ Match hua" if p in matched else "❌ File me nahi mila" for p in pool.index])
    st.caption(f"✅ {len(matched)} students match hue, ❌ {len(db_unmatched)} students ka data file me nahi mila.")
    a, b, c = st.columns(3)
    dshow = a.selectbox("DB ki kaun si rows dekhni hain?", ["Sabhi", "Sirf match hue", "Sirf bina match"], key=f"m3_dshow_{fk}")
    dby = b.selectbox("Sort kis column se?", ["-- Nahi --"] + list(dbv.columns), key=f"m3_dsort_{fk}")
    dorder = c.selectbox("Kram", ["Ascending (A → Z / chhote se bada)", "Descending (Z → A / bade se chhota)"], key=f"m3_dorder_{fk}")
    if dby in dbv.columns:
        text = dbv[dby].fillna("").astype(str).str.strip()
        filled = text != ""
        number = pd.to_numeric(text.where(filled), errors="coerce")
        keys = number if number.notna().sum() == filled.sum() else text.str.lower().where(filled)
        # khali values hamesha neeche rahengi
        dbv = dbv.loc[keys.sort_values(ascending=dorder.startswith("A"), kind="stable", na_position="last").index]
    dun = pool.loc[dbv.index[dbv["Result"] == "❌ File me nahi mila"], dcols]  # Excel bhi isi kram me
    if dshow != "Sabhi":
        dbv = dbv[dbv["Result"] == ("✅ Match hua" if dshow == "Sirf match hue" else "❌ File me nahi mila")]
    if not dun.empty:
        st.download_button(f"⬇️ DB ke bina match students Excel me ({len(dun)})",
                           excel(dun), "db_bina_match.xlsx", key=f"m3_dbun_{fk}")
    pd.set_option("styler.render.max_elements", max(262144, dbv.size))
    show_list(dbv.style.apply(
        lambda row: ["background-color: %s; color: #000000" % ("#c6efce" if row["Result"] == "✅ Match hua" else "#ffc7ce")] * len(row),
        axis=1), hide_index=True, use_container_width=True, height=420)

    if not changes:
        st.info("Update karne layak kuch nahi mila.")
        return
    ok = st.selectbox("Update ki pushti chunein:", ["Not Confirmation", "Confirmation"], key=f"m3_ok_{rc}") == "Confirmation"
    if st.button(f"💾 Sahi data save karein ({len(found)} students)", type="primary", disabled=not ok, key=f"m3_go_{rc}"):
        try:
            if os.path.exists(MASTER):  # तारीख-समय वाला अलग backup
                shutil.copy(MASTER, f"{MASTER}.{datetime.datetime.now():%Y-%m-%d_%H%M%S}.bak")
            save(result)
        except Exception as e:
            st.error(f"Update fail hua: {e}")
        else:
            ss["m3_reset"] = rc + 1
            ss["m3_wrong_last"] = wrong_xlsx
            done(f"{len(changes)} cells update ho gaye.")


def page_approve():
    match3_update()


def college_logo():
    """GitHub में रखी 'college logo.jpg/png' फ़ाइल, प्रिंट header के लिए।"""
    name = next((p for p in sorted(os.listdir("."))
                 if p.lower().replace(" ", "").replace("_", "").replace("-", "").startswith("collegelogo")
                 and p.lower().endswith((".png", ".jpg", ".jpeg"))), "")
    name = name or next((p for p in sorted(os.listdir("."))  # न हो तो banner वाला logo
                         if "pratap" in p.lower() and p.lower().endswith((".png", ".jpg", ".jpeg"))), "")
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
    else:  # logo न हो तो भी heading की lines एक के नीचे एक
        top = f"<div class='text'>{top}</div>"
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
    basic = ["Admission Application Number", "Student Name", "Father Name", "Mother Name", "Category", "Mobile Number", "Subject", "Remark"]
    columns = st.multiselect("Columns", list(df.columns), default=[c for c in ps.get("print_columns", basic) if c in df.columns], key="pcols")
    columns = columns or ["Admission Application Number", "Student Name"]
    a, b, c = st.columns(3)
    order = a.selectbox("🔀 क्रम", ["Student Name", "Admission Application Number", "Roll No.", "Unique ID", "Subject", "जैसा Data में है"])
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
        rows = filter_bar(keep[["Admission Application Number", "Student Name", "Remark"]], "rembar")
        notes = st.data_editor(rows, disabled=["Admission Application Number", "Student Name"],
                               hide_index=True, use_container_width=True, key=f"rem{hash(tuple(rows.index))}")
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
        printed.insert(1, "Photo", [p or "" for p in student_photos(df.loc[keep.index, "Admission Application Number"], 140)])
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

    basic = [col, "Admission Application Number", "Student Name", "Father Name", "Subject"]
    columns = st.multiselect("Columns", list(df.columns), default=basic, key="np_cols" + col) or basic
    a, b = st.columns(2)
    with a:
        with_photo = switch("np_photo" + col, "📷 Photo column चालू है", "📷 Photo column जोड़ें")
    landscape = b.selectbox("🖨️ पन्ना", ["Portrait (खड़ा)", "Landscape (आड़ा)"], key="np_page" + col).startswith("Land")

    view = keep.assign(Subject=subject[keep.index])[columns]
    view.insert(0, "S. No.", range(1, len(view) + 1))
    printed = view.copy()
    if with_photo:
        printed.insert(1, "Photo", [p or "" for p in student_photos(keep["Admission Application Number"], 140)])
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
        edit_marks(["Scholarship Name"], "sch")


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
                if "Eligibility" in live.columns:  # CCE वाले "Eligibility Name" में Eligibility का data
                    old = live.get("Eligibility Name", pd.Series("", index=live.index)).fillna("")
                    live["Eligibility Name"] = old.where(old != "", live["Eligibility"])
                if "Student Abc Id" in live.columns:  # Unique ID खाली हो तो CCE में ABC Id
                    old = live.get("Unique ID", pd.Series("", index=live.index)).fillna("")
                    live["Unique ID"] = old.where(old != "", live["Student Abc Id"])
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
                    "Unique Id": "Unique ID", "Unique ID": "Unique ID",
                    "Date Of Birth": "Date of Birth", "Date of Birth": "Date of Birth",
                    "Duretion": "Duration", "Duration": "Duration",
                    "Email Id": "Email ID", "Email ID": "Email ID", 
                    "Year": "Current Year", "Current Year": "Current Year",
                    "Admission Application Number": "Admission Application Number", "Admission Application Number": "Admission Application Number",
                    "Enrollment No": "Enrollment No.", "Enrollment No.": "Enrollment No."
                }
                
                filtered_cce = p7_authorized_db.copy()
                filtered_cce = filtered_cce.rename(columns=column_mapping_fixes)

                if "Admission Application Number" in filtered_cce.columns and "Admission Application Number" not in filtered_cce.columns:
                    filtered_cce["Admission Application Number"] = filtered_cce["Admission Application Number"]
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
    cols = ["Roll No.", "Admission Application Number", "Student Name", "Father Name", "CCE Marks Obtained", "CCE Attendance Status", "Remark"]
    if "Remark" not in df.columns:
        df["Remark"] = ""
    view = keep.reindex(columns=cols).fillna("")
    new, shown = grid_edit(view, f"cce{column}{subject}{year}{degree}", locked=cols[:4],
                           choices={"CCE Attendance Status": ["Present", "Absent", "Detained"]},
                           labels={"CCE Marks Obtained": f"CCE Marks (Max {maximum})", "CCE Attendance Status": "Attendance"})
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
    list_tools(shown)  # Print / Excel में वही जो table में दिख रहा है
    


def page_result():
    st.caption("Result Status में Pass, Fail या ATKT लिखें।")
    df = load()
    columns = ["Marks Obtained", "Result Status"]
    locked = ["Admission Application Number", "Student Name", "Degree"]
    if df.empty:
        return st.info("अभी कोई प्रवेश नहीं है।")
    new, shown = grid_edit(df[locked + columns], "res", locked)
    if st.button("💾 Save करें", type="primary", key="ress"):
        df.loc[new.index, columns] = new[columns]
        save(df)
        done("Result save हो गया।")
    list_tools(shown)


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
        rules = locked_rules()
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
                cell[col] = "ok2" if row["Admission Application Number"] in approved else "bad"
        marks[i] = cell
    return marks


def nep_panel(level):
    """पुराना N3 (UG) / N4 (PG) पैनल, code जस का तस; data Master से।"""
    df = load()
    if df.empty:
        return st.info("अभी कोई प्रवेश नहीं है।")
    with open(__file__, encoding="utf-8") as f:
        source = f.read()
    part = source.split("#" + "=== N3N4 ===\n")[1]
    offset = source[:source.index("#" + "=== N3N4 ===\n")].count("\n") + 1
    code = compile("\n" * offset + part, __file__, "exec")
    exec(code, {"__name__": "__main__", "MASTER": df, "IS_PG": is_pg, "LEVEL": level, "ADMIN": ss.user == "Admin", "show_list": show_list})


def locked_rules():
    """N3 में lock किए नियम Dashboard के रंगों में भी लगें।"""
    rules = dict(read_json("subject_rules.json").get("rules", {}))
    if not os.path.exists("nep_master_perma_db.db"):
        return rules
    try:
        with contextlib.closing(sqlite3.connect("nep_master_perma_db.db")) as con:
            row = con.execute("SELECT rules_json FROM locked_rules WHERE panel_prefix='ug_master'").fetchone()
    except sqlite3.Error:
        return rules
    plain_name = lambda x: re.sub(r"[^a-z]", "", x.lower())
    keys = {"minor": "Minor Subjects", "mdc": "MDC Subjects", "voc": "Vocational Subjects", "pw": "PW/Ap/CE Subjects"}
    for degree, rule in (json.loads(row[0]) if row else {}).items():
        match = next((d for d in UG_DEGREES if plain_name(d) == plain_name(degree)), None)
        if match:
            rules[match] = {keys[k]: v for k, v in rule.items() if k in keys}
    return rules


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
    """photos/<Admission Application Number>.jpg हो तो वही, वरना college का logo।"""
    images = [p for p in sorted(os.listdir(".")) if p.lower().endswith((".png", ".jpg", ".jpeg"))]
    logo = next((p for p in images if "college" in p.lower()), next((p for p in images if "pratap" in p.lower()), ""))
    default = thumbnail(logo) if logo else None
    return [picture or default for picture in student_photos(numbers)]


# इन column के शब्दों से app मिलान/गणना करता है, इसलिए इनके अक्षर नहीं बदलते
NO_CASE = ["Admission Application Number", "Academic Year", "Current Year", "Duration", "Result Status",
           "Promotion Status", "CCE Attendance Status", "File Type", "Uploaded File Name", "Email ID"]


def change_case(value, mode):
    """mode: upper = सब CAPITAL, lower = सब small, title = हर शब्द का पहला अक्षर Capital।"""
    text = str(value)
    if mode == "upper":
        return text.upper()
    if mode == "lower":
        return text.lower()
    # "1st", "2nd" जैसे शब्द वैसे ही रहें (अंक के बाद वाला अक्षर Capital नहीं होता)
    return re.sub(r"(?<![A-Za-z0-9'])[A-Za-z]+(?:'[A-Za-z]+)*", lambda m: m.group().capitalize(), text.lower())


def page_master():
    df = load()
    lock = switch("lock", "🔒 Data Lock है, खोलने के लिए दबाएँ", "🔓 Data खुला है, Lock करने के लिए दबाएँ", False)
    pending = ss.setdefault("trash", set())  # Save होने तक सिर्फ़ छुपी हुई rows
    view = df.drop(index=[i for i in pending if i in df.index])
    excel_spot = st.empty()  # filter के बाद वाली list नीचे भरी जाएगी
    grid = view.copy()
    grid.insert(0, "S.No.", range(1, len(grid) + 1))
    grid.insert(1, "📷 Photo", photos(df.loc[view.index, "Admission Application Number"]))
    first = [c for c in ["S.No.", "📷 Photo", "Academic Year", "Admission Year", "Admission Session"] if c in grid.columns]
    grid = grid[first + [c for c in grid.columns if c not in first]]
    pictures = {"📷 Photo": st.column_config.ImageColumn("📷 Photo", width="small")}
    mode = "view" if lock else ss.get("mode", "view")
    if not lock:
        buttons([("view", "🔎 Search Table"), ("delete", "🗑️ Delete Table"), ("edit", "✏️ Edit Table")], mode, "mode")
    edited = view
    if mode != "view":  # Edit / Delete में भी खोज
        grid = grid.loc[filter_bar(grid.drop(columns="📷 Photo"), "masterfind").index]
        st.caption(f"🔎 {len(grid)} रिकॉर्ड दिख रहे हैं। खोज बदलने से पहले अपने बदलाव Save कर लें।")
    version = f"{hash((tuple(grid.index), tuple(view.columns)))}{len(pending)}"  # खोज बदले तो table नई
    if mode == "view":
        # table का search / ▼ filter / क्रम: Print और Excel में भी वही list जाए
        shown = grid_edit(grid, "masterview", list(grid.columns))[1]
        edited = view.loc[shown.index]
    elif mode == "delete":
        st.caption("🔴 जिस रो को डिलीट करना है, उसे नीचे टेबल में क्लिक करके सिलेक्ट करें (रो लाल हो जाएगी), फिर Delete बटन दबाएं।")
        with st.container(key="seltable"):
            event = st.dataframe(grid, column_config=pictures, hide_index=True, use_container_width=True, height=460,
                                 on_select="rerun", selection_mode="multi-row", key="del" + version)
        picked = [grid.index[p] for p in event.selection.rows if p < len(grid)]
        if st.button(f"🗑️ Delete Selected Rows ({len(picked)})", type="primary", disabled=not picked, use_container_width=True):
            pending.update(picked)
            st.rerun()
    else:
        new = st.data_editor(grid, column_config=pictures, disabled=["S.No.", "📷 Photo"], hide_index=True,
                             use_container_width=True, height=460, key="grid" + version)
        edited = new.drop(columns=["S.No.", "📷 Photo"])
    listed = view.loc[grid.index] if mode == "delete" else edited
    excel_spot.download_button(f"📥 यही List Excel में ({len(listed)})", excel(listed), "filtered.xlsx")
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

    list_tools(listed)

    with st.expander("➕ Column जोड़ें, हटाएँ या आगे-पीछे करें"):
        name = st.text_input("नए column का नाम").strip()
        if st.button("Column जोड़ें", disabled=lock or not name or name in df.columns):
            df[name] = ""
            save(df)
            done("Column जुड़ गया।")
        extra = [c for c in df.columns if c not in COLS + read_json("portal_settings.json").get("custom_columns", [])]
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

    with st.expander("🔠 अक्षर बदलें (CAPITAL / small / Normal)"):
        allowed = [c for c in df.columns if c not in NO_CASE]
        usual = [c for c in ["Student Name", "Father Name", "Mother Name", "Address"] if c in allowed]
        every = switch("caseall", "✅ सभी Column चुने हैं", "⬜ सभी Column चुनें")
        chosen = allowed if every else st.multiselect("किन Column में बदलना है", allowed, default=usual, key="case_cols")
        styles = {"🔠 सब CAPITAL (PRIYA SHARMA)": "upper", "🔡 सब small (priya sharma)": "lower",
                  "🔤 Normal (Priya Sharma)": "title"}
        mode_name = st.radio("कैसे लिखना है", list(styles), horizontal=True, key="case_mode")
        fresh = df[chosen].fillna("").astype(str).apply(lambda col: col.map(lambda v: change_case(v, styles[mode_name])))
        differ = fresh != df[chosen].fillna("").astype(str)
        total = int(differ.to_numpy().sum()) if chosen else 0
        st.caption(f"{total} cells बदलेंगे")
        if total:
            rows = differ.any(axis=1)
            st.caption("बदलने के बाद ऐसा दिखेगा (पहले 5 record):")
            st.dataframe(fresh[rows].head(5), hide_index=True, use_container_width=True)
        if lock:
            st.info("बदलने के लिए ऊपर से Data Lock खोलें।")
        if st.button("✔️ Master Data में बदलें", type="primary", disabled=lock or not total, key="case_go"):
            df[chosen] = fresh
            save(df)
            done(f"{total} cells के अक्षर बदल दिए गए।")


def p15_heading(text, note):
    st.markdown(f"<div class='p15h'>{text}</div><div class='p15i'>{note}</div>", unsafe_allow_html=True)


def page_subject():
    df = load()
    with st.container(key="p15tool"):
        p15_heading("🎓 Degree + Branch → Subject Auto-Generator (Bracket → Duration)",
                    "🔓 इस बटन को दबाने पर: Degree कॉलम के <code>(...)</code> ब्रैकेट में नंबर लिखा है तो वह उसी रो के Duration कॉलम में "
                    "सेट होगा और Degree से ब्रैकेट हट जाएगा। फिर Subject कॉलम में <code>Degree (Branch)</code> लिखा जाएगा। उदाहरण: "
                    "Degree = <code>M.Sc.</code>, Branch = <code>Home Science</code> → Subject = <code>M.Sc. (Home Science)</code>")
        all_years = admission_year_of(df)
        picked = st.selectbox("📆 किस Admission Year में process करें", ["-- चुनें --"] + sorted(set(all_years) - {""}, reverse=True),
                              key="proc_year")
        rows = df.index[all_years == picked]  # सिर्फ़ चुने हुए साल के records
        if st.button(f"🚀 Process Degree/Branch → Subject & Duration ({len(rows)} Rows)", type="primary",
                     disabled=not len(rows), use_container_width=True):
            number = df.loc[rows, "Degree"].str.extract(r"\([^)\d]*(\d+(?:\.\d+)?)[^)]*\)")[0].dropna()
            df.loc[number.index, "Duration"] = number
            df.loc[rows, "Degree"] = df.loc[rows, "Degree"].str.replace(r"\([^)]*\)", "", regex=True).str.replace(r"\s{2,}", " ", regex=True).str.strip()
            subject = subject_names(df.loc[rows])
            subject = subject[subject != ""]
            df.loc[subject.index, "Subject"] = subject
            save(df)
            done(f"{picked}: {len(subject)} रिकॉर्ड्स process हुए, {len(number)} में Duration भरी गई।")

        st.divider()
        p15_heading("📚 Bulk Subject-Wise Duration Settings (Admin Control)",
                    "🔓 <b>अनलॉक मोड सक्रिय:</b> किसी भी विषय के सामने <b>Select Duration</b> पर दबाकर उसकी अवधि बदलें। UG = 3, PG = 2 पहले से भरा है।")
        empty = df["Degree"].str.strip() == ""
        if empty.any():
            st.warning(f"{int(empty.sum())} students की Degree खाली है। नीचे से भरें।")
            label = df.loc[empty, "Subject"].str.strip().replace("", "(Subject खाली)")
            pick = st.selectbox("किन students में भरें (Subject के हिसाब से)", ["-- चुनें --", "सभी खाली Degree वाले"] + sorted(set(label)), key="fill_pick")
            a, b = st.columns(2)
            degree = a.text_input("Degree (जैसे B.A.)", key="fill_degree").strip()
            years = b.selectbox("Duration (साल)", ["1", "2", "3", "4", "5", "6"], index=2, key="fill_duration")
            hit = label.index if pick == "सभी खाली Degree वाले" else label.index[label == pick]
            if st.button(f"💾 {len(hit)} students में Degree व Duration भरें", type="primary", use_container_width=True,
                         disabled=not (degree and len(hit))):
                df.loc[hit, "Degree"] = degree
                df.loc[hit, "Duration"] = years
                save(df)
                done(f"{len(hit)} students में Degree और Duration भर दी गई।")
            st.divider()

        names = subject_names(df)
        names = names[names != ""]
        if names.empty:
            return st.info("अभी कोई Degree वाला student नहीं है।")
        years = admission_year_of(df)
        year = st.selectbox("🎓 Admission Year चुनें", ["All Year"] + sorted(set(years[names.index]) - {""}, reverse=True),
                            key="dur_year")
        if year != "All Year":
            names = names[years[names.index] == year]
        table_df = duration_table(names, df.loc[names.index, "Duration"])  # Master Data में जो Duration है वही
        options = sorted({"1", "2", "3", "4", "5", "6"} | set(table_df["Select Duration"]))
        st.caption(f"📚 {year}: {table_df['Subject Name'].nunique()} विषय, {len(names)} students। बदलाव सिर्फ़ उसी लाइन के students पर होगा।")
        part = filter_bar(table_df, "durbar")
        new = st.data_editor(part, hide_index=True, use_container_width=True, disabled=["Subject Name", "Students"],
                             key=f"durgrid{year}{hash(tuple(part.itertuples(index=False, name=None)))}",  # data बदले तो table नई
                             height=35 * (len(part) + 1) + 3,  # पूरी list, बिना अंदर के scroll
                             column_config={"Select Duration": st.column_config.SelectboxColumn("Select Duration", options=options, required=True)})
        if st.button(f"💾 Apply & Update Durations ({year})", type="primary", use_container_width=True):
            changes = [(n, old, v) for n, old, v in zip(new["Subject Name"], part["Select Duration"], new["Select Duration"]) if v != old]
            if not changes:
                st.info("किसी विषय की Duration बदली नहीं गई।")
                return
            before = df.loc[names.index, "Duration"].fillna("").str.strip()  # बदलने से पहले वाली
            count = 0
            for name, old, value in changes:
                hit = names.index[(names == name) & (before == old)]
                df.loc[hit, "Duration"] = value
                count += len(hit)
            save(df)
            # आगे आने वाले नए students के लिए वही विषय याद रखें जिसकी अब एक ही Duration है
            touched = {n for n, _, _ in changes}
            now = {n: set(df.loc[names.index[names == n], "Duration"]) for n in touched}
            one = {n: v.pop() for n, v in now.items() if len(v) == 1}
            settings = read_json("portal_settings.json")
            by_year, every = settings.get("year_durations", {}), settings.get("durations", {})
            if year == "All Year":
                by_year = {y: {n: v for n, v in d.items() if n not in touched} for y, d in by_year.items()}
                every = {**{n: v for n, v in every.items() if n not in touched}, **one}
            else:
                by_year = {**by_year, year: {**{n: v for n, v in by_year.get(year, {}).items() if n not in touched}, **one}}
            write_json("portal_settings.json", durations=every, year_durations=by_year)
            done(f"{year}: {count} students की Duration update हो गई।")


def duration_table(names, durations):
    """हर विषय की Duration वैसी ही जैसी data में लिखी है; अलग Duration हो तो अलग लाइन।"""
    data = pd.DataFrame({"Subject Name": names, "Select Duration": durations.fillna("").str.strip()})
    return data.value_counts(sort=False).rename("Students").reset_index().sort_values(
        ["Subject Name", "Select Duration"], ignore_index=True)


def subject_names(df):
    """हर row के लिए 'Degree (Branch)'।"""
    degree = df["Degree"].str.replace(r"\([^)]*\)", "", regex=True).str.strip()
    branch = df["Branch"].str.strip()
    # Branch खाली हो तो Subject column से विषय लें ('B.A. (HISTORY)' में से HISTORY)
    subject = df["Subject"].str.strip()
    parts = []
    for d, s in zip(degree, subject):
        inside = re.match(r"^([^(]*)\((.*)\)\s*$", s)
        if inside and re.sub(r"[\W_]", "", inside[1]).lower() == re.sub(r"[\W_]", "", d).lower():
            s = inside[2].strip()
        parts.append("" if not d or re.sub(r"[\W_]", "", s).lower() == re.sub(r"[\W_]", "", d).lower() else s)
    branch = branch.where(branch != "", pd.Series(parts, index=df.index, dtype=str))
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
    one, two, three, four, five, six = st.tabs(["📢 Notice", "🖼️ Header", "🔤 नाम व Hide", "📋 Lists", "🖥️ System",
                                                "📊 Dashboard"])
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
    with five:
        numbered = ps.get("system_names", False)
        st.caption("अभी: " + ("Panel 1, Sub Panel 1.1 वाले नाम" if numbered else "असली नाम"))
        if st.button("🔁 असली नाम वापस लाएँ" if numbered else "🔢 Panel 1, 2 वाले नाम लगाएँ", type="primary", key="system_names"):
            write_json("portal_settings.json", system_names=not numbered)
            done("नाम बदल गए।")
        custom_columns_tool()
        extra_columns_tool()
    with six:
        data_dashboard()


DATA_KINDS = {"Admission": [], "ABC ID": ["Student Abc Id"], "Unique ID": ["Unique ID"], "Enrollment": ["Enrollment No."],
              "Roll No.": ["Roll No."], "Promotion": ["Promotion Status"]}


def eligibility_of(df):
    """Eligibility column (खाली हो तो Eligibility Name)।"""
    empty = pd.Series("", index=df.index)
    main = df.get("Eligibility", empty).fillna("").astype(str).str.strip()
    return main.where(main != "", df.get("Eligibility Name", empty).fillna("").astype(str).str.strip())


def eligibility_level(value):
    """12th वाले UG, Graduation वाले PG। पहचान न हो तो खाली।"""
    e = str(value).lower().replace(".", "").replace(" ", "")
    if e in ("ug", "undergraduate", "under-graduate"):
        return "UG"
    if e in ("pg", "postgraduate", "post-graduate"):
        return "PG"
    if re.search(r"12|१२|10\+2|highersec|hssc|^hsc|intermediate", e):
        return "UG"
    if re.search(r"grad|degree|bachelor|स्नातक|^(ba|bsc|bcom|bba|bca|be|btech|bed|llb|bsw|bhsc|bpharm)($|[^a-z]|hons|pass|plain)", e):
        return "PG"
    return ""


def data_status(df):
    """साल और UG/PG वार: कितने students का कौन सा data भरा है।"""
    years = admission_year_of(df)
    level = eligibility_of(df).map(eligibility_level)
    # Eligibility पहचान में न आए तो Degree से, ताकि कोई student ginti से न छूटे
    by_degree = df["Degree"].map(lambda d: "" if not str(d).strip() else ("PG" if is_pg(d) else "UG"))
    level = level.where(level != "", by_degree)
    found = [int(y) for y in years if y]
    rows = []
    for year in [str(y) for y in (range(min(found), max(found) + 1) if found else [])]:
        row = {"Session": year}
        for kind, columns in DATA_KINDS.items():
            for lv in ("UG", "PG"):
                part = df[(years == year) & (level == lv)]
                filled = len(part) if not columns else int(part[columns].fillna("").apply(
                    lambda col: col.str.strip() != "").any(axis=1).sum())
                row[f"{lv} {kind} Data"] = (filled, len(part))
        rows.append(row)
    return rows


def dashboard_html(table, names, status):
    """हर साल का एक छोटा card: गोल प्रगति-चक्र, चार रंगीन खाने और Master का Status।"""
    import html as html_lib
    css = """<style>
.dv{margin:14px 0 8px;color:#243447}
.dv-h{text-align:center;margin-bottom:10px}.dv-h b{display:block;font-size:22px;color:#243447}
.dv-key{display:flex;justify-content:center;gap:16px;font-size:13px;font-weight:700;margin-top:4px}
.dv-key span:before{content:"";display:inline-block;width:11px;height:11px;border-radius:4px;margin-right:5px}
.dv-key .g:before{background:#22A06B}.dv-key .a:before{background:#F5B82E}.dv-key .n:before{background:#C9D1DC}
.dv-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}
.dv-card{background:#fff;border-radius:22px;padding:12px;box-shadow:0 6px 20px rgba(36,52,71,.10)}
.dv-top{display:flex;align-items:center;gap:12px;margin-bottom:10px}
.dv-ring{width:58px;height:58px;border-radius:50%;display:grid;place-items:center;flex:none}
.dv-ring span{width:44px;height:44px;border-radius:50%;background:#fff;display:grid;place-items:center;font-weight:800;font-size:14px}
.dv-year{font-size:26px;font-weight:800;line-height:1.1}.dv-say{font-size:13px;font-weight:700;color:#66758A}
.dv-tiles{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px}
.dv-tile{border-radius:14px;padding:7px 2px;text-align:center;line-height:1.25}
.dv-tile i{display:block;font-style:normal;font-size:20px}.dv-tile b{display:block;font-size:10px;overflow-wrap:anywhere}
.dv-tile small{display:block;font-size:10px;font-weight:700}
.dv-tile.g{background:#DDF5E9;color:#11694A}.dv-tile.a{background:#FFF0C9;color:#8A5A00}.dv-tile.n{background:#EEF1F5;color:#8591A3}
.dv-st{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
.dv-st span{background:#EAF1FF;color:#1F4D8F;border-radius:20px;padding:3px 10px;font-size:11px;font-weight:800}
</style>"""
    kinds = (("Admission", "📝", "Admission"), ("ABC ID", "🪪", "ABC ID"), ("Unique ID", "🆔", "Unique ID"), ("Enrollment", "🎓", "Enroll"),
             ("Roll No.", "🔢", "Roll No."), ("Promotion", "⬆️", "Promotion"))
    html = (css + '<div class="dv"><div class="dv-h"><b>📊 साल वार Data</b><div class="dv-key">'
            '<span class="g">पूरा आ गया</span><span class="a">आधा</span><span class="n">बाकी</span></div></div><div class="dv-list">')
    for item, (_, row) in reversed(list(zip(status, table.iterrows()))):  # नया साल सबसे ऊपर
        tiles, ready, left = "", 0, []
        for kind, icon, title in kinds:
            columns = [f"UG {kind} Data", f"PG {kind} Data"]
            have = sum(bool(row[c]) for c in columns)
            look = ("n", "a", "g")[have]
            ready += have
            if have < 2:
                left.append(title)
            lines = "".join(f"<small>{c[:2]} {item[c][0] or ('✔' if row[c] else '—')}</small>" for c in columns)
            tiles += f'<div class="dv-tile {look}"><i>{icon}</i><b>{title}</b>{lines}</div>'
        percent = ready * 100 // len(names)
        colour = "#22A06B" if percent == 100 else "#F5B82E"
        say = "🎉 सारा data आ गया" if not left else "बाकी: " + ", ".join(left)
        states = "".join(f"<span>{html_lib.escape(part)}</span>" for part in row["Status"].split(", ") if part)
        html += (f'<div class="dv-card"><div class="dv-top"><div class="dv-ring" style="background:conic-gradient({colour} {percent}%,#E6EAF0 0)">'
                 f'<span>{percent}%</span></div><div><div class="dv-year">{row["Session"]}</div><div class="dv-say">{say}</div></div></div>'
                 f'<div class="dv-tiles">{tiles}</div><div class="dv-st">{states}</div></div>')
    return html + "</div></div>"


def show_dashboard(table, names, status, key):
    """सजे हुए गोल button से साल चुनें, फिर उसी साल का card।"""
    box = ".st-key-" + key
    st.markdown(f"""<style>
{box}{{background:linear-gradient(135deg,#243447,#3B5B85);border-radius:22px;padding:14px 14px 6px;margin-top:14px;box-shadow:0 8px 22px rgba(36,52,71,.22)}}
.stApp {box} [data-testid="stWidgetLabel"] p{{color:#fff!important;font-size:17px;font-weight:800}}
.stApp {box} [role="radiogroup"]{{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;width:100%}}
.stApp {box} :is(label[data-testid="stRadioOption"],label[data-baseweb="radio"]){{margin:0;padding:7px 16px;border-radius:30px;background:rgba(255,255,255,.14);border:2px solid rgba(255,255,255,.28);cursor:pointer}}
.stApp {box} label[data-baseweb="radio"]>div:first-child,.stApp {box} label[data-testid="stRadioOption"] div:has(+[data-testid="stMarkdownContainer"]){{display:none}}
.stApp {box} :is(label[data-testid="stRadioOption"],label[data-baseweb="radio"]) p{{color:#fff!important;font-weight:800;font-size:16px}}
.stApp {box} :is(label[data-testid="stRadioOption"],label[data-baseweb="radio"]):has(input:checked){{background:#FFD166;border-color:#FFD166;box-shadow:0 4px 14px rgba(255,209,102,.55);transform:scale(1.06)}}
.stApp {box} :is(label[data-testid="stRadioOption"],label[data-baseweb="radio"]):has(input:checked) p{{color:#243447!important}}
</style>""", unsafe_allow_html=True)
    years = table["Session"].tolist()[::-1]  # नया साल पहले
    with st.container(key=key):
        chosen = st.radio("📅 साल चुनें", years + ["सभी साल"], horizontal=True, key=key + "_pick")
    keep = [chosen in ("सभी साल", item["Session"]) for item in status]
    st.markdown(dashboard_html(table[keep], names, [item for item, k in zip(status, keep) if k]), unsafe_allow_html=True)


def strength_table(df, academic):
    """उस Academic Year में हर विषय के कितने students किस Year में हैं (Admission Year से गिनकर)।"""
    admitted = pd.to_numeric(admission_year_of(df), errors="coerce")
    duration = pd.to_numeric(df["Duration"], errors="coerce")
    number = academic - admitted + 1
    live = (number >= 1) & (number <= duration) & ~df["Status"].fillna("").str.strip().str.upper().isin(["EX-STUDENT", "DROPOUT"])
    part = df[live]
    data = pd.DataFrame({"विषय": subject_names(part).replace("", "(विषय खाली)"),
                         "Duration": duration[live].astype(int), "Year": number[live].astype(int)})
    if data.empty:
        return pd.DataFrame(columns=["विषय", "Duration", "कुल"])
    table = data.groupby(["विषय", "Duration", "Year"]).size().unstack(fill_value=0)
    table = table.reindex(columns=range(1, int(data["Duration"].max()) + 1), fill_value=0)
    table.columns = [{1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th") + " Year" for n in table.columns]
    table["कुल"] = table.sum(axis=1)
    return table.reset_index()


def show_strength(key):
    """Academic Year और Duration चुनकर विषय वार students की संख्या।"""
    import html as html_lib
    df = load()
    years = sorted({int(y) for y in admission_year_of(df) if y}, reverse=True)
    if not years:
        return
    st.markdown("""<style>
.sr-h{background:linear-gradient(135deg,#0F766E,#22A06B);border-radius:18px;padding:12px;text-align:center;margin:18px 0 8px}
.stApp .sr-h b{color:#fff;font-size:20px}
.sr{max-height:520px;overflow:auto;background:#fff;border-radius:18px;box-shadow:0 6px 20px rgba(36,52,71,.12)}
.sr table{width:100%;border-collapse:collapse;margin:0}
.sr th,.sr td{border:0!important;border-bottom:1px solid #E6EAF0!important;padding:8px 5px!important;text-align:center!important;color:#243447;font-size:14px}
.sr th{position:sticky;top:0;background:#243447;color:#fff!important;font-size:12px}
.sr td.s{text-align:left!important;font-weight:700;padding-left:10px!important;font-size:13px}
.sr td.z{color:#C9D1DC}.sr td.t{font-weight:800;background:#DDF5E9}
.sr tr.all td{background:#FFF0C9;font-weight:800}
</style><div class="sr-h"><b>👩‍🎓 विषय वार students</b></div>""", unsafe_allow_html=True)
    a, b = st.columns(2)
    academic = a.selectbox("📅 Academic Year", years, key=key + "_year")
    table = strength_table(df, academic)
    length = b.selectbox("⏳ Duration (साल)", ["सभी"] + sorted(set(table["Duration"])), key=key + "_dur")
    pattern = search_pattern(st.text_input("🔎 विषय खोजें", key=key + "_find", placeholder="जैसे B.A., HISTORY"))
    if length != "सभी":
        table = table[table["Duration"] == length]
    if pattern:
        table = table[table["विषय"].str.contains(pattern, case=False)]
    if table.empty:
        return st.info("इस चुनाव में कोई student नहीं है।")
    heads = [c for c in table.columns if c.endswith(" Year")][:int(table["Duration"].max())]  # 1st से Duration तक
    total = int(table["कुल"].sum())
    st.caption(f"{academic} में {len(table)} विषय, कुल {total} students पढ़ रहे हैं।")
    html = ('<div class="sr"><table><tr><th>विषय</th><th>Duration</th>' + "".join(f"<th>{c}</th>" for c in heads)
            + "<th>कुल</th></tr>")
    for _, row in table.iterrows():
        html += f'<tr><td class="s">{html_lib.escape(str(row["विषय"]))}</td><td>{row["Duration"]}</td>'
        html += "".join(f'<td class="{"" if row[c] else "z"}">{row[c]}</td>' for c in heads)
        html += f'<td class="t">{row["कुल"]}</td></tr>'
    html += '<tr class="all"><td class="s">कुल</td><td></td>' + "".join(f"<td>{int(table[c].sum())}</td>" for c in heads)
    st.markdown(html + f"<td>{total}</td></tr></table></div>", unsafe_allow_html=True)
    if "user" not in ss:  # Excel, Print, PDF सिर्फ़ login के बाद
        return
    report = table[["विषय", "Duration"] + heads + ["कुल"]].astype(object)
    report.loc[len(report) + len(df)] = ["कुल", ""] + [int(table[c].sum()) for c in heads] + [total]
    st.download_button("📥 Excel", excel(report), f"students_{academic}.xlsx", key=key + "_excel")
    if not switch(key + "_print", "🖨️ Print / PDF बंद करें", "🖨️ Print / PDF"):
        return
    report.insert(0, "S. No.", list(range(1, len(report))) + [""])
    titles = [(college_name(), 22, "#0F2A4A"), (f"विषय वार students — Academic Year {academic}", 17, "#0F2A4A")]
    if length != "सभी":
        titles.append((f"Duration: {length} साल", 14, "#0F2A4A"))
    page = print_page(report, titles, len(heads) > 3, 12, "'Mukta', 'Noto Sans Devanagari', sans-serif", 20, college_logo())
    components.html(page, height=460, scrolling=True)  # ऊपर Print और PDF के button


def dashboard_table():
    """(हर साल की स्थिति, ✔ वाली table, column के नाम)। Master में साल न हो तो (None, None, None)।"""
    status = data_status(load())
    if not status:
        return None, None, None
    names = [c for c in status[0] if c != "Session"]
    manual = read_json("portal_settings.json").get("dashboard_ticks", {})
    df = load()  # Master के Status column की गिनती, साल वार
    states = df["Status"].fillna("").str.strip().str.upper().replace("", "खाली")
    by_year = states.groupby(admission_year_of(df))
    counts = {y: ", ".join(f"{k}: {v}" for k, v in part.value_counts().items()) for y, part in by_year}
    rows = []
    for n, item in enumerate(status, 1):
        ticks = {c: item[c][0] > 0 or c in manual.get(item["Session"], []) for c in names}
        left = [c.replace(" Data", "") for c in names if not ticks[c]]
        rows.append({"S. No.": n, "Session": item["Session"], **ticks, "Done": sum(ticks.values()),
                     "बाकी": ", ".join(left) or "✅ पूरा",
                     "Status": counts.get(item["Session"], "")})
    return status, pd.DataFrame(rows), names


def data_dashboard():
    """हर साल का कौन सा data आ गया: app के data से अपने आप ✔, बाहर वाला data हाथ से ✔।"""
    status, table, names = dashboard_table()
    if table is None:
        return st.info("Master Data में अभी कोई Admission Year नहीं है।")
    public = switch("public_dash", "👁️ Login page पर दिख रहा है", "🙈 Login page से छिपा है",
                    read_json("portal_settings.json").get("show_dashboard", True))
    if public != read_json("portal_settings.json").get("show_dashboard", True):
        write_json("portal_settings.json", show_dashboard=public)
    eli = eligibility_of(load())
    unknown = eli[eli.map(eligibility_level) == ""].replace("", "(खाली)").value_counts()
    if len(unknown):
        st.warning("इन Eligibility की पहचान नहीं हुई, इनका UG/PG अभी Degree से लिया है: "
                   + ", ".join(f"{k}: {v}" for k, v in unknown.items()))
    show_dashboard(table, names, status, "set_year")
    show_strength("set_str")
    edit = st.expander("✏️ हाथ से ✔ लगाएँ (app के बाहर वाला data)")
    with edit:
        new = st.data_editor(table, hide_index=True, use_container_width=True, height=35 * (len(table) + 1) + 3,
                             disabled=["S. No.", "Session", "Done", "बाकी", "Status"], key=f"dash{hash(str(table.values.tolist()))}",
                             column_config={c: st.column_config.CheckboxColumn(c.replace(" Data", "")) for c in names})
        if st.button("💾 Dashboard Save करें", type="primary", use_container_width=True):
            ticks = {item["Session"]: [c for c in names if new.at[i, c] and not item[c][0]] for i, item in enumerate(status)}
            write_json("portal_settings.json", dashboard_ticks=ticks)
            done("Dashboard save हो गया।")
    st.download_button("📥 Dashboard Excel में", excel(new.assign(**{c: new[c].map({True: "✔", False: ""}) for c in names})), "dashboard.xlsx")
    with st.expander("🔢 कितने students का data भरा है (भरा / कुल)"):
        counts = pd.DataFrame([{"Session": item["Session"], **{c.replace(" Data", ""): f"{item[c][0]} / {item[c][1]}" for c in names}}
                               for item in status if any(item[c][1] for c in names)])
        if counts.empty:
            st.info("अभी किसी साल का data नहीं है।")
        else:
            st.dataframe(counts, hide_index=True, use_container_width=True)


def custom_columns_tool():
    """Sign, Remark जैसे अपने column बनाएँ या हटाएँ।"""
    mine = read_json("portal_settings.json").get("custom_columns", [])
    st.markdown(f"#### ➕ अपने Column ({len(mine)}/{MAX_CUSTOM})")
    with st.form("newcol", clear_on_submit=True):
        name = st.text_input("Column का नाम", placeholder="जैसे Student Sign, Remark").strip()
        add = st.form_submit_button("➕ Column बनाएँ", type="primary", disabled=len(mine) >= MAX_CUSTOM)
    if add:
        df = load()
        if not name or name.startswith("Unnamed"):
            st.error("सही नाम लिखें।")
        elif name.casefold() in {str(c).casefold() for c in df.columns}:
            st.error("इस नाम का column पहले से है।")
        else:
            df[name] = ""
            save(df)
            write_json("portal_settings.json", custom_columns=mine + [name])
            done(f"'{name}' column बन गया।")
    if not mine:
        return
    old = st.selectbox("हटाने वाला column", mine, key="oldcol")
    sure = st.selectbox("Confirmation", ["Not Confirmation", "Confirmation"], key="oldcol_sure_" + old)
    if st.button("🗑️ Column हटाएँ (इसका data भी हटेगा)", disabled=sure != "Confirmation"):
        df = load()
        write_json("portal_settings.json", custom_columns=[c for c in mine if c != old])
        save(df.drop(columns=old, errors="ignore"))
        done(f"'{old}' column हट गया।")


def extra_columns_tool():
    """File upload से जुड़े फालतू column देखें और एक साथ हटाएँ।"""
    df = load()
    keep = COLS + read_json("portal_settings.json").get("custom_columns", [])
    filled = {c: int((df[c].str.strip() != "").sum()) for c in df.columns if c not in keep}
    st.markdown(f"#### 🧹 फालतू Column ({len(filled)})")
    if not filled:
        st.info("कोई फालतू column नहीं है।")
        return
    show_list(pd.DataFrame({"Column": list(filled), "भरी हुई rows": list(filled.values())}), hide_index=True)
    empty = [c for c, n in filled.items() if not n]
    drop = st.multiselect("हटाने वाले column (खाली वाले पहले से चुने हैं)", list(filled), default=empty, key="extradrop")
    sure = st.selectbox("Confirmation", ["Not Confirmation", "Confirmation"], key="extra_sure_" + str(len(filled)))
    if st.button(f"🗑️ {len(drop)} Column हटाएँ", disabled=not drop or sure != "Confirmation"):
        save(df.drop(columns=drop))
        done(f"{len(drop)} column हट गए।")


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


def approved_numbers(df):
    """N3/N4 में approve हुए students के Admission Application Number।"""
    if not os.path.exists("nep_master_perma_db.db"):
        return set()
    try:
        with contextlib.closing(sqlite3.connect("nep_master_perma_db.db")) as con:
            keys = {str(k).strip() for (k,) in con.execute("SELECT student_key FROM subject_approvals")}
    except sqlite3.Error:
        return set()
    hit = df["Roll No."].str.strip().isin(keys) | df["Admission Application Number"].str.strip().isin(keys)
    return set(df.loc[hit, "Admission Application Number"])


def build_report(df):
    """Report.xlsx: 7 sheets (पुराने N5 के Master Excel जैसी)।"""
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    df = df.fillna("").reset_index(drop=True)
    for col in CHECK:
        if col not in df.columns:
            df[col] = ""
    pg = df["Degree"].map(is_pg).astype(bool)
    ug, pgs = df[~pg & (df["Degree"] != "")], df[pg]
    rules, approved = locked_rules(), approved_numbers(df)
    groups = degree_groups(ug)
    marks_ug = check_rows(ug, groups, rules, approved, [])
    marks_pg = check_rows(pgs, degree_groups(pgs), {}, approved, list(CHECK))
    fills = {"blank": "D1ECF1", "bad": "F8D7DA", "ok2": "D4EDDA"}
    names = {"Branch": "Branch", **CHECK}

    def reason(row, marks):
        parts = [f"{names[c]}: {'खाली' if k == 'blank' else 'गलत - ' + str(row[c])}" for c, k in marks.items() if k in ("blank", "bad")]
        return "; ".join(parts)

    problems = []
    for data, marks in ((ug, marks_ug), (pgs, marks_pg)):
        for i, row in data.iterrows():
            why = reason(row, marks[i])
            if why:
                problems.append({"Level": "UG" if data is ug else "PG", "Admission Application Number": row["Admission Application Number"], "Roll No.": row["Roll No."],
                                 "Student Name": row["Student Name"], "Degree": row["Degree"], "Branch": row["Branch"], "कारण": why,
                                 "Approved": "हाँ" if row["Admission Application Number"] in approved else "नहीं"})
    problems = pd.DataFrame(problems, columns=["Level", "Admission Application Number", "Roll No.", "Student Name", "Degree", "Branch", "कारण", "Approved"])

    blocks = []  # Sheet 4: Branch-wise विषय
    for branch, part in ug.groupby(ug["Branch"].replace("", "(खाली)")):
        blocks.append((branch, len(part), {t: part[c].replace("", "(खाली)").value_counts() for c, t in CHECK.items()}))
    summary = []  # Sheet 5: Degree + Branch
    for (degree, branch), part in df[df["Degree"] != ""].groupby(["Degree", "Branch"]):
        summary.append({"Degree": degree, "Branch": branch or "(खाली)", "Category": "कुल प्रवेश", "Subject": "-", "Students": len(part)})
        for col, title in CHECK.items():
            for subject, count in part[col].replace("", "(खाली)").value_counts().items():
                summary.append({"Degree": degree, "Branch": branch or "(खाली)", "Category": title, "Subject": subject, "Students": count})

    try:
        upload = pd.read_csv("last_upload.csv", dtype=str).fillna("")
    except (OSError, ValueError):
        upload = pd.DataFrame({"सूचना": ["अभी तक कोई फ़ाइल Upload नहीं हुई।"]})
    upload_name = read_json("portal_settings.json").get("last_upload_name", "Uploaded_File")

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        sheets = [("1_" + re.sub(r"[\\\\/*?:\\[\\]]", "", upload_name)[:25], upload), ("2_UG_Master_List", ug), ("3_PG_Master_List", pgs)]
        for title, data in sheets:
            data.to_excel(writer, sheet_name=title, index=False)
        # Sheet 4
        sheet4 = writer.book.create_sheet("4_Branch_Subjects")
        row = 1
        for branch, total, counts in blocks:
            sheet4.cell(row, 1, f"{branch}").font = Font(bold=True, size=13)
            sheet4.cell(row, 2, f"कुल प्रवेश: {total}").font = Font(bold=True)
            for c in range(1, 10):
                sheet4.cell(row, c).fill = PatternFill("solid", fgColor="FFF3CD")
            for k, (title, series) in enumerate(counts.items()):
                sheet4.cell(row + 1, 1 + k * 2, title).font = Font(bold=True)
                sheet4.cell(row + 1, 2 + k * 2, "Count").font = Font(bold=True)
                for r, (subject, count) in enumerate(series.items(), row + 2):
                    sheet4.cell(r, 1 + k * 2, subject)
                    sheet4.cell(r, 2 + k * 2, int(count))
            row += 3 + max([len(s) for s in counts.values()] + [1])
        sheet4.column_dimensions["A"].width = 38
        for k in range(2, 10):
            sheet4.column_dimensions[get_column_letter(k)].width = 38 if k % 2 else 10
        pd.DataFrame(summary, columns=["Degree", "Branch", "Category", "Subject", "Students"]).to_excel(writer, sheet_name="5_Degree_Branch_Summary", index=False)
        problems.to_excel(writer, sheet_name="6_Wrong_Blank_Reason", index=False)
        problems[problems["Approved"] == "हाँ"].to_excel(writer, sheet_name="7_Approved", index=False)
        # रंग: Sheet 2 और 3
        for title, data, marks in (("2_UG_Master_List", ug, marks_ug), ("3_PG_Master_List", pgs, marks_pg)):
            sheet = writer.sheets[title]
            for r, i in enumerate(data.index, 2):
                for col, kind in marks[i].items():
                    if col in data.columns and kind in fills:
                        sheet.cell(r, data.columns.get_loc(col) + 1).fill = PatternFill("solid", fgColor=fills[kind])
        for sheet in writer.book.worksheets:
            for cell in sheet[1] if sheet.title != "4_Branch_Subjects" else []:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="1A3C6E")
            if sheet.title != "4_Branch_Subjects":
                sheet.freeze_panes = "A2"
                for n in range(1, sheet.max_column + 1):
                    sheet.column_dimensions[get_column_letter(n)].width = 18
    return buf.getvalue()


def full_backup(df):
    """एक folder में: Master Data Excel, CCE Marks Excel और Photos।"""
    folder = "Admission Master Database/"
    cce_cols = ["Roll No.", "Admission Application Number", "Student Name", "Father Name", "Degree", "Branch", "Subject",
                "Current Year", "CCE Marks Obtained", "CCE Attendance Status"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(folder + "Master Data.xlsx", excel(df))
        z.writestr(folder + "Report.xlsx", build_report(df))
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
    time_download("🗃️ पूरा Backup ZIP (Data + Report + CCE + Photo)", full_backup(df), "zip")
    time_download("📑 Report Excel (7 Sheets)", build_report(df), "xlsx", "Report")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for degree, part in df.groupby(df["Degree"].replace("", "other")):
            z.writestr(f"{degree.replace('/', '-')}.xlsx", excel(part))
    time_download("🗂️ Degree-wise सभी Excel (ZIP)", buf.getvalue() if len(df) else b"", "zip")

    st.markdown("<div class='dept'>📤 Backup File Upload (Data वापस लाएँ)</div>", unsafe_allow_html=True)
    f = st.file_uploader("Backup file चुनें (CSV / XLSX / XLS / ZIP)", type=["csv", "xlsx", "xls", "zip"],
                         key=f"restore{ss.get('restore_upload_no', 0)}")
    if not f:
        return
    try:
        new = read_backup(f)
    except Exception as e:
        return st.error(f"फ़ाइल पढ़ी नहीं जा सकी: {e}")
    if new.empty or not {"Admission Application Number", "Student Name"} <= set(new.columns):
        return st.error("इसमें Admission Application Number और Student Name वाला data नहीं है।")
    st.info(f"फ़ाइल में {len(new)} रिकॉर्ड हैं, अभी Master में {len(df)} हैं।")
    sure = switch("restore", "✅ पक्का: पुराना Master data बदलेगा", "⚠️ पुराना data बदलने की पुष्टि करें")
    if st.button("💥 Backup से Data वापस लाएँ", type="primary", disabled=not sure):
        save(new)
        if f.name.lower().endswith(".zip"):  # ZIP में photos हों तो वे भी वापस
            f.seek(0)
            save_photos([f], photo_names(new))
        ss["trash"] = set()
        ss["sw_restore"] = False
        ss["restore_upload_no"] = ss.get("restore_upload_no", 0) + 1  # uploader खाली करें
        done(f"{len(new)} रिकॉर्ड वापस आ गए।")


def page_backup_locked():
    """पूरा Backup panel (Sub Panel 6.4) password से खुलता है; Logout तक खुला रहता है।"""
    if not ss.get("backup_ok"):
        st.markdown("""<style>
.st-key-lockbox{max-width:380px;margin:18px auto}
.st-key-lockbox [data-testid="stForm"]{border:0;border-radius:26px;padding:26px 24px;
 background:linear-gradient(160deg,#141E46,#3B2F6B);box-shadow:0 14px 34px rgba(20,30,70,.35)}
.st-key-lockbox .lockhead{text-align:center;color:#fff}
.st-key-lockbox .lockicon{width:78px;height:78px;margin:0 auto 10px;border-radius:50%;font-size:36px;
 display:flex;align-items:center;justify-content:center;background:linear-gradient(135deg,#FFD166,#FF8C4B);
 box-shadow:0 0 0 8px rgba(255,209,102,.18)}
.st-key-lockbox .lockhead b{display:block;font-size:22px}
.st-key-lockbox .lockhead span{font-size:14px;color:#C9C6F2}
.st-key-lockbox input{text-align:center;letter-spacing:4px;color:#3B1C32!important}
.st-key-lockbox button[data-testid="stBaseButton-primaryFormSubmit"]{border:0;border-radius:30px;
 background:linear-gradient(135deg,#FFD166,#FF8C4B)}
.st-key-lockbox button[data-testid="stBaseButton-primaryFormSubmit"] p{color:#3B1C32!important;font-weight:800}
</style>""", unsafe_allow_html=True)
        with st.container(key="lockbox"), st.form("unlock"):
            st.markdown("<div class='lockhead'><div class='lockicon'>🔒</div><b>Backup Panel Locked</b>"
                        "<span>खोलने के लिए password डालें</span></div>", unsafe_allow_html=True)
            password = st.text_input("Password", type="password", key="backup_pw",
                                     label_visibility="collapsed", placeholder="••••••••")
            st.form_submit_button("🔓 Unlock", type="primary", use_container_width=True)
        try:  # Secrets में BACKUP_PIN हो तो वही चलेगा
            real = str(st.secrets["BACKUP_PIN"] if "BACKUP_PIN" in st.secrets else st.secrets["backup_pin"])
        except Exception:
            real = "15081999"
        if password != real:
            if password:
                st.error("गलत password")
            return
        ss["backup_ok"] = True
        st.rerun()
    page_backup()
    st.divider()
    nep_panel("N6")


PAGES = {"नया प्रवेश": page_new, "Excel Upload": page_upload, "जाँच व Approve": page_approve, "प्रवेश सूची": page_list,
         "Unique ID": lambda: page_number("Unique ID"), "Roll No.": lambda: page_number("Roll No."),
         "Enrollment No.": lambda: page_number("Enrollment No."), "Scholarship": page_scholarship,
         "Promotion": page_promotion, "CCE Marks": page_cce, "Result": page_result,
         "Dashboard": page_dashboard, "UG Panel": lambda: nep_panel("UG"), "PG Panel": lambda: nep_panel("PG"), "Master Excel": lambda: nep_panel("N5"), "Download": page_download, "Master Data": page_master,
         "Subject Tools": page_subject, "Settings": page_settings, "Backup": page_backup_locked}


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
                f"<b>{name}</b><span>🌅 नया प्रवेश · सत्र {session_list()[0]}</span></div><span class='bird' style='animation-delay:-3s'>︶︶</span>"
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
                        saved = st.secrets["passwords"]
                        # पुराने नाम "Master Admin" वाला password भी चलेगा
                        real = saved["Master Admin"] if user == "Admin" and "Admin" not in saved else saved[user]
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
            ("📝", "आवेदन", "फ़ॉर्म या Excel से"), ("🧩", "Merge File", "Data Update करें"), ("🆔", "नंबर", "ID, Roll, Enrollment"),
            ("🎒", "सेवाएँ", "Scholarship, Promotion"), ("📊", "परिणाम", "CCE और Result")], 1))
        st.markdown(f"<h4 class='road'>प्रवेश से परिणाम तक</h4><div class='steps'>{cards}</div>", unsafe_allow_html=True)
        notice = read_json("notice_board_schema.json").get("notice_text", "")
        if notice and read_json("portal_settings.json").get("show_notice", True):
            with st.container(border=True):
                st.markdown("**📢 सूचना पटल**")
                st.markdown(notice)
        if read_json("portal_settings.json").get("show_dashboard", True):
            status, table, names = dashboard_table()
            if table is not None:
                # button जैसे नहीं: सजी हुई पट्टी, दबाने पर खुले / बंद हो
                with st.container(key="open_dash"), st.expander("📊 साल वार Data — देखने के लिए छुएँ"):
                    show_dashboard(table, names, status, "login_year")
                with st.container(key="open_str"), st.expander("👩‍🎓 विषय वार students — देखने के लिए छुएँ"):
                    show_strength("login_str")
    st.markdown("<div class='meadow'><span>🌱 शिक्षा की नई सुबह</span></div>", unsafe_allow_html=True)
    st.stop()

sky(small=True)
left, clock, right = st.columns([2, 3, 1], vertical_alignment="center")
left.markdown(f"👤 **{ss.user}**")
with clock:  # भारत के समय वाली चलती घड़ी
    # समय के हिसाब से design: सुबह 5-12, दोपहर 12-5, शाम 5-8, रात 8-5
    components.html("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;700;800&display=swap');
body{margin:0;font-family:Inter,'Segoe UI',sans-serif;display:flex;justify-content:flex-end;padding:4px 6px}
.card{display:none;align-items:center;white-space:nowrap;height:58px;box-sizing:border-box;color:#3B1C3A}
.time{font-size:21px;font-weight:800;line-height:1.2;font-variant-numeric:tabular-nums}
.sub{font-size:13px;color:#8A6D80}
.s1{gap:12px;background:#fff;border:1.5px solid #FFD99A;border-radius:40px;padding:0 24px 0 8px;box-shadow:0 4px 10px rgba(180,100,20,.12)}
.icon{width:42px;height:42px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:21px;background:linear-gradient(135deg,#FFD166,#FF8C4B)}
.s2{gap:16px;border-radius:14px;padding:0 20px;color:#fff;background:linear-gradient(90deg,#558B2F,#7CB342)}
.s2 .sub{color:#fff}.s2 b{font-size:14px}
.s2 .line{width:1px;height:30px;background:rgba(255,255,255,.45)}
.s2 .time{color:#FFF3A0}
.s3{background:#fff;border:1.5px solid #FFD99A;border-radius:14px;overflow:hidden;gap:20px;padding-right:20px}
.cal{align-self:stretch;width:62px;background:#FF8C4B;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1.1}
.cal b{font-size:12px}.cal strong{font-size:25px;font-weight:800}
.s4{gap:14px;border-radius:40px;padding:0 24px 0 10px;color:#fff;background:linear-gradient(90deg,#141E46,#3B2F6B);border:1.5px solid #6C63B5}
.s4 .sub{color:#C9C6F2}.s4 .time{color:#FFF3B0}
.s4 .icon{background:#2B2A5E}
.morning .s1,.noon .s3,.evening .s2,.night .s4{display:flex}
.evening .s2{background:linear-gradient(90deg,#6A2C70,#E8656A,#FF9F55)}
.noon .s3{border-color:#8CC8F5;background:#EAF6FF}
.noon .cal{background:#1E88E5}
</style>
<div class="card s1"><div class="icon">🌅</div><div><div class="time t"></div><div class="sub"><span class="wd"></span>, <span class="full"></span></div></div></div>
<div class="card s2"><div><b class="wd"></b><div class="sub full"></div></div><span class="line"></span><div class="time t"></div></div>
<div class="card s3"><div class="cal"><b class="mon"></b><strong class="day"></strong></div><div><div class="time t"></div><div class="sub"><span class="wd"></span>, <span class="yr"></span></div></div></div>
<div class="card s4"><div class="icon">🌙</div><div><div class="time t"></div><div class="sub"><span class="wd"></span>, <span class="full"></span></div></div></div>
<script>
function put(name, value) {
  document.querySelectorAll("." + name).forEach(e => e.textContent = value);
}
function tick() {
  const now = new Date();
  const get = o => now.toLocaleString("en-US", {timeZone: "Asia/Kolkata", ...o});
  const day = get({day: "2-digit"}), mon = get({month: "short"}), yr = get({year: "numeric"});
  put("t", get({hour: "2-digit", minute: "2-digit"}));
  put("wd", get({weekday: "long"}));
  put("full", day + "/" + get({month: "2-digit"}).padStart(2, "0") + "/" + yr);
  put("day", day);
  put("mon", mon.toUpperCase());
  put("yr", yr);
  const h = Number(now.toLocaleString("en-GB", {timeZone: "Asia/Kolkata", hour: "2-digit", hourCycle: "h23"}));
  document.body.className = h >= 5 && h < 12 ? "morning" : h >= 12 && h < 17 ? "noon" : h >= 17 && h < 20 ? "evening" : "night";
}
tick();
setInterval(tick, 1000);
</script>""", height=68)
if right.button("Logout", use_container_width=True):
    ss.clear()
    st.rerun()

depts = USERS[ss.user][1]
dept = ss.get("dept") if ss.get("dept") in depts else depts[0]
numbered = read_json("portal_settings.json").get("system_names", False)
if len(depts) > 1:
    buttons([(d, f"Panel {list(MENU).index(d) + 1}" if numbered else MENU[d][0]) for d in depts], dept, "dept")
ps = read_json("portal_settings.json")
hidden = [] if ss.user == "Admin" else ps.get("hidden", [])
pages = [p for p in MENU[dept][1] if p not in hidden]
if not pages:
    st.info("इस विभाग के panel अभी बंद हैं।")
    st.stop()
names = {"जाँच व Approve": "🧩 Merge File", **ps.get("names", {})}
page = ss.get("page") if ss.get("page") in pages else pages[0]
if numbered:  # Sub Panel 1.1, 1.2 ... (छिपे panel होने पर भी number वही रहता है)
    names = {p: f"Sub Panel {list(MENU).index(dept) + 1}.{i}" for i, p in enumerate(MENU[dept][1], 1)}
buttons([(p, names[p] if numbered else f"{i}. {names.get(p, p)}") for i, p in enumerate(pages, 1)], page, "page")
st.subheader(names.get(page, page))
if "flash" in ss:
    st.success(ss.pop("flash"))
ss["_list_no"] = 0
PAGES[page]()
st.stop()  # नीचे का हिस्सा सिर्फ़ UG/PG Panel के अंदर चलता है

#=== N3N4 ===
import streamlit as st
import pandas as pd
import sqlite3
import json
import io
import os
import hashlib
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
import streamlit.components.v1 as components
import html as _html
import re as _re
import datetime
import io
from openpyxl.styles import PatternFill, Border, Side
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Border, Side, Font, Alignment
from openpyxl.utils import get_column_letter

is_admin_session = ADMIN
panel_key = "p6" if ADMIN else "p3"
active_panel = ""
st.session_state.setdefault("panel", "⚙️ 6. Admin Panel" if ADMIN else "🎓 3. UG Panel")

conn = sqlite3.connect("nep_master_perma_db.db", check_same_thread=False)
cursor = conn.cursor()

# 1. अस्थायी स्टेजिंग स्टोरेज (Panel 1 से Upload होकर यहाँ आएगा)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS raw_store (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data_json TEXT
    )
""")

# 2. परमानेंट स्टोरेज (Panel 2 से Approve होकर UG/PG यहाँ आएगा)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS perma_store (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data_json TEXT,
        course_type TEXT
    )
""")

# 3. परमानेंट नियम लॉकिंग स्टोरेज (पुरानी खराब टेबल को डिलीट करके नया बनाने का ऑटो-सिस्टम)
try:
    # चेक करना कि क्या टेबल सही है
    cursor.execute("SELECT panel_prefix FROM locked_rules LIMIT 1")
except sqlite3.OperationalError:
    # अगर कोई भी गड़बड़ (जैसे कॉलम गायब होना) मिले, तो पुरानी टेबल हटा दें
    cursor.execute("DROP TABLE IF EXISTS locked_rules")
    conn.commit()

# अब बिल्कुल सही और नए स्ट्रक्चर के साथ टेबल बनाएं
cursor.execute("""
    CREATE TABLE IF NOT EXISTS locked_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        panel_prefix TEXT UNIQUE,
        rules_json TEXT
    )
""")
conn.commit()

# सुनिश्चित करें कि टेबल बनने के बाद डेटाबेस में बदलाव सुरक्षित (Commit) हो जाएं
conn.commit()

# 4. पैनल-वाइज पासवर्ड + हाइड/अनहाइड स्टोरेज (6 पैनल्स के लिए)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS panel_auth (
        panel_key TEXT PRIMARY KEY,
        password TEXT,
        hidden INTEGER DEFAULT 0
    )
""")
conn.commit()

# डिफ़ॉल्ट पासवर्ड (सिर्फ पहली बार, जब टेबल में डेटा न हो, तभी डाले जाएंगे)
_default_panel_passwords = {
    "p1": "op",       # पहले Operator का पासवर्ड
    "p2": "p2pass",
    "p3": "ug",       # पहले Teacher_UG का पासवर्ड
    "p4": "pg",       # पहले Teacher_PG का पासवर्ड
    "p5": "p5pass",
    "p6": "psv123",   # पहले Admin का पासवर्ड
}
for _pk, _pw in _default_panel_passwords.items():
    cursor.execute("INSERT OR IGNORE INTO panel_auth (panel_key, password, hidden) VALUES (?, ?, 0)", (_pk, _pw))
conn.commit()

# पैनल-की और उसके डिस्प्ले नाम की मैपिंग
PANEL_KEY_TO_NAME = {
    "p1": "📥 1. Entry / Upload Panel",
    "p2": "💻 2. Work / Approve Panel",
    "p3": "🎓 3. UG Panel",
    "p4": "📜 4. PG Panel",
    "p5": "📊 5. Dashboard / Counter Panel",
    "p6": "⚙️ 6. Admin Panel",
}
PANEL_NAME_TO_KEY = {v: k for k, v in PANEL_KEY_TO_NAME.items()}

def get_panel_password(panel_key):
    cursor.execute("SELECT password FROM panel_auth WHERE panel_key = ?", (panel_key,))
    row = cursor.fetchone()
    return row[0] if row else None

def is_panel_hidden(panel_key):
    cursor.execute("SELECT hidden FROM panel_auth WHERE panel_key = ?", (panel_key,))
    row = cursor.fetchone()
    return bool(row[0]) if row else False

def set_panel_password(panel_key, new_password):
    cursor.execute("UPDATE panel_auth SET password = ? WHERE panel_key = ?", (new_password, panel_key))
    conn.commit()

def set_panel_hidden(panel_key, hidden_flag):
    cursor.execute("UPDATE panel_auth SET hidden = ? WHERE panel_key = ?", (1 if hidden_flag else 0, panel_key))
    conn.commit()

# 5b. ✅ सब्जेक्ट अप्रूवल स्टोरेज (Panel 3/4 में "गलत विषय" को मैन्युअली Approve करने के लिए)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS subject_approvals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_key TEXT,
        panel_prefix TEXT,
        approved_by TEXT,
        approved_at TEXT,
        UNIQUE(student_key, panel_prefix)
    )
""")
conn.commit()

# 5. ऐप सेटिंग्स स्टोरेज (Login टाइटल + लोगो — सिर्फ Admin बदल सकता है)
cursor.execute("""
    CREATE TABLE IF NOT EXISTS app_settings (
        setting_key TEXT PRIMARY KEY,
        setting_value TEXT
    )
""")
conn.commit()


def _zebra_rows(d):
    out = pd.DataFrame("", index=d.index, columns=d.columns)
    out.iloc[1::2, :] = "background-color: #FFF9EC"
    return out


def _designed_dataframe(data=None, *args, **kwargs):
    try:
        if (isinstance(data, pd.DataFrame) and 0 < len(data) <= 3000 and data.shape[1] > 0
                and data.index.is_unique and data.columns.is_unique):
            data = data.style.apply(_zebra_rows, axis=None)
    except Exception:
        pass
    return _orig_st_dataframe(data, *args, **kwargs)


def _banner_html(text, level):
    t = _html.escape(str(text)).replace("$", "&#36;")
    t = _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return f'<div class="hb hb{int(level)}">{t}</div>'


def _designed_markdown(body="", *args, **kwargs):
    if isinstance(body, str) and not args and not kwargs.get("unsafe_allow_html"):
        _m = _HEAD_RE.match(body)
        if _m:
            return _orig_st_markdown(_banner_html(_m.group(2), len(_m.group(1))), unsafe_allow_html=True)
    return _orig_st_markdown(body, *args, **kwargs)


def _make_head_fn(level):
    def _fn(body="", *args, **kwargs):
        return _orig_st_markdown(_banner_html(body, level), unsafe_allow_html=True)
    return _fn


def _rich_text(t):
    t = _html.escape(str(t)).replace("$", "&#36;")
    t = _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = _re.sub(r"`([^`]+?)`", r"<code>\1</code>", t)
    return t.replace("\n", "<br>")


def _plain_text_ok(body):
    return isinstance(body, str) and body.strip() != "" and not _LIST_LIKE_RE.search(body)


def _make_alert_fn(kind):
    def _fn(body="", *args, icon=None, **kwargs):
        if not _plain_text_ok(body):
            # सूची/टेबल जैसा मार्कडाउन या गैर-टेक्स्ट → Streamlit का अपना अलर्ट (कुछ भी छूटेगा नहीं)
            if icon is not None:
                kwargs["icon"] = icon
            return _orig_alerts[kind](body, *args, **kwargs)
        _ic = _html.escape(str(icon)) if icon else _ALERT_SYMBOL[kind]
        return _orig_st_markdown(
            f'<div class="al al-{kind}"><div class="al-ic">{_ic}</div><div class="al-tx">{_rich_text(body)}</div></div>',
            unsafe_allow_html=True
        )
    return _fn


def _designed_caption(body="", *args, **kwargs):
    if _plain_text_ok(body) and not args and not kwargs:
        return _orig_st_markdown(f'<div class="cap">{_rich_text(body)}</div>', unsafe_allow_html=True)
    return _orig_st_caption(body, *args, **kwargs)


def _designed_write(*args, **kwargs):
    if len(args) == 1 and not kwargs and _plain_text_ok(args[0]):
        return _orig_st_markdown(f'<div class="txt">{_rich_text(args[0])}</div>', unsafe_allow_html=True)
    return _orig_st_write(*args, **kwargs)


def render_footer():
    st.markdown(
        "<div class='app-footer'>🛠️ Professionally Developed &amp; Maintained &nbsp;|&nbsp; "
        "NEP Master Data System © 2026</div>",
        unsafe_allow_html=True
    )


def inline_section_toggle(key, header_html, default_open=True):
    """किसी भी टेबल/सेक्शन के हेडर के साथ डिज़ाइनर Hide / Show बटन लगाता है।
    True = खुला (टेबल दिखाओ), False = छिपा।"""
    state_key = f"inline_sec_open_{key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = default_open
    is_open = st.session_state[state_key]

    head_col, btn_col = st.columns([5, 1.6])
    with head_col:
        st.markdown(header_html, unsafe_allow_html=True)
    with btn_col:
        if is_open:
            btn_label, btn_key = "🙈 Hide करें", f"admin_sec_btn_{key}__hidebtn"
        else:
            btn_label, btn_key = "👁️ Show करें", f"admin_sec_btn_{key}__showbtn"
        if st.button(btn_label, key=btn_key, use_container_width=True):
            st.session_state[state_key] = not is_open
            st.rerun()

    if not is_open:
        st.markdown(
            "<div class='admin-sec-hidden-note'>🙈 यह समरी अभी छिपी हुई है — दिखाने के लिए दाईं ओर 'Show करें' दबाएँ।</div>",
            unsafe_allow_html=True
        )
    return is_open


def admin_section_toggle(key, title, caption=None, default_open=True):
    """Admin पैनल के हर सेक्शन के हेडर के साथ डिज़ाइनर Hide / Show बटन लगाता है।
    True लौटाए तो सेक्शन खुला है (कंटेंट दिखाओ), False हो तो छिपा है।"""
    state_key = f"admin_sec_open_{key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = default_open
    is_open = st.session_state[state_key]

    head_col, btn_col = st.columns([5, 1.6])
    with head_col:
        st.subheader(title)
        if caption:
            st.caption(caption)
    with btn_col:
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        if is_open:
            btn_label, btn_key = "🙈 Hide करें", f"admin_sec_btn_{key}__hidebtn"
        else:
            btn_label, btn_key = "👁️ Show करें", f"admin_sec_btn_{key}__showbtn"
        if st.button(btn_label, key=btn_key, use_container_width=True):
            st.session_state[state_key] = not is_open
            st.rerun()

    if not is_open:
        st.markdown(
            "<div class='admin-sec-hidden-note'>🙈 यह सेक्शन अभी छिपा हुआ है — दिखाने के लिए दाईं ओर 'Show करें' दबाएँ।</div>",
            unsafe_allow_html=True
        )
    return is_open


def get_app_setting(key, default=None):
    cursor.execute("SELECT setting_value FROM app_settings WHERE setting_key = ?", (key,))
    row = cursor.fetchone()
    return row[0] if row and row[0] is not None else default


def set_app_setting(key, value):
    cursor.execute("""
        INSERT INTO app_settings (setting_key, setting_value) VALUES (?, ?)
        ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value
    """, (key, value))
    conn.commit()


def delete_app_setting(key):
    cursor.execute("DELETE FROM app_settings WHERE setting_key = ?", (key,))
    conn.commit()


def load_permanent_data(course_type):
    cursor.execute("SELECT data_json FROM perma_store WHERE course_type = ?", (course_type,))
    rows = cursor.fetchall()
    if not rows:
        return pd.DataFrame()
    all_records = []
    for (data_json,) in rows:
        try:
            records = json.loads(data_json)
            if isinstance(records, list):
                all_records.extend(records)
            else:
                all_records.append(records)
        except (json.JSONDecodeError, TypeError):
            continue
    if not all_records:
        return pd.DataFrame()
    return pd.DataFrame(all_records)


def save_p1_last_upload(df, filename):
    """📥 Entry Panel में जो भी फ़ाइल आखिरी बार अपलोड/लोड हुई, उसे परमानेंट रूप से सेव करता है
    (raw_store की तरह ट्रांसफर पर डिलीट नहीं होती) — ताकि P5 के मास्टर एक्सेल की Sheet 1 पर
    वही मूल फ़ाइल जस की तस दी जा सके।"""
    try:
        set_app_setting("p1_last_upload_data", json.dumps(df.to_dict(orient='records')))
        set_app_setting("p1_last_upload_name", filename or "Uploaded_File")
    except Exception:
        pass


def load_p1_last_upload():
    """Entry Panel में आखिरी बार अपलोड हुई फ़ाइल (DataFrame, फ़ाइल-नाम) लौटाता है।"""
    _name = get_app_setting("p1_last_upload_name", "Uploaded_File")
    _data = get_app_setting("p1_last_upload_data")
    if not _data:
        return None, _name
    try:
        _records = json.loads(_data)
        if isinstance(_records, dict):
            _records = [_records]
        if not _records:
            return None, _name
        return pd.DataFrame(_records), _name
    except (json.JSONDecodeError, TypeError):
        return None, _name


def load_raw_data():
    cursor.execute("SELECT data_json FROM raw_store ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    if not row or not row[0]:
        return pd.DataFrame()
    try:
        records = json.loads(row[0])
    except (json.JSONDecodeError, TypeError):
        return pd.DataFrame()
    if isinstance(records, dict):
        records = [records]
    if not records:
        return pd.DataFrame()
    return pd.DataFrame(records)


def find_student_key_col(df):
    """छात्र की पहचान के लिए सबसे उपयुक्त कॉलम ढूंढना (Roll/Enrollment/Name)"""
    priority_keywords = ['roll', 'enrollment', 'enroll', 'admission', 'regn', 'registration', 'uid', 'scholar']
    for kw in priority_keywords:
        col = next((c for c in df.columns if kw in c.lower()), None)
        if col:
            return col
    return next((c for c in df.columns if 'name' in c.lower()), None)


def get_student_key(row, position, key_col):
    """हर छात्र के लिए एक यूनीक 'key' बनाना (approvals स्टोर करने के लिए)"""
    if key_col and key_col in row.index and not pd.isna(row[key_col]) and str(row[key_col]).strip():
        return str(row[key_col]).strip()
    return f"row-{position}"


def get_approval(student_key, prefix):
    cursor.execute(
        "SELECT approved_by, approved_at FROM subject_approvals WHERE student_key = ? AND panel_prefix = ?",
        (student_key, prefix)
    )
    return cursor.fetchone()


def add_approval(student_key, prefix, approved_by):
    cursor.execute("""
        INSERT INTO subject_approvals (student_key, panel_prefix, approved_by, approved_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(student_key, panel_prefix) DO UPDATE SET
            approved_by = excluded.approved_by, approved_at = excluded.approved_at
    """, (student_key, prefix, approved_by, datetime.datetime.now().strftime("%d/%m/%Y %H:%M")))
    conn.commit()


def remove_approval(student_key, prefix):
    cursor.execute("DELETE FROM subject_approvals WHERE student_key = ? AND panel_prefix = ?", (student_key, prefix))
    conn.commit()


def get_all_approvals(prefix):
    cursor.execute(
        "SELECT student_key, approved_by, approved_at FROM subject_approvals WHERE panel_prefix = ? ORDER BY approved_at DESC",
        (prefix,)
    )
    return cursor.fetchall()


def render_print_button(df, title, button_label="🖨️ इस लिस्ट को A4 पर प्रिंट करें", key_suffix="", orientation="portrait"):
    """दिए गए DataFrame को A4-साइज़ प्रिंट-फ्रेंडली फॉर्मेट में एक नई विंडो में खोलकर सीधे प्रिंट डायलॉग खोलता है।
    orientation: 'portrait' या 'landscape' — यह तय करता है कि प्रिंट पेज सीधा (खड़ा) रहेगा या आड़ा।"""
    orientation = "landscape" if str(orientation).lower().startswith("land") else "portrait"
    _pdf = df.copy()
    if "क्र.सं." not in _pdf.columns and "क्र." not in _pdf.columns:
        _pdf.insert(0, "क्र.", range(1, len(_pdf) + 1))
    table_html = _pdf.to_html(index=False, escape=True, border=0)
    _orient_txt = "लैंडस्केप" if orientation == "landscape" else "पोर्ट्रेट"
    full_html = f"""
    <html>
    <head>
    <meta charset="utf-8">
    <title>{title}</title>
    <style>
        @page {{ size: A4 {orientation}; margin: 14mm; }}
        * {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
        body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1a1a1a; }}
        .hdr {{ text-align: center; border-bottom: 3px solid #7A2E0E; padding-bottom: 8px; margin-bottom: 12px; }}
        h2 {{ color: #7A2E0E; margin: 0 0 4px 0; font-size: 20px; letter-spacing: -.2px; }}
        p.meta {{ color: #55607a; font-size: 12px; margin: 0; }}
        p.meta b {{ color: #7A2E0E; }}
        table {{ width: 100%; border-collapse: collapse; border: 1px solid #E59A3C; }}
        thead {{ display: table-header-group; }}
        tr {{ page-break-inside: avoid; }}
        th, td {{ border: 1px solid #FFD38A; padding: 6px 8px; font-size: 12px; text-align: left; word-break: break-word; }}
        th {{ background-color: #FFD166; color: #5A1F06; font-weight: 700; border-color: #E59A3C; }}
        tbody tr:nth-child(even) {{ background-color: #FFF9EC; }}
        td:first-child, th:first-child {{ text-align: center; width: 4%; }}
        .foot {{ margin-top: 10px; font-size: 11.5px; color: #55607a; text-align: right; }}
    </style>
    </head>
    <body>
        <div class="hdr">
            <h2>{title}</h2>
            <p class="meta">तारीख़: {datetime.datetime.now().strftime('%d/%m/%Y %H:%M')} &nbsp;|&nbsp; पेज: A4 ({_orient_txt}) &nbsp;|&nbsp; <b>कुल रिकॉर्ड: {len(_pdf)}</b></p>
        </div>
        {table_html}
        <div class="foot">— लिस्ट समाप्त • कुल {len(_pdf)} रिकॉर्ड —</div>
    </body>
    </html>
    """
    escaped_json = json.dumps(full_html)
    btn_html = f"""
    <style>
        body {{ margin: 0; padding: 4px 2px; background: transparent; }}
        .pbtn {{
            display: inline-flex; align-items: center; justify-content: center; gap: 8px;
            background: linear-gradient(135deg, #1a73e8, #5b4bdb);
            color: #ffffff; border: none; border-radius: 12px;
            padding: 11px 22px; min-height: 44px; box-sizing: border-box;
            font-family: 'Segoe UI', 'Trebuchet MS', sans-serif;
            font-weight: 700; font-size: 14.5px; letter-spacing: .2px;
            cursor: pointer;
            box-shadow: 0 5px 16px rgba(91, 75, 219, .35);
            transition: transform .15s ease, box-shadow .15s ease, filter .15s ease;
        }}
        .pbtn:hover {{ transform: translateY(-2px); filter: brightness(1.08); box-shadow: 0 10px 22px rgba(91, 75, 219, .42); }}
        .pbtn:active {{ transform: translateY(0) scale(.98); box-shadow: 0 1px 4px rgba(0,0,0,.2); }}
        .pbtn:focus-visible {{ outline: 3px solid rgba(26, 115, 232, .35); outline-offset: 2px; }}
    </style>
    <button id="printBtn_{key_suffix}" class="pbtn">
        {button_label}
    </button>
    <script>
        document.getElementById("printBtn_{key_suffix}").onclick = function() {{
            var content = {escaped_json};
            var w = window.open('', '_blank');
            w.document.write(content);
            w.document.close();
            w.focus();
            setTimeout(function() {{ w.print(); }}, 300);
        }};
    </script>
    """
    components.html(btn_html, height=64)


PG_ROUTE_KEYWORDS = ["ma", "msc", "mcom", "mba", "mca", "post grad", "pg", "grad", "llm", "mtech"]


UG_ALLOWED_KEYWORDS = ["ba", "bsc", "bcom", "bhsc", "bba", "bca", "computer"]


def is_pg_route_value(v):
    val = str(v).lower().replace(".", "").replace(" ", "").strip()
    return any(k in val for k in PG_ROUTE_KEYWORDS)


def _norm_blank_label(v):
    s_ = "" if pd.isna(v) else str(v).strip()
    return s_ if (s_ and s_.lower() != "nan") else "(खाली/Blank)"


def detect_deg_branch_cols(df):
    """डिग्री और ब्रांच कॉलम पहचानना (Minor/MDC/Voc/PW वाले कॉलम को ब्रांच न मानना)।"""
    skip_kw = ['minor', 'mdc', 'voc', 'skill', 'pw', 'project']
    cols = list(df.columns)
    deg = next((c for c in cols if any(k in str(c).lower() for k in ['deg', 'course', 'class'])), None)
    br = None
    for kws in (['branch', 'stream'], ['subject']):
        br = next((c for c in cols if c != deg and any(k in str(c).lower() for k in kws)
                   and not any(k in str(c).lower() for k in skip_kw)), None)
        if br is not None:
            break
    return deg, br


def get_blank_exempt_pairs(prefix=None):
    """सेव की हुई (डिग्री, ब्रांच) जोड़ियाँ। prefix=None हो तो UG + PG दोनों की मिलाकर।"""
    pairs = set()
    for pf in ([prefix] if prefix else ["ug", "pg"]):
        raw = get_app_setting(f"blank_exempt_{pf}", "[]")
        try:
            for item in json.loads(raw):
                if isinstance(item, (list, tuple)) and len(item) == 2:
                    pairs.add((str(item[0]), str(item[1])))
        except Exception:
            pass
    return pairs


def set_blank_exempt_pairs(prefix, pairs):
    set_app_setting(f"blank_exempt_{prefix}", json.dumps(sorted([list(p) for p in pairs]), ensure_ascii=False))


def blank_exempt_mask(df, prefix=None):
    """हर रो के लिए True/False: क्या इस रो की डिग्री+ब्रांच 'खाली-छूट' में है (तो Minor..PW का खाली नीला नहीं होगा)।"""
    n = len(df)
    pairs = get_blank_exempt_pairs(prefix)
    if n == 0 or not pairs:
        return pd.Series([False] * n, index=df.index)
    dc, bc = detect_deg_branch_cols(df)
    deg_lbl = df[dc].map(_norm_blank_label) if dc else pd.Series(["—"] * n, index=df.index)
    br_lbl = df[bc].map(_norm_blank_label) if bc else pd.Series(["—"] * n, index=df.index)
    return pd.Series([(d, b) in pairs for d, b in zip(deg_lbl, br_lbl)], index=df.index)


def generate_colored_excel_bytes(df_filtered, deg_col, br_col, minor_col_found, mdc_col_found, voc_col_found, pw_col_found, master_rules=None, sheet_name="Verified_Data", approved_keys=None, key_col=None, prefix=None):
    """
    🔧 रीयूज़ेबल फ़ंक्शन: किसी भी DataFrame को रंगीन (🔴 गलत / 🔵 खाली / 🟢 Approved) Excel bytes में बदलता है।
    Panel 3/4 और Admin Panel — दोनों जगह इसी फ़ंक्शन का इस्तेमाल होता है, ताकि रंग-कोडिंग हमेशा एक जैसी रहे।
    approved_keys: उन छात्रों की student_key की list/set, जिन्हें गलत विषय होने के बावजूद Approve किया जा चुका है (उन्हें लाल नहीं, हरा दिखाया जाएगा)।
    """
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_filtered.to_excel(writer, index=False, sheet_name=sheet_name)
        workbook = writer.book
        worksheet = writer.sheets[sheet_name]

        blue_fill = PatternFill(start_color="D1ECF1", end_color="D1ECF1", fill_type="solid")   # ब्लैंक = नीला
        red_fill = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")     # गलत = लाल
        green_fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")   # Approved = हरा
        thin_border = Border(left=Side(style='thin', color='CCCCCC'), right=Side(style='thin', color='CCCCCC'),
                             top=Side(style='thin', color='CCCCCC'), bottom=Side(style='thin', color='CCCCCC'))

        targets_xl = {minor_col_found: 'minor', mdc_col_found: 'mdc', voc_col_found: 'voc', pw_col_found: 'pw'}
        approved_keys = approved_keys or set()
        _exempt_list = blank_exempt_mask(df_filtered, prefix).tolist()   # ⚪ खाली-छूट वाली डिग्री+ब्रांच

        for idx, (_, row) in enumerate(df_filtered.iterrows()):
            row_num = idx + 2  # एक्सेल डेटा रो

            deg_part = str(row[deg_col]) if deg_col and deg_col in df_filtered.columns else ""
            br_part = str(row[br_col]) if br_col and br_col in df_filtered.columns else ""
            student_deg = (deg_part + " " + br_part).lower().replace(".", "").replace(" ", "").strip()

            is_row_approved = get_student_key(row, idx, key_col) in approved_keys

            matched_key = "Default"
            if master_rules:
                sorted_keys = sorted(master_rules.keys(), key=len, reverse=True)
                for rule_key in sorted_keys:
                    rule_words = [w.lower().replace(".", "").strip() for w in rule_key.split() if w.strip()]
                    if rule_words and all(w in student_deg for w in rule_words):
                        matched_key = rule_key
                        break
            c_rule = master_rules.get(matched_key, {"minor": [], "mdc": [], "voc": [], "pw": []}) if master_rules else {"minor": [], "mdc": [], "voc": [], "pw": []}

            for col_idx, col_name in enumerate(df_filtered.columns, start=1):
                cell = worksheet.cell(row=row_num, column=col_idx)
                val = row[col_name]

                if col_name == br_col:
                    if pd.isna(val) or str(val).strip() == "":
                        cell.fill = blue_fill
                        cell.border = thin_border
                    continue

                if col_name in targets_xl:
                    rule_key = targets_xl[col_name]

                    if pd.isna(val) or str(val).strip() == "":
                        if not _exempt_list[idx]:
                            cell.fill = blue_fill
                            cell.border = thin_border
                    else:
                        val_clean = str(val).strip().lower().replace(".", "").replace(" ", "")
                        valid_list = c_rule.get(rule_key, [])
                        valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}

                        if valid_set and (val_clean not in valid_set):
                            cell.fill = green_fill if is_row_approved else red_fill
                            cell.border = thin_border

    return output.getvalue()


def generate_master_excel_bytes(sheets_data):
    """
    🆕 P5 Dashboard के 'मास्टर एक्सेल डाउनलोड' बटन के लिए रीयूज़ेबल फ़ंक्शन।
    एक ही Excel फ़ाइल में कई (UG/PG) कलर-कोडेड शीट्स एक साथ बनाता है, ताकि P5 पर बनी
    हर लिस्ट (चाहे कोई भी डिग्री/टैब हो) एक ही मास्टर फ़ाइल में मिल जाए।
    sheets_data: dict की list, हर dict में ये keys हो सकती हैं:
      df, sheet_name, deg_col, br_col, minor_col, mdc_col, voc_col, pw_col,
      master_rules, approved_keys, key_col, prefix
    """
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        for sheet in sheets_data:
            df_filtered = sheet.get("df")
            sheet_name = sheet.get("sheet_name", "Sheet1")
            if df_filtered is None or df_filtered.empty:
                continue

            deg_col = sheet.get("deg_col")
            br_col = sheet.get("br_col")
            minor_col_found = sheet.get("minor_col")
            mdc_col_found = sheet.get("mdc_col")
            voc_col_found = sheet.get("voc_col")
            pw_col_found = sheet.get("pw_col")
            master_rules = sheet.get("master_rules")
            approved_keys = sheet.get("approved_keys") or set()
            key_col = sheet.get("key_col")
            prefix = sheet.get("prefix")

            df_filtered.to_excel(writer, index=False, sheet_name=sheet_name)
            worksheet = writer.sheets[sheet_name]

            blue_fill = PatternFill(start_color="D1ECF1", end_color="D1ECF1", fill_type="solid")
            red_fill = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")
            green_fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
            thin_border = Border(left=Side(style='thin', color='CCCCCC'), right=Side(style='thin', color='CCCCCC'),
                                 top=Side(style='thin', color='CCCCCC'), bottom=Side(style='thin', color='CCCCCC'))

            targets_xl = {minor_col_found: 'minor', mdc_col_found: 'mdc', voc_col_found: 'voc', pw_col_found: 'pw'}
            _exempt_list = blank_exempt_mask(df_filtered, prefix).tolist()

            for idx, (_, row) in enumerate(df_filtered.iterrows()):
                row_num = idx + 2

                deg_part = str(row[deg_col]) if deg_col and deg_col in df_filtered.columns else ""
                br_part = str(row[br_col]) if br_col and br_col in df_filtered.columns else ""
                student_deg = (deg_part + " " + br_part).lower().replace(".", "").replace(" ", "").strip()

                is_row_approved = get_student_key(row, idx, key_col) in approved_keys

                matched_key = "Default"
                if master_rules:
                    sorted_keys = sorted(master_rules.keys(), key=len, reverse=True)
                    for rule_key in sorted_keys:
                        rule_words = [w.lower().replace(".", "").strip() for w in rule_key.split() if w.strip()]
                        if rule_words and all(w in student_deg for w in rule_words):
                            matched_key = rule_key
                            break
                c_rule = master_rules.get(matched_key, {"minor": [], "mdc": [], "voc": [], "pw": []}) if master_rules else {"minor": [], "mdc": [], "voc": [], "pw": []}

                for col_idx, col_name in enumerate(df_filtered.columns, start=1):
                    cell = worksheet.cell(row=row_num, column=col_idx)
                    val = row[col_name]

                    if col_name == br_col:
                        if pd.isna(val) or str(val).strip() == "":
                            cell.fill = blue_fill
                            cell.border = thin_border
                        continue

                    if col_name in targets_xl:
                        rule_key = targets_xl[col_name]

                        if pd.isna(val) or str(val).strip() == "":
                            if not _exempt_list[idx]:
                                cell.fill = blue_fill
                                cell.border = thin_border
                        else:
                            val_clean = str(val).strip().lower().replace(".", "").replace(" ", "")
                            valid_list = c_rule.get(rule_key, [])
                            valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}

                            if valid_set and (val_clean not in valid_set):
                                cell.fill = green_fill if is_row_approved else red_fill
                                cell.border = thin_border

    return output.getvalue()


def generate_p5_master_full_excel(raw_sheets, cat_labels, ug_blocks, pg_blocks,
                                   ug_summary, pg_summary,
                                   ug_students, ug_flags, ug_approved,
                                   pg_students, pg_flags, pg_approved,
                                   sheet1_df=None, sheet1_name="Uploaded_File"):
    """
    🆕 P5 Dashboard के 'मास्टर एक्सेल डाउनलोड' बटन के लिए पूरी 7-शीट Excel फ़ाइल बनाता है:
      Sheet 1: (sheet1_name)         — यूज़र द्वारा अपलोड की गई फ़ाइल, बिना किसी बदलाव के जस की तस
      Sheet 2: UG_Master_List        — पूरा UG रॉ डेटा (रंगीन)
      Sheet 3: PG_Master_List        — पूरा PG रॉ डेटा (रंगीन)
      Sheet 4: Branch_Subject_Sheet  — ब्रांच-वाइज विषय शीट (Total Admission + Minor/MDC/Voc/PW नाम व संख्या, merged cells)
      Sheet 5: Degree_Branch_Summary — डिग्री+ब्रांच-वाइज समरी (Minor+MDC+Voc+PW सभी एक साथ, UG फिर PG)
      Sheet 6: Reason_Students       — जिन छात्रों का कोई विषय गलत/खाली है, उनकी पूरी लिस्ट + कारण
      Sheet 7: Approved_Students     — शीट 6 में से जो पहले ही Approve किए जा चुके हैं, उनकी लिस्ट
    raw_sheets: sheet 2/3 के लिए dict की list (generate_master_excel_bytes जैसा फ़ॉर्मेट)।
    sheet1_df: यूज़र द्वारा P5 में अलग से अपलोड की गई फ़ाइल का DataFrame (None/खाली होने पर Sheet 1 छोड़ दी जाती है)।
    """
    from openpyxl.styles import Font, Alignment
    from openpyxl.utils import get_column_letter

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:

        # ================== Sheet 1: यूज़र की अपलोड की हुई फ़ाइल — जस की तस ==================
        if sheet1_df is not None and not sheet1_df.empty:
            _safe_sheet1 = "".join(ch for ch in str(sheet1_name) if ch not in '[]:*?/\\')[:31] or "Uploaded_File"
            sheet1_df.to_excel(writer, index=False, sheet_name=_safe_sheet1)
            _ws1 = writer.sheets[_safe_sheet1]
            for _c_i, _col_name in enumerate(sheet1_df.columns, start=1):
                _cell = _ws1.cell(row=1, column=_c_i)
                _cell.font = Font(bold=True, color="FFFFFF")
                _cell.fill = PatternFill("solid", start_color="1A3C6E", end_color="1A3C6E")
                _cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                _longest = max([len(str(_col_name))] + [len(str(v)) for v in sheet1_df.iloc[:, _c_i - 1].astype(str).tolist()[:500]])
                _ws1.column_dimensions[get_column_letter(_c_i)].width = min(max(_longest + 3, 10), 40)
            _ws1.freeze_panes = "A2"

        # ================== Sheet 2 & 3: रॉ डेटा (रंगीन) ==================
        for sheet in raw_sheets:
            df_filtered = sheet.get("df")
            sheet_name = sheet.get("sheet_name", "Sheet1")
            if df_filtered is None or df_filtered.empty:
                continue

            s_deg_col = sheet.get("deg_col")
            s_br_col = sheet.get("br_col")
            minor_col_found = sheet.get("minor_col")
            mdc_col_found = sheet.get("mdc_col")
            voc_col_found = sheet.get("voc_col")
            pw_col_found = sheet.get("pw_col")
            master_rules = sheet.get("master_rules")
            approved_keys = sheet.get("approved_keys") or set()
            key_col = sheet.get("key_col")
            prefix = sheet.get("prefix")

            df_filtered.to_excel(writer, index=False, sheet_name=sheet_name)
            worksheet = writer.sheets[sheet_name]

            blue_fill = PatternFill(start_color="D1ECF1", end_color="D1ECF1", fill_type="solid")
            red_fill = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")
            green_fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
            thin_border = Border(left=Side(style='thin', color='CCCCCC'), right=Side(style='thin', color='CCCCCC'),
                                 top=Side(style='thin', color='CCCCCC'), bottom=Side(style='thin', color='CCCCCC'))

            targets_xl = {minor_col_found: 'minor', mdc_col_found: 'mdc', voc_col_found: 'voc', pw_col_found: 'pw'}
            _exempt_list = blank_exempt_mask(df_filtered, prefix).tolist()

            for idx, (_, row) in enumerate(df_filtered.iterrows()):
                row_num = idx + 2

                deg_part = str(row[s_deg_col]) if s_deg_col and s_deg_col in df_filtered.columns else ""
                br_part = str(row[s_br_col]) if s_br_col and s_br_col in df_filtered.columns else ""
                student_deg = (deg_part + " " + br_part).lower().replace(".", "").replace(" ", "").strip()

                is_row_approved = get_student_key(row, idx, key_col) in approved_keys

                matched_key = "Default"
                if master_rules:
                    sorted_keys = sorted(master_rules.keys(), key=len, reverse=True)
                    for rule_key in sorted_keys:
                        rule_words = [w.lower().replace(".", "").strip() for w in rule_key.split() if w.strip()]
                        if rule_words and all(w in student_deg for w in rule_words):
                            matched_key = rule_key
                            break
                c_rule = master_rules.get(matched_key, {"minor": [], "mdc": [], "voc": [], "pw": []}) if master_rules else {"minor": [], "mdc": [], "voc": [], "pw": []}

                for col_idx, col_name in enumerate(df_filtered.columns, start=1):
                    cell = worksheet.cell(row=row_num, column=col_idx)
                    val = row[col_name]

                    if col_name == s_br_col:
                        if pd.isna(val) or str(val).strip() == "":
                            cell.fill = blue_fill
                            cell.border = thin_border
                        continue

                    if col_name in targets_xl:
                        rule_key = targets_xl[col_name]

                        if pd.isna(val) or str(val).strip() == "":
                            if not _exempt_list[idx]:
                                cell.fill = blue_fill
                                cell.border = thin_border
                        else:
                            val_clean = str(val).strip().lower().replace(".", "").replace(" ", "")
                            valid_list = c_rule.get(rule_key, [])
                            valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}

                            if valid_set and (val_clean not in valid_set):
                                cell.fill = green_fill if is_row_approved else red_fill
                                cell.border = thin_border

        # ================== कॉमन स्टाइल ==================
        thin = Side(style="thin", color="BFBFBF")
        border3 = Border(left=thin, right=thin, top=thin, bottom=thin)
        head_fill3 = PatternFill("solid", start_color="1A3C6E", end_color="1A3C6E")
        band_a3 = PatternFill("solid", start_color="EAF1FB", end_color="EAF1FB")
        band_b3 = PatternFill("solid", start_color="FFFFFF", end_color="FFFFFF")
        red_fill3 = PatternFill("solid", start_color="F8D7DA", end_color="F8D7DA")
        blue_fill3 = PatternFill("solid", start_color="D1ECF1", end_color="D1ECF1")
        zebra_fill3 = PatternFill("solid", start_color="F4F7FD", end_color="F4F7FD")
        green_head_fill3 = PatternFill("solid", start_color="0F9D58", end_color="0F9D58")
        green_fill3 = PatternFill("solid", start_color="D4EDDA", end_color="D4EDDA")

        # ================== Sheet 3: ब्रांच-वाइज विषय शीट (UG + PG मर्ज) ==================
        ws3 = writer.book.create_sheet("Branch_Subject_Sheet")
        headers3 = ["Type", "Degree (डिग्री)", "Branch (ब्रांच)", "Total Admission"]
        for l_ in cat_labels:
            headers3 += [f"{l_} (विषय)", f"{l_} Count"]
        for c_i, t_ in enumerate(headers3, start=1):
            cell = ws3.cell(row=1, column=c_i, value=t_)
            cell.fill = head_fill3
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border3

        r3 = 2
        all_blocks3 = [("UG", b_) for b_ in ug_blocks] + [("PG", b_) for b_ in pg_blocks]
        for bi, (typ_, b_) in enumerate(all_blocks3):
            start, end = r3, r3 + b_["n"] - 1
            fill = band_a3 if bi % 2 == 0 else band_b3
            for rr in range(start, end + 1):
                for cc in range(1, len(headers3) + 1):
                    cell = ws3.cell(row=rr, column=cc)
                    cell.fill = fill
                    cell.border = border3
            for cc, val in ((1, typ_), (2, b_["degree"]), (3, b_["branch"]), (4, b_["total"])):
                cell = ws3.cell(row=start, column=cc, value=val)
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                if end > start:
                    ws3.merge_cells(start_row=start, start_column=cc, end_row=end, end_column=cc)
            for k, items in enumerate(b_["cats"]):
                for i, (name_, cnt_) in enumerate(items):
                    ws3.cell(row=start + i, column=5 + 2 * k, value=name_).alignment = Alignment(vertical="center", wrap_text=True)
                    ws3.cell(row=start + i, column=6 + 2 * k, value=cnt_).alignment = Alignment(horizontal="center", vertical="center")
            r3 = end + 1

        widths3 = [10, 22, 28, 16] + [34, 12] * len(cat_labels)
        for c_i, w_ in enumerate(widths3, start=1):
            ws3.column_dimensions[get_column_letter(c_i)].width = w_
        ws3.freeze_panes = "A2"
        if r3 == 2:
            ws3.cell(row=2, column=1, value="कोई डेटा उपलब्ध नहीं है।")

        # ================== Sheet 4: डिग्री + ब्रांच-वाइज समरी (UG फिर PG) ==================
        def _write_summary_section(ws, start_row, type_label, summary_df):
            if summary_df is None or summary_df.empty:
                return start_row
            cols4 = list(summary_df.columns)
            red_idx4 = [i for i, c in enumerate(cols4) if "🔴" in str(c)]
            blue_idx4 = [i for i, c in enumerate(cols4) if "🔵" in str(c)]
            reason_idx4 = next((i for i, c in enumerate(cols4) if "Reason" in str(c)), None)

            headers4 = ["Type"] + cols4
            for c_i, t_ in enumerate(headers4, start=1):
                cell = ws.cell(row=start_row, column=c_i, value=t_)
                cell.fill = head_fill3
                cell.font = Font(bold=True, color="FFFFFF")
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = border3

            r_ = start_row + 1
            for _, row in summary_df.iterrows():
                is_total = str(row.iloc[0]).startswith("कुल योग")
                cell0 = ws.cell(row=r_, column=1, value=type_label)
                cell0.border = border3
                if is_total:
                    cell0.fill = head_fill3
                    cell0.font = Font(bold=True, color="FFFFFF")
                any_w = (not is_total) and any((row.iloc[i] or 0) > 0 for i in red_idx4)
                any_b = (not is_total) and any((row.iloc[i] or 0) > 0 for i in blue_idx4)
                for c_i0, cname in enumerate(cols4):
                    val = row.iloc[c_i0]
                    if c_i0 == reason_idx4 and isinstance(val, str):
                        val = val.replace("  ||  ", "\n")
                    cell = ws.cell(row=r_, column=c_i0 + 2, value=val)
                    cell.border = border3
                    cell.alignment = Alignment(vertical="top", wrap_text=(c_i0 == reason_idx4))
                    if is_total:
                        cell.fill = head_fill3
                        cell.font = Font(bold=True, color="FFFFFF")
                    elif c_i0 in red_idx4 and isinstance(val, (int, float)) and val > 0:
                        cell.fill = red_fill3
                        cell.font = Font(bold=True, color="721C24")
                    elif c_i0 in blue_idx4 and isinstance(val, (int, float)) and val > 0:
                        cell.fill = blue_fill3
                        cell.font = Font(bold=True, color="0C5460")
                    elif c_i0 == reason_idx4 and str(val).strip():
                        if any_w:
                            cell.fill = red_fill3
                            cell.font = Font(bold=True, color="721C24")
                        elif any_b:
                            cell.fill = blue_fill3
                            cell.font = Font(bold=True, color="0C5460")
                r_ += 1
            return r_ + 1   # अगली टेबल से पहले एक खाली रो

        ws4 = writer.book.create_sheet("Degree_Branch_Summary")
        _r4 = _write_summary_section(ws4, 1, "UG", ug_summary)
        _r4 = _write_summary_section(ws4, _r4, "PG", pg_summary)
        if _r4 == 1:
            ws4.cell(row=1, column=1, value="कोई डेटा उपलब्ध नहीं है।")
        ws4.column_dimensions['A'].width = 8
        ws4.column_dimensions['B'].width = 22
        ws4.column_dimensions['C'].width = 26
        for _cl in ['D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N']:
            ws4.column_dimensions[_cl].width = 16
        ws4.freeze_panes = "C2"

        # ================== Sheet 5: Reason वाले छात्रों की पूरी लिस्ट ==================
        def _write_students_section(ws, start_row, type_label, students_df, flags):
            if students_df is None or students_df.empty:
                return start_row
            cols5 = list(students_df.columns)
            reason_idx5 = next((i for i, c in enumerate(cols5) if "Reason" in str(c)), None)
            headers5 = ["Type"] + cols5
            for c_i, t_ in enumerate(headers5, start=1):
                cell = ws.cell(row=start_row, column=c_i, value=t_)
                cell.fill = head_fill3
                cell.font = Font(bold=True, color="FFFFFF")
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = border3

            r_ = start_row + 1
            flags = flags or {}
            for r_i in range(len(students_df)):
                row = students_df.iloc[r_i]
                c0 = ws.cell(row=r_, column=1, value=type_label)
                c0.border = border3
                row_has_w = row_has_b = False
                for c_i0, cname in enumerate(cols5):
                    val = row.iloc[c_i0]
                    if c_i0 == reason_idx5 and isinstance(val, str):
                        val = val.replace("\n", "\n")
                    cell = ws.cell(row=r_, column=c_i0 + 2, value=val)
                    cell.border = border3
                    cell.alignment = Alignment(vertical="top", wrap_text=(c_i0 == reason_idx5))
                    f_list = flags.get(cname)
                    f = f_list[r_i] if f_list is not None else ""
                    if f == "w":
                        cell.fill = red_fill3
                        cell.font = Font(bold=True, color="721C24")
                        row_has_w = True
                    elif f == "b":
                        cell.fill = blue_fill3
                        cell.font = Font(bold=True, color="0C5460")
                        row_has_b = True
                    elif r_i % 2 == 1:
                        cell.fill = zebra_fill3
                if reason_idx5 is not None:
                    rc = ws.cell(row=r_, column=reason_idx5 + 2)
                    if row_has_w:
                        rc.fill = red_fill3
                        rc.font = Font(bold=True, color="721C24")
                    elif row_has_b:
                        rc.fill = blue_fill3
                        rc.font = Font(bold=True, color="0C5460")
                r_ += 1
            return r_ + 1

        ws5 = writer.book.create_sheet("Reason_Students")
        _r5 = _write_students_section(ws5, 1, "UG", ug_students, ug_flags)
        _r5 = _write_students_section(ws5, _r5, "PG", pg_students, pg_flags)
        if _r5 == 1:
            ws5.cell(row=1, column=1, value="कोई भी गलत (🔴) या खाली (🔵) एंट्री वाला छात्र नहीं मिला।")
            ws5.column_dimensions['A'].width = 70
        else:
            ws5.column_dimensions['A'].width = 8
            ws5.freeze_panes = "B2"

        # ================== Sheet 6: Approve किए गए छात्रों की लिस्ट (Sheet 5 में से) ==================
        def _write_approved_section(ws, start_row, type_label, approved_df):
            if approved_df is None or approved_df.empty:
                return start_row
            cols6 = list(approved_df.columns)
            headers6 = ["Type"] + cols6
            for c_i, t_ in enumerate(headers6, start=1):
                cell = ws.cell(row=start_row, column=c_i, value=t_)
                cell.fill = green_head_fill3
                cell.font = Font(bold=True, color="FFFFFF")
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = border3

            r_ = start_row + 1
            reason_idx6 = next((i for i, c in enumerate(cols6) if "Reason" in str(c) or "कारण" in str(c)), None)
            for _, row in approved_df.iterrows():
                c0 = ws.cell(row=r_, column=1, value=type_label)
                c0.border = border3
                c0.fill = green_fill3
                for c_i0, cname in enumerate(cols6):
                    cell = ws.cell(row=r_, column=c_i0 + 2, value=row.iloc[c_i0])
                    cell.border = border3
                    cell.fill = green_fill3
                    cell.font = Font(color="155724")
                    cell.alignment = Alignment(vertical="top", wrap_text=(c_i0 == reason_idx6))
                r_ += 1
            return r_ + 1

        ws6 = writer.book.create_sheet("Approved_Students")
        _r6 = _write_approved_section(ws6, 1, "UG", ug_approved)
        _r6 = _write_approved_section(ws6, _r6, "PG", pg_approved)
        if _r6 == 1:
            ws6.cell(row=1, column=1, value="अभी तक इनमें से किसी भी 'गलत/खाली' छात्र को Approve नहीं किया गया है।")
            ws6.column_dimensions['A'].width = 70
        else:
            ws6.column_dimensions['A'].width = 8
            ws6.freeze_panes = "B2"

    return output.getvalue()


def process_panel_validation(df_panel, prefix, allowed_degrees, master_rules=None):
    deg_col = next((c for c in df_panel.columns if any(k in c.lower() for k in ['deg', 'course', 'class'])), df_panel.columns[0])
    br_col = next((c for c in df_panel.columns if any(k in c.lower() for k in ['branch', 'stream', 'subject'])), df_panel.columns[0])
    
    def check_degree(val):
        v = str(val).lower().replace(".", "").replace(" ", "").strip()
        return any(d in v for d in allowed_degrees)
        
    df_filtered = df_panel[df_panel[deg_col].apply(check_degree)].reset_index(drop=True)
    
    if df_filtered.empty:
        st.warning(f"⚠️ {prefix.upper()} पैनल के लिए कोई उपयुक्त डेटा (मैचिंग डिग्री) नहीं मिला।")
        return

    minor_col_found = next((c for c in df_filtered.columns if 'minor' in c.lower()), None)
    mdc_col_found = next((c for c in df_filtered.columns if 'mdc' in c.lower()), None)
    voc_col_found = next((c for c in df_filtered.columns if 'voc' in c.lower() or 'skill' in c.lower()), None)
    pw_col_found = next((c for c in df_filtered.columns if any(k in c.lower() for k in ['pw', 'project', 'ce'])), None)

    # छात्र की पहचान के लिए कॉलम (Roll/Enrollment/Name) — Approve सिस्टम के लिए ज़रूरी
    key_col = find_student_key_col(df_filtered)
    targets = {minor_col_found: 'minor', mdc_col_found: 'mdc', voc_col_found: 'voc', pw_col_found: 'pw'}

    # --- 🔎 हर रो के लिए मिसमैच वाले कॉलम निकालने का साझा फ़ंक्शन ---
    # (लाइव टेबल कलरिंग और नीचे की "Approve" लिस्ट — दोनों जगह इसी लॉजिक का इस्तेमाल होता है)
    def compute_row_mismatches(row):
        # 🔧 फिक्स: Degree column + Branch column दोनों को मिलाकर चेक करना
        # (Biotechnology / Commerce Computer जैसी ब्रांच अक्सर अलग Branch column में होती है, Degree column में नहीं)
        deg_part = str(row[deg_col]) if deg_col else ""
        br_part = str(row[br_col]) if br_col else ""
        student_deg = (deg_part + " " + br_part).lower().replace(".", "").replace(" ", "").strip()

        matched_key = "Default"
        if master_rules:
            sorted_keys = sorted(master_rules.keys(), key=len, reverse=True)
            for rule_key in sorted_keys:
                # 🔧 फिक्स: पूरा नाम एक साथ ढूंढने के बजाय हर word अलग-अलग ढूंढना
                # (जैसे "B.Com. Computer" -> "bcom" और "computer" दोनों कहीं भी मिलने चाहिए)
                rule_words = [w.lower().replace(".", "").strip() for w in rule_key.split() if w.strip()]
                if rule_words and all(w in student_deg for w in rule_words):
                    matched_key = rule_key
                    break

        c_rule = master_rules.get(matched_key, {"minor": [], "mdc": [], "voc": [], "pw": []}) if master_rules else {"minor": [], "mdc": [], "voc": [], "pw": []}

        mismatched_cols = []
        for col_name, rule_key in targets.items():
            if col_name and col_name in df_filtered.columns:
                val = row[col_name]
                if not (pd.isna(val) or str(val).strip() == ""):
                    val_clean = str(val).strip().lower().replace(".", "").replace(" ", "")
                    valid_list = c_rule.get(rule_key, [])
                    valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}
                    if valid_set and (val_clean not in valid_set):
                        mismatched_cols.append(col_name)
        return mismatched_cols

    # ⚪ खाली-छूट वाली डिग्री+ब्रांच की रो (इनमें Minor/MDC/Voc/PW खाली होने पर नीला नहीं होगा)
    _exempt_arr = blank_exempt_mask(df_filtered, prefix).tolist()

    # --- 🖥️ लाइव वैरिफिकेशन स्टाइलर फ़ंक्शन (स्क्रीन ग्रिड के लिए फिक्स) ---
    def cell_styler(dataframe):
        s_df = pd.DataFrame('', index=dataframe.index, columns=dataframe.columns)

        for position, (index, row) in enumerate(dataframe.iterrows()):
            # ब्रांच की खाली चेकिंग
            if br_col and br_col in dataframe.columns:
                b_val = row[br_col]
                if pd.isna(b_val) or str(b_val).strip() == "":
                    s_df.at[index, br_col] = 'background-color: #d1ecf1; color: #0c5460; font-weight: bold; border: 1px solid #17a2b8;'

            student_key = get_student_key(row, position, key_col)
            approval = get_approval(student_key, prefix)
            mismatched_cols = compute_row_mismatches(row)

            # स्क्रीन पर नियमों के अनुसार सटीक लाइव कलर कोडिंग
            for col_name in targets:
                if col_name and col_name in dataframe.columns:
                    val = row[col_name]
                    # 🔵 स्थिति 1: अगर पूरी तरह से ब्लैंक है तो नीला करें (खाली-छूट वाली डिग्री+ब्रांच को छोड़कर)
                    if (pd.isna(val) or str(val).strip() == "") and not _exempt_arr[position]:
                        s_df.at[index, col_name] = 'background-color: #d1ecf1; color: #0c5460; font-weight: bold; border: 1px solid #17a2b8;'

            # 🔴 गलत विषय → लाल | ✅ अगर पहले से Approve हो चुका है → हरा (अब गलत नहीं माना जाएगा)
            for col_name in mismatched_cols:
                if approval:
                    s_df.at[index, col_name] = 'background-color: #d4edda; color: #155724; font-weight: bold; border: 2px solid #28a745;'
                else:
                    s_df.at[index, col_name] = 'background-color: #f8d7da; color: #721c24; font-weight: bold; border: 2px solid red;'
        return s_df

    # =====================================================================
    # ⚪ खाली-छूट सेटिंग: यहाँ बताएँ कि किस डिग्री + ब्रांच में Minor / MDC / Voc / PW खाली ही रहते हैं
    # =====================================================================
    _ex_dc, _ex_bc = detect_deg_branch_cols(df_filtered)
    _ex_deg = df_filtered[_ex_dc].map(_norm_blank_label) if _ex_dc else pd.Series(["—"] * len(df_filtered), index=df_filtered.index)
    _ex_br = df_filtered[_ex_bc].map(_norm_blank_label) if _ex_bc else pd.Series(["—"] * len(df_filtered), index=df_filtered.index)
    _saved_pairs = get_blank_exempt_pairs(prefix)
    _all_pairs = sorted(set(zip(_ex_deg, _ex_br)) | _saved_pairs)
    _pair_label = lambda pr: f"{pr[0]} → {pr[1]}"
    _label_to_pair = {_pair_label(pr): pr for pr in _all_pairs}
    _ex_opts = list(_label_to_pair.keys())
    _ex_sig = hashlib.md5("|".join(_ex_opts).encode("utf-8")).hexdigest()[:8]

    with st.expander(f"⚪ खाली-छूट सेटिंग — जिन डिग्री + ब्रांच में Minor/MDC/Voc/PW खाली ही रहते हैं ({len(_saved_pairs)} चुनी हुई)"):
        st.caption("यहाँ चुनी गई डिग्री + ब्रांच में Minor, MDC, Voc और PW खाली होने पर 🔵 नीला रंग नहीं लगेगा, और खाली-गिनती में भी नहीं जुड़ेगा (टेबल, Excel डाउनलोड, खाली-सूची और डैशबोर्ड — सब जगह)। अगर उनमें कोई विषय भरा हो तो वह पहले की तरह जाँचा जाएगा।")
        _ex_sel = st.multiselect(
            "इन डिग्री + ब्रांच में खाली सेल नीला न हो:",
            options=_ex_opts,
            default=[_pair_label(pr) for pr in sorted(_saved_pairs)],
            key=f"blank_exempt_sel_{prefix}_{_ex_sig}"
        )
        if st.button("💾 खाली-छूट सेव करें", key=f"blank_exempt_save_{prefix}"):
            set_blank_exempt_pairs(prefix, {_label_to_pair[l_] for l_ in _ex_sel})
            st.success("🎉 खाली-छूट सेव हो गई! अब चुनी हुई डिग्री+ब्रांच में खाली सेल नीले नहीं दिखेंगे।")
            st.rerun()

    st.subheader(f"📊 लाइव वैरिफाइड {prefix.upper()} डेटा टेबल")
    st.caption("🔵 नीला सेल = डेटा गायब है | 🔴 लाल सेल = गलत विषय (मास्टर गाइडलाइन से मिसमैच) | 🟢 हरा सेल = Approved (मान्य किया गया, अब गलत नहीं गिना जाएगा)")
    
    # स्क्रीन पर सीरियल नंबर 1 से शुरू करना
    df_filtered.index = range(1, len(df_filtered) + 1)
    show_list(df_filtered.style.apply(cell_styler, axis=None), height=500, use_container_width=True)

    # approved_keys सेट पहले से निकाल लेना ताकि एक्सेल डाउनलोड और नीचे की लिस्ट दोनों इस्तेमाल कर सकें
    all_approvals_now = get_all_approvals(prefix)
    approved_keys_set = {a[0] for a in all_approvals_now}

    # --- 🚨 📥 रंगीन एक्सेल डाउनलोड (अब शेयर्ड फ़ंक्शन का इस्तेमाल कर रहा है) 🚨 ---
    processed_data = generate_colored_excel_bytes(
        df_filtered, deg_col, br_col, minor_col_found, mdc_col_found, voc_col_found, pw_col_found,
        master_rules=master_rules, sheet_name="Verified_Data", approved_keys=approved_keys_set, key_col=key_col,
        prefix=prefix
    )
    st.download_button(
        label=f"📥 रंगीन (🔴/🔵/🟢) {prefix.upper()} डेटा एक्सेल डाउनलोड करें",
        data=processed_data,
        file_name=f"Verified_{prefix.upper()}_Colored_Data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"download_validated_excel_{prefix}"
    )

    # =====================================================================
    # 🔵 खाली (Blank) डेटा — किस डिग्री + ब्रांच में क्या खाली है
    # =====================================================================
    st.divider()
    st.subheader("🔵 खाली (Blank) डेटा — किस डिग्री + ब्रांच में")
    st.caption("यहाँ दिखता है कि किस डिग्री + ब्रांच में कौन सा कॉलम खाली (🔵) है और कितने छात्रों का। जाँचने वाले कॉलम नीचे के बॉक्स से बदल भी सकते हैं (PG में जहाँ Minor/MDC जैसे कॉलम नहीं होते, वहाँ अपनी पसंद के कॉलम चुनें)।")

    _skip_kw = ['minor', 'mdc', 'voc', 'skill', 'pw', 'project']
    _bl_deg = deg_col if (deg_col and deg_col in df_filtered.columns) else None
    _bl_br = None
    for _kws in (['branch', 'stream'], ['subject']):
        _bl_br = next((c for c in df_filtered.columns if c != _bl_deg
                       and any(k in str(c).lower() for k in _kws)
                       and not any(k in str(c).lower() for k in _skip_kw)), None)
        if _bl_br is not None:
            break

    _bl_default = [c for c in (minor_col_found, mdc_col_found, voc_col_found, pw_col_found) if c]
    if _bl_br is not None and _bl_br not in _bl_default:
        _bl_default.append(_bl_br)

    # कॉलम-सूची बदलने पर (नई फ़ाइल) चुनाव अपने-आप नए सिरे से शुरू हो, इसलिए key में कॉलमों की पहचान जोड़ी है
    _bl_sig = hashlib.md5("|".join(map(str, df_filtered.columns)).encode("utf-8")).hexdigest()[:8]
    _bl_key = f"blank_cols_{prefix}_{_bl_sig}"
    if _bl_key not in st.session_state:
        st.session_state[_bl_key] = _bl_default

    st.multiselect(
        "🔎 किन कॉलम में खाली जाँचना है:",
        options=list(df_filtered.columns),
        key=_bl_key
    )
    _bl_cols = [c for c in st.session_state[_bl_key] if c in df_filtered.columns]

    if not _bl_cols:
        st.info("ℹ️ ऊपर के बॉक्स से कम से कम एक कॉलम चुनें, फिर खाली डेटा की सूची यहाँ दिखेगी।")
    else:
        def _bl_clean(series):
            s_ = series.astype(str).str.strip()
            return s_.mask(series.isna() | (s_ == "") | (s_.str.lower() == "nan"), "(खाली/Blank)")

        _work = df_filtered.copy()
        _work["Degree (डिग्री)"] = _bl_clean(_work[_bl_deg]) if _bl_deg else "—"
        _work["Branch (ब्रांच)"] = _bl_clean(_work[_bl_br]) if _bl_br else "—"
        _ex_s = pd.Series(_exempt_arr, index=_work.index)
        _cat_set = {c_ for c_ in (minor_col_found, mdc_col_found, voc_col_found, pw_col_found) if c_}
        for _c in _bl_cols:
            _fl = _work[_c].isna() | (_work[_c].astype(str).str.strip() == "")
            if _c in _cat_set:
                _fl = _fl & ~_ex_s          # ⚪ खाली-छूट वाली डिग्री+ब्रांच में Minor..PW का खाली नहीं गिनना
            _work[f"__b__{_c}"] = _fl
        _flag_cols = [f"__b__{_c}" for _c in _bl_cols]
        _work["__any__"] = _work[_flag_cols].any(axis=1)
        if int(_ex_s.sum()) > 0:
            st.caption(f"⚪ खाली-छूट वाली डिग्री+ब्रांच के {int(_ex_s.sum())} छात्रों के Minor/MDC/Voc/PW यहाँ गिने नहीं गए (सेटिंग ऊपर 'खाली-छूट सेटिंग' में है)।")

        _agg = {"कुल छात्र (Total)": ("__any__", "size"), "🔵 खाली वाले छात्र": ("__any__", "sum")}
        for _c in _bl_cols:
            _agg[f"🔵 {_c}"] = (f"__b__{_c}", "sum")
        _bl_summary = _work.groupby(["Degree (डिग्री)", "Branch (ब्रांच)"]).agg(**_agg).reset_index()
        for _c in ["🔵 खाली वाले छात्र"] + [f"🔵 {_c}" for _c in _bl_cols]:
            _bl_summary[_c] = _bl_summary[_c].astype(int)

        def _bl_reason(r):
            _parts = [f"{_c}: {int(r[f'🔵 {_c}'])} छात्र" for _c in _bl_cols if r[f"🔵 {_c}"] > 0]
            return ("🔵 खाली → " + " ; ".join(_parts)) if _parts else ""
        _bl_summary["📝 कारण (Reason)"] = _bl_summary.apply(_bl_reason, axis=1)

        _total_combos = len(_bl_summary)
        _blank_combos = int((_bl_summary["🔵 खाली वाले छात्र"] > 0).sum())
        _blank_students = int(_work["__any__"].sum())
        _blank_cells = int(sum(_work[f].sum() for f in _flag_cols))

        bm1, bm2, bm3, bm4 = st.columns(4)
        with bm1:
            st.metric("🎓 कुल डिग्री+ब्रांच", _total_combos)
        with bm2:
            st.metric("🔵 खाली वाली डिग्री+ब्रांच", _blank_combos)
        with bm3:
            st.metric("👥 खाली वाले छात्र", _blank_students)
        with bm4:
            st.metric("🔵 कुल खाली सेल", _blank_cells)

        if _blank_cells == 0:
            st.success("✅ चुने गए कॉलम में कोई भी खाली डेटा नहीं मिला।")
        else:
            _show_all_bl = st.checkbox("बिना खाली वाली डिग्री+ब्रांच भी दिखाएँ", value=False, key=f"blank_show_all_{prefix}")
            _bl_show = _bl_summary if _show_all_bl else _bl_summary[_bl_summary["🔵 खाली वाले छात्र"] > 0]
            _bl_show = _bl_show.sort_values(["🔵 खाली वाले छात्र", "Degree (डिग्री)"], ascending=[False, True]).reset_index(drop=True)

            _bl_blue = 'background-color: #d1ecf1; color: #0c5460; font-weight: bold; border: 2px solid #17a2b8;'
            _bl_blue_cols = [c for c in _bl_show.columns if "🔵" in c]

            def _bl_styler(row):
                _any_b = any(row[c] > 0 for c in _bl_blue_cols)
                out = []
                for c in row.index:
                    if c in _bl_blue_cols and row[c] > 0:
                        out.append(_bl_blue)
                    elif c == "📝 कारण (Reason)" and row[c] and _any_b:
                        out.append(_bl_blue)
                    else:
                        out.append("")
                return out

            show_list(
                _bl_show.style.apply(_bl_styler, axis=1),
                hide_index=True,
                use_container_width=True,
                height=min(38 * (len(_bl_show) + 1) + 3, 650),
                column_config={"📝 कारण (Reason)": st.column_config.TextColumn(width=500)}
            )

            _bd1, _bd2 = st.columns(2)
            with _bd1:
                st.download_button(
                    label="📥 खाली-डेटा सूची CSV में डाउनलोड करें",
                    data=_bl_show.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"{prefix.upper()}_Blank_Degree_Branch_Report.csv",
                    mime="text/csv",
                    key=f"blank_dl_csv_{prefix}",
                    use_container_width=True
                )
            with _bd2:
                st.download_button(
                    label="📊 खाली-डेटा सूची Excel (XLSX) में डाउनलोड करें",
                    data=generate_summary_excel_bytes(_bl_show, sheet_name=f"{prefix.upper()}_Blank"),
                    file_name=f"{prefix.upper()}_Blank_Degree_Branch_Report.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"blank_dl_xlsx_{prefix}",
                    use_container_width=True
                )

            # 👨‍🎓 छात्र-वार सूची (ताकि सीधे पता चले कि किस छात्र का कौन सा कॉलम भरना है)
            _bl_rows = _work[_work["__any__"]]
            with st.expander(f"👨‍🎓 छात्र-वार खाली सूची ({len(_bl_rows)} छात्र)"):
                _stu = pd.DataFrame({"टेबल में रो नं.": _bl_rows.index})
                if key_col and key_col in _bl_rows.columns:
                    _stu["छात्र (Key)"] = _bl_rows[key_col].astype(str).values
                _stu["Degree (डिग्री)"] = _bl_rows["Degree (डिग्री)"].values
                _stu["Branch (ब्रांच)"] = _bl_rows["Branch (ब्रांच)"].values
                _stu["🔵 खाली कॉलम"] = _bl_rows.apply(
                    lambda r: ", ".join(_c for _c in _bl_cols if r[f"__b__{_c}"]), axis=1
                ).values
                show_list(_stu, hide_index=True, use_container_width=True, height=min(38 * (len(_stu) + 1) + 3, 500))


    # =====================================================================
    # ✅ "गलत विषय" Approve करने का सिस्टम
    # =====================================================================
    st.divider()
    st.subheader("🛠️ गलत विषय Approve करें")
    st.caption("अगर किसी छात्र का विषय मास्टर गाइडलाइन से मैच नहीं हो रहा लेकिन वह सही है, तो यहाँ से उसे Approve करें — फिर वह टेबल में लाल नहीं, हरा (✅ Approved) दिखेगा।")

    pending_students = []
    for position, (index, row) in enumerate(df_filtered.iterrows()):
        mismatched_cols = compute_row_mismatches(row)
        if mismatched_cols:
            student_key = get_student_key(row, position, key_col)
            if not get_approval(student_key, prefix):
                pending_students.append((index, row, student_key, mismatched_cols))

    if not pending_students:
        st.info("✅ फिलहाल कोई भी 'गलत विषय' वाला छात्र Approve होने के लिए बाकी नहीं है।")
    else:
        for index, row, student_key, mismatched_cols in pending_students:
            name_display = str(row[key_col]) if key_col and key_col in df_filtered.columns else f"रो #{index}"
            with st.expander(f"⚠️ {name_display} — गलत कॉलम: {', '.join(mismatched_cols)}"):
                st.write({c: row[c] for c in mismatched_cols})
                appr_col1, appr_col2 = st.columns([2, 1])
                with appr_col1:
                    approver_role = st.selectbox(
                        "किसने Approve किया?",
                        ["Nodal", "Student", "Principal"],
                        key=f"approver_role_{prefix}_{student_key}_{index}"
                    )
                with appr_col2:
                    st.write("")
                    if st.button("✅ Approve करें", key=f"approve_btn_{prefix}_{student_key}_{index}", use_container_width=True):
                        add_approval(student_key, prefix, approver_role)
                        st.success(f"🎉 {name_display} को {approver_role} द्वारा Approve कर दिया गया!")
                        st.rerun()

    # =====================================================================
    # 📋 Approved List (जिन छात्रों का गलत विषय Approve किया जा चुका है)
    # =====================================================================
    st.divider()
    st.subheader("📋 Approved List")
    st.caption("यहाँ वो सभी छात्र दिखेंगे जिनका 'गलत विषय' मान्य (Approve) किया जा चुका है — साथ में किसने Approve किया, यह भी दिखेगा।")

    if not all_approvals_now:
        st.info("अभी तक कोई भी छात्र Approve नहीं हुआ है।")
    else:
        approved_rows = [
            {"छात्र (Key)": sk, "Approve किया": ab, "समय": at}
            for sk, ab, at in all_approvals_now
        ]
        approved_display_df = pd.DataFrame(approved_rows)
        show_list(approved_display_df, use_container_width=True, hide_index=True)
        panel_orientation = st.radio(
            "🖨️ प्रिंट ओरिएंटेशन चुनें:",
            options=["📄 Portrait (सीधा)", "📃 Landscape (आड़ा)"],
            horizontal=True,
            key=f"orientation_panel_{prefix}"
        )
        render_print_button(
            approved_display_df,
            title=f"Approved List - {prefix.upper()}",
            key_suffix=f"panel_{prefix}",
            orientation="landscape" if "Landscape" in panel_orientation else "portrait"
        )

        revoke_choice = st.selectbox(
            "❌ किसी Approval को हटाना है? (Revoke करें):",
            ["-- चुनें --"] + [a[0] for a in all_approvals_now],
            key=f"revoke_select_{prefix}"
        )
        if revoke_choice != "-- चुनें --":
            if st.button("🗑️ चुनी गई Approval हटाएं (Revoke)", key=f"revoke_btn_{prefix}"):
                remove_approval(revoke_choice, prefix)
                st.success("🎉 Approval हटा दी गई — यह छात्र अब फिर से 'गलत विषय' में गिना जाएगा।")
                st.rerun()


_OLE_MAGIC = b"\xd0\xcf\x11\xe0"   # असली .xls (पुराना Excel)


_ZIP_MAGIC = b"PK"                # असली .xlsx / .ods


class _HTMLTableParser(HTMLParser):
    """बिना किसी एक्स्ट्रा लाइब्रेरी (lxml/bs4) के HTML <table> पढ़ने वाला पार्सर।"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self._stack = []
        self._row = None
        self._cell = None

    def _close_cell(self):
        if self._cell is not None and self._row is not None:
            self._row.append("".join(self._cell).strip())
        self._cell = None

    def _close_row(self):
        self._close_cell()
        if self._row is not None and self._stack and self._row:
            self._stack[-1].append(self._row)
        self._row = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._stack.append([])
        elif tag == "tr" and self._stack:
            self._close_row()
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._close_cell()
            self._cell = []
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            self._close_cell()
        elif tag == "tr":
            self._close_row()
        elif tag == "table" and self._stack:
            self._close_row()
            self.tables.append(self._stack.pop())

    def finish(self):
        self._close_row()
        while self._stack:
            self.tables.append(self._stack.pop())


def _html_tables_to_df(text):
    parser = _HTMLTableParser()
    parser.feed(text)
    parser.close()
    parser.finish()
    tables = [t for t in parser.tables if t]
    if not tables:
        raise ValueError("HTML में कोई टेबल नहीं मिली")
    rows = max(tables, key=len)                      # सबसे बड़ी टेबल = असली डेटा
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    header = [h if h else f"Unnamed: {i}" for i, h in enumerate(rows[0])]
    return pd.DataFrame(rows[1:], columns=header)


def _spreadsheetml_to_df(raw):
    """Excel 2003 'XML Spreadsheet' फ़ाइल (पहली शीट)।"""
    ns = "{urn:schemas-microsoft-com:office:spreadsheet}"
    root = ET.fromstring(raw)
    ws = root.find(f"{ns}Worksheet")
    if ws is None:
        raise ValueError("XML में कोई वर्कशीट नहीं मिली")
    rows = []
    for row in ws.iter(f"{ns}Row"):
        vals = []
        for cell in row.findall(f"{ns}Cell"):
            idx = cell.get(f"{ns}Index")
            if idx:
                while len(vals) < int(idx) - 1:
                    vals.append("")
            data = cell.find(f"{ns}Data")
            vals.append("".join(data.itertext()).strip() if data is not None else "")
        rows.append(vals)
    if not rows:
        raise ValueError("XML शीट खाली है")
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    header = [h if h else f"Unnamed: {i}" for i, h in enumerate(rows[0])]
    return pd.DataFrame(rows[1:], columns=header)


def _decode_text_bytes(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def _delimited_text_to_df(text):
    if "\x00" in text[:20000]:
        raise ValueError("यह टेक्स्ट नहीं, बाइनरी फ़ाइल लगती है")
    first_line = text.lstrip("\ufeff").split("\n", 1)[0]
    counts = {d: first_line.count(d) for d in ("\t", ",", ";", "|")}
    sep = max(counts, key=counts.get)
    if counts[sep] == 0:
        raise ValueError("कोई कॉलम-सेपरेटर (Tab/Comma) नहीं मिला")
    return pd.read_csv(io.StringIO(text), sep=sep)


@st.cache_data(show_spinner=False)
def get_excel_sheet_names(raw):
    """असली Excel फ़ाइल की शीट्स के नाम (नकली .xls के लिए खाली लिस्ट)।"""
    if raw[:4] == _OLE_MAGIC or raw[:2] == _ZIP_MAGIC:
        try:
            return pd.ExcelFile(io.BytesIO(raw)).sheet_names
        except Exception:
            return []
    return []


def excel_bytes_to_dataframe(raw, sheet_name=0):
    """.xls / .xlsx को DataFrame में पढ़ता है। कई पोर्टल .xls नाम से असल में
    HTML / XML / टेक्स्ट फ़ाइल देते हैं — उन सबको भी संभालता है।"""
    if not raw:
        raise ValueError("फ़ाइल खाली है")
    # 1) असली Excel (xls / xlsx / ods)
    if raw[:4] == _OLE_MAGIC or raw[:2] == _ZIP_MAGIC:
        return pd.read_excel(io.BytesIO(raw), sheet_name=sheet_name)
    # 2) नकली .xls: अंदर से देखकर टाइप पहचानना
    text = _decode_text_bytes(raw)
    sample = text[:500000].lower()
    try:
        if "urn:schemas-microsoft-com:office:spreadsheet" in sample:
            return _spreadsheetml_to_df(raw)
        if "<table" in sample:
            return _html_tables_to_df(text)
        return _delimited_text_to_df(text)
    except Exception as e:
        raise ValueError(
            f"यह फ़ाइल असली Excel नहीं है और पढ़ी भी नहीं जा सकी ({e}). "
            f"फ़ाइल की शुरुआत: {raw[:150]!r}"
        ) from e


@st.cache_data(show_spinner="🔄 Excel फ़ाइल को CSV में बदला जा रहा है...")
def excel_bytes_to_csv_bytes(raw, sheet_name=0):
    """Excel bytes → (CSV bytes, रोज़ की संख्या)। utf-8-sig ताकि हिंदी Excel में भी सही खुले।"""
    df_in = excel_bytes_to_dataframe(raw, sheet_name)
    return df_in.to_csv(index=False).encode("utf-8-sig"), len(df_in)


def build_branch_subject_blocks(df, deg_c, br_c, cats):
    """cats = [(label, column_name), ...] -> हर Degree+Branch के लिए एक ब्लॉक"""
    blocks = []
    for (d_, b_), g_ in df.groupby([deg_c, br_c], sort=False):
        cat_lists = []
        for _lbl, _cn in cats:
            s_ = g_[_cn].dropna().astype(str).str.strip()
            s_ = s_[(s_ != "") & (s_.str.lower() != "nan")]
            items_ = sorted(s_.value_counts().items(), key=lambda kv: (-kv[1], kv[0]))
            cat_lists.append([(str(n_), int(c_)) for n_, c_ in items_])
        n_rows = max([1] + [len(x_) for x_ in cat_lists])
        blocks.append({"degree": d_, "branch": b_, "total": int(len(g_)), "cats": cat_lists, "n": n_rows})
    blocks.sort(key=lambda x_: (str(x_["degree"]), -x_["total"], str(x_["branch"])))
    return blocks


def branch_subject_sheet_html(blocks, cat_labels):
    """स्क्रीन पर दिखाने के लिए rowspan (मर्ज) वाली HTML तालिका"""
    def _e(x):
        return _html.escape(str(x)).replace("$", "&#36;")
    th = "position:sticky;top:0;background:#FFC15E;color:#5A1F06;padding:8px 10px;border:1px solid #FFD38A;text-align:center;font-size:13px;white-space:nowrap;z-index:2;"
    h = ['<div style="max-height:650px;overflow:auto;border:1px solid #FFD38A;border-radius:6px;">',
         '<table style="border-collapse:collapse;width:100%;font-size:13.5px;color:#111;">', '<thead><tr>']
    heads = ["Degree (डिग्री)", "Branch (ब्रांच)", "Total Admission"]
    for l_ in cat_labels:
        heads += [f"{l_} (विषय)", f"{l_} Count"]
    for t_ in heads:
        h.append(f'<th style="{th}">{_e(t_)}</th>')
    h.append("</tr></thead><tbody>")
    for bi, b_ in enumerate(blocks):
        bg = "#FFF9EC" if bi % 2 == 0 else "#FFFFFF"
        td = f"padding:6px 10px;border:1px solid #FFD38A;background:{bg};"
        for i in range(b_["n"]):
            h.append("<tr>")
            if i == 0:
                rs = b_["n"]
                h.append(f'<td rowspan="{rs}" style="{td}vertical-align:middle;text-align:center;font-weight:700;">{_e(b_["degree"])}</td>')
                h.append(f'<td rowspan="{rs}" style="{td}vertical-align:middle;text-align:center;font-weight:700;">{_e(b_["branch"])}</td>')
                h.append(f'<td rowspan="{rs}" style="{td}vertical-align:middle;text-align:center;font-weight:800;color:#7A2E0E;">{b_["total"]}</td>')
            for items in b_["cats"]:
                if i < len(items):
                    h.append(f'<td style="{td}">{_e(items[i][0])}</td><td style="{td}text-align:center;">{items[i][1]}</td>')
                else:
                    h.append(f'<td style="{td}"></td><td style="{td}"></td>')
            h.append("</tr>")
    h.append("</tbody></table></div>")
    return "".join(h)


def generate_branch_subject_sheet_excel_bytes(blocks, cat_labels, sheet_name="Branch_Subject_Sheet"):
    """असली merged cells वाली Excel शीट"""
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Border, Side, Font, Alignment
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "".join(ch for ch in str(sheet_name) if ch not in '[]:*?/\\')[:31] or "Sheet1"

    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", start_color="1A3C6E", end_color="1A3C6E")
    band_a = PatternFill("solid", start_color="EAF1FB", end_color="EAF1FB")
    band_b = PatternFill("solid", start_color="FFFFFF", end_color="FFFFFF")

    headers = ["Degree (डिग्री)", "Branch (ब्रांच)", "Total Admission"]
    for l_ in cat_labels:
        headers += [f"{l_} (विषय)", f"{l_} Count"]
    ncols = len(headers)

    for c_i, t_ in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=c_i, value=t_)
        cell.fill = head_fill
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

    r = 2
    for bi, b_ in enumerate(blocks):
        start, end = r, r + b_["n"] - 1
        fill = band_a if bi % 2 == 0 else band_b
        for rr in range(start, end + 1):
            for cc in range(1, ncols + 1):
                cell = ws.cell(row=rr, column=cc)
                cell.fill = fill
                cell.border = border
        for cc, val in ((1, b_["degree"]), (2, b_["branch"]), (3, b_["total"])):
            cell = ws.cell(row=start, column=cc, value=val)
            cell.font = Font(bold=True)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            if end > start:
                ws.merge_cells(start_row=start, start_column=cc, end_row=end, end_column=cc)
        for k, items in enumerate(b_["cats"]):
            for i, (name_, cnt_) in enumerate(items):
                ws.cell(row=start + i, column=4 + 2 * k, value=name_).alignment = Alignment(vertical="center", wrap_text=True)
                ws.cell(row=start + i, column=5 + 2 * k, value=cnt_).alignment = Alignment(horizontal="center", vertical="center")
        r = end + 1

    widths = [22, 28, 16] + [34, 12] * len(cat_labels)
    for c_i, w_ in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(c_i)].width = w_
    ws.freeze_panes = "A2"

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def generate_summary_excel_bytes(summary_df, sheet_name="Summary", students_df=None, student_flags=None, students_sheet_name="Reason_Students"):
    from openpyxl.styles import PatternFill, Border, Side, Font, Alignment
    from openpyxl.utils import get_column_letter

    safe_sheet = "".join(ch for ch in str(sheet_name) if ch not in '[]:*?/\\')[:31] or "Summary"
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, index=False, sheet_name=safe_sheet)
        ws = writer.sheets[safe_sheet]

        thin = Side(style="thin", color="BFBFBF")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        red_fill = PatternFill("solid", start_color="F8D7DA", end_color="F8D7DA")
        blue_fill = PatternFill("solid", start_color="D1ECF1", end_color="D1ECF1")
        head_fill = PatternFill("solid", start_color="1A3C6E", end_color="1A3C6E")

        cols = list(summary_df.columns)
        red_idx = [i for i, c in enumerate(cols) if "🔴" in str(c)]      # "गलत" वाले कॉलम
        blue_idx = [i for i, c in enumerate(cols) if "🔵" in str(c)]     # "खाली" वाले कॉलम
        reason_idx = next((i for i, c in enumerate(cols) if "Reason" in str(c)), None)

        # हेडर
        for c_i in range(1, len(cols) + 1):
            cell = ws.cell(row=1, column=c_i)
            cell.fill = head_fill
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border

        # डेटा रो: गलत > 0 = लाल सेल, खाली > 0 = नीला सेल, कारण सेल = लाल (गलत हो तो) वरना नीला
        for r_i, (_, row) in enumerate(summary_df.iterrows(), start=2):
            if str(row.iloc[0]).startswith("कुल योग"):
                for c_i0 in range(len(cols)):
                    cell = ws.cell(row=r_i, column=c_i0 + 1)
                    cell.border = border
                    cell.fill = head_fill
                    cell.font = Font(bold=True, color="FFFFFF")
                continue
            any_w = any(row.iloc[i] > 0 for i in red_idx)
            any_b = any(row.iloc[i] > 0 for i in blue_idx)
            for c_i0 in range(len(cols)):
                cell = ws.cell(row=r_i, column=c_i0 + 1)
                cell.border = border
                is_reason = (c_i0 == reason_idx)
                cell.alignment = Alignment(vertical="top", wrap_text=is_reason)
                fill, fcolor = None, "000000"
                if c_i0 in red_idx and row.iloc[c_i0] > 0:
                    fill, fcolor = red_fill, "721C24"
                elif c_i0 in blue_idx and row.iloc[c_i0] > 0:
                    fill, fcolor = blue_fill, "0C5460"
                elif is_reason and str(row.iloc[c_i0]).strip():
                    fill, fcolor = (red_fill, "721C24") if any_w else ((blue_fill, "0C5460") if any_b else (None, "000000"))
                if is_reason:
                    cell.value = str(row.iloc[c_i0]).replace("  ||  ", "\n")   # हर श्रेणी नई लाइन में
                if fill is not None:
                    cell.fill = fill
                    cell.font = Font(bold=True, color=fcolor)

        # कॉलम चौड़ाई (कारण कॉलम चौड़ा + टेक्स्ट रैप)
        for c_i, name in enumerate(cols):
            if c_i == reason_idx:
                width = 100
            else:
                longest = max([len(str(name))] + [len(str(v)) for v in summary_df.iloc[:, c_i].tolist()])
                width = min(max(longest + 3, 12), 40)
            ws.column_dimensions[get_column_letter(c_i + 1)].width = width

        ws.freeze_panes = "C2"
        _last_r = ws.max_row - 1 if str(summary_df.iloc[-1, 0]).startswith("कुल योग") and ws.max_row > 2 else ws.max_row
        ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{_last_r}"   # फ़िल्टर/सॉर्ट में Total रो शामिल नहीं

        # 📄 शीट 2: Reason वाले छात्रों की लिस्ट (जिनका Minor/MDC/Voc/PW गलत या खाली है)
        if students_df is not None:
            safe_sheet2 = "".join(ch for ch in str(students_sheet_name) if ch not in '[]:*?/\\')[:31] or "Reason_Students"
            if safe_sheet2 == safe_sheet:
                safe_sheet2 = (safe_sheet2[:28] + "_2")
            if students_df.empty:
                pd.DataFrame({"सूचना": ["कोई भी गलत (🔴) या खाली (🔵) एंट्री वाला छात्र नहीं मिला।"]}).to_excel(
                    writer, index=False, sheet_name=safe_sheet2)
                ws2 = writer.sheets[safe_sheet2]
                ws2.column_dimensions["A"].width = 70
            else:
                students_df.to_excel(writer, index=False, sheet_name=safe_sheet2)
                ws2 = writer.sheets[safe_sheet2]
                cols2 = list(students_df.columns)
                reason_i2 = next((i for i, c in enumerate(cols2) if "Reason" in str(c)), None)
                for c_i in range(1, len(cols2) + 1):
                    cell = ws2.cell(row=1, column=c_i)
                    cell.fill = head_fill
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                    cell.border = border
                flags = student_flags or {}
                for r_i in range(len(students_df)):
                    row_has_w = False
                    row_has_b = False
                    for c_i0, cname in enumerate(cols2):
                        cell = ws2.cell(row=r_i + 2, column=c_i0 + 1)
                        cell.border = border
                        cell.alignment = Alignment(vertical="top", wrap_text=(c_i0 == reason_i2))
                        f_list = flags.get(cname)
                        f = f_list[r_i] if f_list is not None else ""
                        if r_i % 2 == 1 and not f:
                            cell.fill = PatternFill("solid", start_color="F4F7FD", end_color="F4F7FD")
                        if f == "w":
                            cell.fill = red_fill
                            cell.font = Font(bold=True, color="721C24")
                            row_has_w = True
                        elif f == "b":
                            cell.fill = blue_fill
                            cell.font = Font(bold=True, color="0C5460")
                            row_has_b = True
                    if reason_i2 is not None:
                        rc = ws2.cell(row=r_i + 2, column=reason_i2 + 1)
                        if row_has_w:
                            rc.fill = red_fill
                            rc.font = Font(bold=True, color="721C24")
                        elif row_has_b:
                            rc.fill = blue_fill
                            rc.font = Font(bold=True, color="0C5460")
                for c_i, name in enumerate(cols2):
                    if c_i == reason_i2:
                        width = 70
                    else:
                        longest = max([len(str(name))] + [len(str(v)) for v in students_df.iloc[:, c_i].tolist()[:500]])
                        width = min(max(longest + 3, 10), 32)
                    ws2.column_dimensions[get_column_letter(c_i + 1)].width = width
                ws2.freeze_panes = "B2"
                ws2.auto_filter.ref = ws2.dimensions
    return output.getvalue()


def load_permanent_data(course_type):
    """NEP के अलग database की जगह admission का Master Data।"""
    pg = MASTER["Degree"].map(IS_PG).astype(bool)
    data = MASTER[(pg if course_type == "PG" else ~pg) & (MASTER["Degree"] != "")].reset_index(drop=True)
    # विषय वाले column पहले रखें, ताकि PW की पहचान 'CCE Marks' से न हो जाए
    first = [c for c in ["Admission Application Number", "Student Name", "Father Name", "Degree", "Branch", "Minor Subjects",
                         "MDC Subjects", "Vocational Subjects", "PW/Ap/CE Subjects"] if c in data.columns]
    return data[first + [c for c in data.columns if c not in first]]


def load_p1_last_upload():
    """7 शीट वाले Excel की Sheet 1: पूरा Master Data।"""
    return MASTER.copy(), "Master_Data"


if LEVEL == "UG":
    st.title("🎓 Undergraduate (UG) चेकिंग एवं त्रुटि सुधार पैनल")
    if is_panel_hidden("p3") and not is_admin_session:
        st.warning("🔒 यह पैनल फिलहाल Admin द्वारा Hide किया गया है। डेटा उपलब्ध नहीं है।")
        show_list(pd.DataFrame(), use_container_width=True)
        st.stop()
    df_ug = load_permanent_data("UG")
    
    if df_ug is None or df_ug.empty: 
        st.info("ℹ️ UG डेटाबेस खाली है। कृपया पहले Panel 2 से डेटा अप्रूव करें।")
    else:
        # ℹ️ UG डेटाबेस की वो डिग्री जो इस पैनल की डिग्री-सूची में नहीं आतीं (इसलिए यहाँ नहीं दिखेंगी)
        _ug_dc, _ = detect_deg_branch_cols(df_ug)
        if _ug_dc:
            _hidden_ug = sorted({
                d for d in df_ug[_ug_dc].map(_norm_blank_label).unique()
                if not any(k in d.lower().replace(".", "").replace(" ", "") for k in UG_ALLOWED_KEYWORDS)
            })
            if _hidden_ug:
                _pg_like = [d for d in _hidden_ug if is_pg_route_value(d)]
                _msg = ("ℹ️ UG डेटाबेस में ये डिग्री हैं पर इस पैनल की डिग्री-सूची (BA, B.Sc., B.Com., B.H.Sc., BBA, BCA...) में नहीं आतीं, "
                        "इसलिए इस पैनल की टेबल में नहीं दिखेंगी (Dashboard में दिखेंगी): " + ", ".join(_hidden_ug))
                if _pg_like:
                    _msg += (f"\n\nइनमें {', '.join(_pg_like)} PG की डिग्री लगती है — यह पुराना डेटा है जो पहले UG में चला गया था। "
                             "अब P2 में नई फ़ाइल आने पर ऐसी डिग्री अपने-आप PG में जाएगी।")
                st.info(_msg)

        # ऑटो-कॉलम डिटेक्शन
        minor_col = next((c for c in df_ug.columns if 'minor' in c.lower()), None)
        mdc_col = next((c for c in df_ug.columns if 'mdc' in c.lower()), None)
        voc_col = next((c for c in df_ug.columns if 'voc' in c.lower() or 'skill' in c.lower()), None)
        pw_col = next((c for c in df_ug.columns if any(k in c.lower() for k in ['pw', 'project', 'ce'])), None)
        
        # ड्रॉपडाउन में दिखाने के लिए यूनिक लिस्ट
        opt_minor = df_ug[minor_col].dropna().unique().tolist() if minor_col else []
        opt_mdc = df_ug[mdc_col].dropna().unique().tolist() if mdc_col else []
        opt_voc = df_ug[voc_col].dropna().unique().tolist() if voc_col else []
        opt_pw = df_ug[pw_col].dropna().unique().tolist() if pw_col else []
        
        st.markdown("### 🛠️ स्टेप 1: डिग्री-वाइज मास्टर गाइडलाइन सेट करें")
        st.caption("नीचे दी गई प्रत्येक डिग्री के बॉक्स को खोलकर उसके मान्य विषय चुनें और फिर 'लॉक करें' बटन दबाएं।")
        
        # --- डेटाबेस से पहले से सेव नियमों को सुरक्षित लोड करना ---
        ug_master_rules = {}
        try:
            cursor.execute("SELECT rules_json FROM locked_rules WHERE panel_prefix = 'ug_master'")
            locked_row = cursor.fetchone()
            if locked_row and locked_row[0]:
                ug_master_rules = json.loads(locked_row[0])
        except Exception as e:
            pass

        # आपकी मांगी गई 6 विशिष्ट डिग्रियां
        target_degrees = ["BA", "B.Sc.", "B.Sc. Biotechnology", "B.H.Sc.", "B.Com.", "B.Com. Computer"]
        current_configured_rules = {}
        
        for deg in target_degrees:
            with st.expander(f"📘 {deg} के लिए वैध विषय नियम (Valid Subjects)"):
                c1, c2, c3, c4 = st.columns(4)
                
                # पहले से सेव नियमों को ड्रॉपडाउन में डिफ़ॉल्ट दिखाना
                saved_deg_rule = ug_master_rules.get(deg, {})
                default_min = [x for x in saved_deg_rule.get("minor", []) if x in opt_minor]
                default_mdc = [x for x in saved_deg_rule.get("mdc", []) if x in opt_mdc]
                default_voc = [x for x in saved_deg_rule.get("voc", []) if x in opt_voc]
                default_pw = [x for x in saved_deg_rule.get("pw", []) if x in opt_pw]
                
                with c1:
                    r_minor = st.multiselect(f"Valid Minor", opt_minor, default=default_min, key=f"ug_min_{deg}")
                with c2:
                    r_mdc = st.multiselect(f"Valid MDC", opt_mdc, default=default_mdc, key=f"ug_mdc_{deg}")
                with c3:
                    r_voc = st.multiselect(f"Valid Vocational", opt_voc, default=default_voc, key=f"ug_voc_{deg}")
                with c4:
                    r_pw = st.multiselect(f"Valid PW/Ap/CE", opt_pw, default=default_pw, key=f"ug_pw_{deg}")
                    
                current_configured_rules[deg] = {
                    "minor": r_minor,
                    "mdc": r_mdc,
                    "voc": r_voc,
                    "pw": r_pw
                }
        
        # नियमों को डेटाबेस में लॉक करने का बटन
        if st.button("🔒 UG मास्टर विषय नियमावली लॉक करें", key="lock_master_ug_btn"):
            try:
                cursor.execute("""
                    INSERT INTO locked_rules (panel_prefix, rules_json) 
                    VALUES (?, ?)
                    ON CONFLICT(panel_prefix) DO UPDATE SET rules_json = excluded.rules_json
                """, ("ug_master", json.dumps(current_configured_rules)))
                conn.commit()
                st.success("🎉 सभी डिग्रियों के नियम डेटाबेस में सुरक्षित हो गए हैं और नीचे की लिस्ट रंगीन हो गई है!")
                st.rerun()
            except Exception as e:
                st.error(f"त्रुटि: {e}")
            
        st.divider()
        
        # लाइव वैलिडेशन टेबल रन करना (डेटाबेस से लोड किए गए नियमों को प्राथमिकता दें)
        rules_to_apply = ug_master_rules if ug_master_rules else current_configured_rules
        allowed_ug = list(UG_ALLOWED_KEYWORDS)
        
        process_panel_validation(df_ug, "ug", allowed_ug, master_rules=rules_to_apply)
elif LEVEL == "PG":
    st.title("📜 Postgraduate (PG) चेकिंग एवं त्रुटि सुधार पैनल")
    if is_panel_hidden("p4") and not is_admin_session:
        st.warning("🔒 यह पैनल फिलहाल Admin द्वारा Hide किया गया है। डेटा उपलब्ध नहीं है।")
        show_list(pd.DataFrame(), use_container_width=True)
        st.stop()
    df_pg = load_permanent_data("PG")
    if df_pg is None or df_pg.empty: 
        st.info("ℹ️ PG डेटाबेस खाली है।")
    else: 
        process_panel_validation(df_pg, "pg", list(PG_ROUTE_KEYWORDS))
elif LEVEL == "N5":
    st.markdown("### 📊 Dashboard - डिग्री-वाइज लाइव काउंटर एवं विस्तृत डेटा समीक्षा")
    if is_panel_hidden("p5") and not is_admin_session:
        st.warning("🔒 यह पैनल फिलहाल Admin द्वारा Hide किया गया है। डेटा उपलब्ध नहीं है।")
        show_list(pd.DataFrame(), use_container_width=True)
        st.stop()
    st.write("नीचे दिए गए टैब पर क्लिक करें, फिर बटन चुनकर 'विषय समरी' या 'छात्रों की फुल लिस्ट' को पूरी स्क्रीन पर देखें।")
    
    # 🛠️ फिक्स: UG और PG दोनों का डेटा लोड करना और लिस्ट बनाना
    df_ug_all = load_permanent_data("UG")
    df_pg_all = load_permanent_data("PG")
    
    # वेरिएबल को सही ढंग से इनिशियलाइज़ करना (यह डिलीट होने से एरर आ रहा था)
    all_dfs = []
    if df_ug_all is not None and not df_ug_all.empty: 
        all_dfs.append(df_ug_all)
    if df_pg_all is not None and not df_pg_all.empty: 
        all_dfs.append(df_pg_all)
    
    # अब यह कंडीशन बिना किसी एरर के बिल्कुल सही रन होगी
    if not all_dfs:
        st.info("ℹ️ काउंट प्रदर्शित करने के लिए डेटाबेस में कोई डेटा उपलब्ध नहीं है। कृपया पहले Panel 2 से डेटा अप्रूव करें।")
    else:
        master_df = pd.concat(all_dfs, ignore_index=True)
        
        # ऑटो-कॉलम डिटेक्शन इंजन
        deg_col = next((c for c in master_df.columns if any(k in c.lower() for k in ['deg', 'course', 'class'])), None)
        br_col = next((c for c in master_df.columns if any(k in c.lower() for k in ['branch', 'stream', 'subject'])), None)
        minor_col = next((c for c in master_df.columns if 'minor' in c.lower()), None)
        mdc_col = next((c for c in master_df.columns if 'mdc' in c.lower()), None)
        voc_col = next((c for c in master_df.columns if 'voc' in c.lower() or 'skill' in c.lower()), None)
        pw_col = next((c for c in master_df.columns if any(k in c.lower() for k in ['pw', 'project', 'ce'])), None)
        
        # 🔒 डेटाबेस से UG मास्टर नियमों को सुरक्षित लोड करना
        ug_master_rules = {}
        try:
            cursor.execute("SELECT rules_json FROM locked_rules WHERE panel_prefix = 'ug_master'")
            locked_row = cursor.fetchone()
            if locked_row and locked_row[0]:
                ug_master_rules = json.loads(locked_row[0])
        except:
            pass

        # डिग्रियों की सूची की सटीक मैपिंग (P3 - UG Rules Panel जैसी ही 6 डिग्री/ब्रांच संरचना)
        target_degrees = [
            {"display": "UG", "scope": "UG"},
            {"display": "PG", "scope": "PG"},
            {"display": "BA", "keywords": ["ba"]},
            {"display": "B.Sc.", "keywords": ["bsc"], "exclude": ["biotech"]},
            {"display": "B.Sc. Biotechnology", "keywords": ["bsc", "biotech"]},
            {"display": "B.H.Sc.", "keywords": ["bhsc"]},
            {"display": "B.Com.", "keywords": ["bcom"], "exclude": ["computer"]},
            {"display": "B.Com. Computer", "keywords": ["bcom", "computer"]}
        ]

        # ---- UG / PG टैब के लिए helper: हर रो की डिग्री पहचानकर उसी के मास्टर नियम लगाना ----
        _degree_defs = [d for d in target_degrees if "keywords" in d]

        def _norm_txt(x):
            return str(x).strip().lower().replace(".", "").replace(" ", "")

        def _row_degree_name(row):
            _d = str(row[deg_col]) if deg_col and deg_col in row.index else ""
            _b = str(row[br_col]) if br_col and br_col in row.index else ""
            _v = (_d + " " + _b).lower().replace(".", "").replace(" ", "")
            _cands = []
            for _dd in _degree_defs:
                if all(k in _v for k in _dd["keywords"]) and not any(ex in _v for ex in _dd.get("exclude", [])):
                    _cands.append((-len(_dd["keywords"]), _v.find(_dd["keywords"][0]), _dd["display"]))
            if not _cands:
                return None
            _cands.sort()
            return _cands[0][2]

        # सभी डिग्रियों के लिए इंटरएक्टिव टैब्स
        tab_titles = [deg["display"] for deg in target_degrees]
        tabs = st.tabs(tab_titles)

        for index, deg_info in enumerate(target_degrees):
            with tabs[index]:
                st.markdown(f"## 🎓 {deg_info['display']} डैशबोर्ड बोर्ड")
                
                # छात्र सूची में से इस विशिष्ट डिग्री के छात्रों को फ़िल्टर करना
                _scope = deg_info.get("scope")
                _empty_rules = {"minor": [], "mdc": [], "voc": [], "pw": []}

                def _rules_for_row(row):
                    if _scope == "UG":
                        return ug_master_rules.get(_row_degree_name(row), _empty_rules) or _empty_rules
                    if _scope == "PG":
                        return _empty_rules  # PG के लिए अभी कोई मास्टर नियम सेट नहीं है
                    return ug_master_rules.get(deg_info['display'], _empty_rules) or _empty_rules

                if _scope == "UG":
                    df_deg_filtered = df_ug_all.reset_index(drop=True) if (df_ug_all is not None and not df_ug_all.empty) else pd.DataFrame()
                elif _scope == "PG":
                    df_deg_filtered = df_pg_all.reset_index(drop=True) if (df_pg_all is not None and not df_pg_all.empty) else pd.DataFrame()
                elif deg_col and deg_col in master_df.columns:
                    def match_degree(row):
                        # 🔧 फिक्स: Degree column + Branch column दोनों को मिलाकर चेक करना
                        # (Biotechnology / Commerce Computer जैसी ब्रांच अक्सर अलग Branch column में होती है)
                        deg_part = str(row[deg_col]) if deg_col else ""
                        br_part = str(row[br_col]) if br_col and br_col in master_df.columns else ""
                        v = (deg_part + " " + br_part).lower().replace(".", "").replace(" ", "").strip()
                        match = all(k in v for k in deg_info["keywords"])
                        if "exclude" in deg_info:
                            if any(ex in v for ex in deg_info["exclude"]):
                                match = False
                        return match
                    
                    df_deg_filtered = master_df[master_df.apply(match_degree, axis=1)].reset_index(drop=True)
                else:
                    df_deg_filtered = pd.DataFrame()

                if df_deg_filtered.empty:
                    st.warning(f"⚠️ डेटाबेस में `{deg_info['display']}` का कोई छात्र रिकॉर्ड नहीं मिला।")
                    continue
                
                # मास्टर नियम लोड करना
                deg_rule = ug_master_rules.get(deg_info['display'], {"minor":[], "mdc":[], "voc":[], "pw":[]})

                # ✨ जादुई टॉगल बटन: यह तय करेगा कि भाग 1 देखना है या भाग 2
                view_option = st.radio(
                    "देखने के लिए व्यू चुनें:",
                    options=["📈 भाग 1: विषय काउंटर समरी (Subject Summary Counters)", "📋 भाग 2: छात्रों की विस्तृत लिस्ट (Detailed Student List)"],
                    horizontal=True,
                    key=f"view_toggle_{deg_info['display']}"
                )
                
                st.divider()

                # -------------------------------------------------------------------------
                # 📈 केवल भाग 1 (विषय काउंटर समरी) - लाइव कलर कोडिंग और अमान्य विषय रेड फिक्स
                # -------------------------------------------------------------------------
                if view_option == "📈 भाग 1: विषय काउंटर समरी (Subject Summary Counters)":
                    st.markdown("### 📈 विषयों की लाइव स्थिति (Summary Counters)")
                    
                    # समरी के अंदर माइनर, एमडीसी स्विच करने के लिए हॉरिजॉन्टल बार
                    selected_category = st.radio(
                        "समीक्षा के लिए विषय प्रकार चुनें:",
                        options=["Minor (माइनर)", "MDC (एम.डी.सी.)", "Vocational (व्यवसायिक)", "Project/PW (परियोजना)"],
                        horizontal=True,
                        key=f"cat_selector_{deg_info['display']}"
                    )
                
                    # 🔒 डेटाबेस से P3 (UG Panel) के नियमों को बिल्कुल सही तरीके से लोड करना
                    current_deg_rules = {}
                    try:
                        cursor.execute("SELECT rules_json FROM locked_rules WHERE panel_prefix = 'ug_master'")
                        locked_row = cursor.fetchone()
                        if locked_row and locked_row[0]:
                            all_rules = json.loads(locked_row[0])
                            current_deg_rules = all_rules.get(deg_info['display'], {"minor":[], "mdc":[], "voc":[], "pw":[]})
                    except Exception as e:
                        pass
                
                    cat_mapping = {
                        "Minor (माइनर)": {"col_name": minor_col, "rule_key": "minor", "label": "विषय का नाम (Minor Subject)"},
                        "MDC (एम.डी.सी.)": {"col_name": mdc_col, "rule_key": "mdc", "label": "विषय का नाम (MDC Subject)"},
                        "Vocational (व्यवसायिक)": {"col_name": voc_col, "rule_key": "voc", "label": "विषय का नाम (Vocational Subject)"},
                        "Project/PW (परियोजना)": {"col_name": pw_col, "rule_key": "pw", "label": "प्रोजेक्ट प्रकार (Project Type)"}
                    }
                
                    current_cat = cat_mapping[selected_category]
                
                    if current_cat["col_name"] and current_cat["col_name"] in df_deg_filtered.columns:
                        # काउंट्स (फ्रीक्वेंसी) की लाइव गणना
                        counts = df_deg_filtered[current_cat["col_name"]].dropna().value_counts().reset_index()
                        counts.columns = ["Subject", "Count"]

                        if _scope:
                            # UG/PG टैब: हर छात्र की अपनी डिग्री के नियम से सही/गलत गिनना
                            _c_col = current_cat["col_name"]
                            _c_rk = current_cat["rule_key"]
                            _sub = df_deg_filtered[df_deg_filtered[_c_col].notna()].copy()

                            def _wrong_flag(r):
                                _vs = {_norm_txt(x) for x in _rules_for_row(r).get(_c_rk, [])}
                                return bool(_vs) and (_norm_txt(r[_c_col]) not in _vs)

                            _sub["_wrong"] = _sub.apply(_wrong_flag, axis=1)
                            counts = (
                                _sub.groupby(_c_col)["_wrong"].agg(["size", "sum"]).reset_index()
                                .sort_values("size", ascending=False).reset_index(drop=True)
                            )
                            counts.columns = ["Subject", "Count", "Wrong"]
                            counts["Wrong"] = counts["Wrong"].astype(int)
                        
                        if not counts.empty:
                            # P3 के लॉक नियमों से वैध विषयों का क्लीन सेट बनाना
                            valid_list = current_deg_rules.get(current_cat["rule_key"], [])
                            valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}
                            
                            # ✨ भाग 1 के लिए नया सख्त रो स्टाइलर इंजन (गलत विषय = चमकदार गाढ़ा लाल)
                            def row_styler(row):
                                if "Wrong" in row.index:
                                    if row["Wrong"] > 0:
                                        return ['background-color: #f8d7da; color: #721c24; font-weight: bold; border: 2px solid #dc3545;'] * len(row)
                                    return [''] * len(row)
                                sub_val = str(row["Subject"]).strip().lower().replace(".", "").replace(" ", "")
                                # यदि P3 में विषय चुने गए हैं और छात्र का विषय उसमें नहीं है, तो पूरी रो लाल होगी
                                if valid_set and (sub_val not in valid_set):
                                    return ['background-color: #f8d7da; color: #721c24; font-weight: bold; border: 2px solid #dc3545;'] * len(row)
                                return [''] * len(row)
                            
                            if current_cat["rule_key"] == "pw":
                                _sum_hdr_html = "<div class='mini-head'>Project Type Summary<br><span>(प्रोजेक्ट प्रकार की समरी सूची)</span></div>"
                            else:
                                _sum_hdr_html = "<div class='mini-head'>Subject Distribution Summary<br><span>(विषय आवंटन की समरी सूची)</span></div>"
                            _sum_key = "subsum_" + "".join(ch if ch.isalnum() else "_" for ch in deg_info["display"])
                            _show_summary = inline_section_toggle(_sum_key, _sum_hdr_html)
                            
                            # फुल स्क्रीन चौड़ाई (Width) के साथ काउंटर तालिका रेंडर करना
                            # 🔧 फिक्स: टेबल की ऊंचाई अब रोज़ की संख्या के हिसाब से खुद-ब-खुद सेट होगी,
                            # ताकि पूरी लिस्ट एक बार में दिखे और स्क्रॉल न करना पड़े
                            if _show_summary:
                                dynamic_height = min(38 * (len(counts) + 1) + 3, 2000)
                                show_list(
                                    counts.style.apply(row_styler, axis=1), 
                                    hide_index=True, 
                                    use_container_width=True,
                                    height=dynamic_height,
                                    column_config={
                                        "Subject": st.column_config.TextColumn(label=current_cat["label"], width=600), 
                                        "Count": st.column_config.NumberColumn(label="छात्रों की संख्या (Count)", width=150),
                                        **({"Wrong": st.column_config.NumberColumn(label="🔴 गलत (Wrong)", width=150)} if _scope else {})
                                    }
                                )
                        else:
                            st.caption("इस श्रेणी में कोई डेटा उपलब्ध नहीं है।")
                    else:
                        st.caption("डेटाबेस में संबंधित कॉलम नहीं मिला।")

                    # ---------------------------------------------------------------------
                    # 🎓 केवल UG / PG टैब: डिग्री + ब्रांच-वाइज समरी (Minor + MDC + Voc + PW सभी एक साथ)
                    # ---------------------------------------------------------------------
                    if _scope:
                        st.divider()
                        st.markdown(
                            '<div class="sum-banner"><div class="t">🎓 डिग्री + ब्रांच-वाइज समरी — Minor + MDC + Voc + PW (सभी एक साथ)</div></div>',
                            unsafe_allow_html=True
                        )
                        st.caption("हर डिग्री और ब्रांच के सामने कुल छात्र, और Minor / MDC / Vocational / Project-PW हर श्रेणी में कितने सही (✅), गलत (🔴) और खाली (🔵) हैं। 🔴 लाल सेल = उस डिग्री के मास्टर नियम से मेल न खाने वाला विषय | 🔵 नीला सेल = डेटा खाली है (PG में अभी कोई मास्टर नियम नहीं है, इसलिए वहाँ लाल नहीं दिखेगा)। 📝 कारण कॉलम में हर श्रेणी का पूरा कारण लिखा आता है।")

                        _db = df_deg_filtered.copy()

                        # डिग्री / ब्रांच कॉलम इसी टैब के अपने डेटा से पहचानना (PG के कॉलम नाम अलग हो सकते हैं)
                        _dc = deg_col if (deg_col and deg_col in _db.columns) else next(
                            (c for c in _db.columns if any(k in str(c).lower() for k in ['deg', 'course', 'class'])), None)
                        _skip_kw = ['minor', 'mdc', 'voc', 'skill', 'pw', 'project']
                        _bc = br_col if (br_col and br_col in _db.columns and br_col != _dc) else None
                        if _bc is None:
                            _bc = next((c for c in _db.columns if c != _dc and any(k in str(c).lower() for k in ['branch', 'stream'])), None)
                        if _bc is None:
                            _bc = next((c for c in _db.columns if c != _dc and 'subject' in str(c).lower()
                                        and not any(k in str(c).lower() for k in _skip_kw)), None)

                        def _clean_key(series):
                            s_ = series.astype(str).str.strip()
                            return s_.mask(series.isna() | (s_ == "") | (s_.str.lower() == "nan"), "(खाली/Blank)")

                        _db["Degree (डिग्री)"] = _clean_key(_db[_dc]) if _dc else "—"
                        _db["Branch (ब्रांच)"] = _clean_key(_db[_bc]) if _bc else "—"

                        _deg_options = ["सभी डिग्री"] + sorted(_db["Degree (डिग्री)"].unique().tolist())
                        _deg_pick = st.selectbox(
                            "डिग्री फ़िल्टर:",
                            _deg_options,
                            key=f"db_deg_filter_{deg_info['display']}_all"
                        )
                        if _deg_pick != "सभी डिग्री":
                            _db = _db[_db["Degree (डिग्री)"] == _deg_pick]

                        _red = 'background-color: #f8d7da; color: #721c24; font-weight: bold; border: 2px solid #dc3545;'
                        _blue = 'background-color: #d1ecf1; color: #0c5460; font-weight: bold; border: 2px solid #17a2b8;'

                        # चारों श्रेणियाँ एक साथ: Minor / MDC / Voc / PW
                        _all_cats = [("Minor", "minor", minor_col), ("MDC", "mdc", mdc_col), ("Voc", "voc", voc_col), ("PW", "pw", pw_col)]
                        _present_cats = [(l_, k_, c_) for (l_, k_, c_) in _all_cats if c_ and c_ in _db.columns]
                        _missing_cats = [l_ for (l_, k_, c_) in _all_cats if not (c_ and c_ in _db.columns)]

                        if _present_cats:
                            if _missing_cats:
                                st.caption("ℹ️ इस डेटा में इन श्रेणियों का कॉलम नहीं मिला, इसलिए ये समरी में शामिल नहीं हैं: " + ", ".join(_missing_cats))

                            # हर छात्र की डिग्री के हिसाब से मास्टर-नियम वाली डिग्री (एक बार निकालना)
                            if _scope == "UG" and len(_db):
                                _db["_rd"] = _db.apply(_row_degree_name, axis=1)
                            else:
                                _db["_rd"] = None

                            # ⚪ खाली-छूट वाली डिग्री+ब्रांच (UG/PG की सेटिंग)
                            _ex_pairs = get_blank_exempt_pairs("ug" if _scope == "UG" else "pg")
                            _ex_s = pd.Series([(d_, b_) in _ex_pairs for d_, b_ in zip(_db["Degree (डिग्री)"], _db["Branch (ब्रांच)"])], index=_db.index)

                            # हर श्रेणी के लिए गलत / खाली फ्लैग
                            for _lbl, _rk, _cn in _present_cats:
                                _empty_s = _db[_cn].isna() | (_db[_cn].astype(str).str.strip() == "")
                                _blank_s = _empty_s & ~_ex_s     # ⚪ खाली-छूट वाली डिग्री+ब्रांच में खाली नहीं गिनना
                                _norm_s = _db[_cn].astype(str).map(_norm_txt)
                                _wrong_s = pd.Series(False, index=_db.index)
                                if _scope == "UG":
                                    for _rd_name in _db["_rd"].dropna().unique():
                                        _allowed = {_norm_txt(x) for x in ((ug_master_rules.get(_rd_name) or {}).get(_rk, []))}
                                        if _allowed:
                                            _wrong_s = _wrong_s | ((_db["_rd"] == _rd_name) & ~_empty_s & ~_norm_s.isin(_allowed))
                                _db[f"_w_{_rk}"] = _wrong_s
                                _db[f"_b_{_rk}"] = _blank_s

                            _first_rk = _present_cats[0][1]
                            _agg = {"_total": (f"_w_{_first_rk}", "size")}
                            for _lbl, _rk, _cn in _present_cats:
                                _agg[f"_w_{_rk}"] = (f"_w_{_rk}", "sum")
                                _agg[f"_b_{_rk}"] = (f"_b_{_rk}", "sum")
                            _grp = _db.groupby(["Degree (डिग्री)", "Branch (ब्रांच)"]).agg(**_agg).reset_index()

                            # 📝 कारण (Reason): हर श्रेणी का पूरा कारण (कौन सा विषय गलत, कितने खाली)
                            def _reason_for_group(g):
                                lines = []
                                for _lbl, _rk, _cn in _present_cats:
                                    parts = []
                                    w = g[g[f"_w_{_rk}"]]
                                    if len(w):
                                        for _rd_name, _wg in w.groupby("_rd"):
                                            _vc = _wg[_cn].astype(str).str.strip().value_counts()
                                            _subj = ", ".join(f"{k} ({v})" for k, v in _vc.items())
                                            parts.append(f"🔴 {len(_wg)} छात्रों का विषय {_rd_name} के मास्टर नियम में मान्य नहीं है → {_subj}")
                                    _bn = int(g[f"_b_{_rk}"].sum())
                                    if _bn:
                                        parts.append(f"🔵 {_bn} छात्रों का खाली है (डेटा नहीं भरा गया)")
                                    if parts:
                                        lines.append(f"{_lbl}: " + " ; ".join(parts))
                                return "  ||  ".join(lines)

                            _reasons = {}
                            for (_d_k, _b_k), _g in _db.groupby(["Degree (डिग्री)", "Branch (ब्रांच)"]):
                                _reasons[(_d_k, _b_k)] = _reason_for_group(_g)

                            db_summary = _grp[["Degree (डिग्री)", "Branch (ब्रांच)"]].copy()
                            db_summary["कुल छात्र (Total)"] = _grp["_total"].astype(int)
                            for _lbl, _rk, _cn in _present_cats:
                                _w_col = _grp[f"_w_{_rk}"].astype(int)
                                _b_col = _grp[f"_b_{_rk}"].astype(int)
                                db_summary[f"{_lbl} ✅ सही"] = db_summary["कुल छात्र (Total)"] - _w_col - _b_col
                                db_summary[f"{_lbl} 🔴 गलत"] = _w_col
                                db_summary[f"{_lbl} 🔵 खाली"] = _b_col
                            db_summary["📝 कारण (Reason)"] = [
                                _reasons.get((_d_k, _b_k), "")
                                for _d_k, _b_k in zip(_grp["Degree (डिग्री)"], _grp["Branch (ब्रांच)"])
                            ]
                            db_summary = db_summary.sort_values(
                                ["Degree (डिग्री)", "कुल छात्र (Total)"], ascending=[True, False]
                            ).reset_index(drop=True)
                            _db_core = db_summary.copy()   # मेट्रिक्स के लिए बिना Total रो वाली कॉपी
                            _tot = {c_: "" for c_ in db_summary.columns}
                            _tot["Degree (डिग्री)"] = "कुल योग (GRAND TOTAL)"
                            _tot["Branch (ब्रांच)"] = ""
                            for c_ in db_summary.columns:
                                if c_ not in ("Degree (डिग्री)", "Branch (ब्रांच)", "📝 कारण (Reason)"):
                                    _tot[c_] = int(db_summary[c_].sum())
                            db_summary = pd.concat([db_summary, pd.DataFrame([_tot])], ignore_index=True)

                            _wrong_cols = [c for c in db_summary.columns if "🔴" in c]
                            _blank_cols = [c for c in db_summary.columns if "🔵" in c]

                            def _db_cell_styler(row):
                                if str(row["Degree (डिग्री)"]).startswith("कुल योग"):
                                    return ['background-color: #FFD166; color: #5A1F06; font-weight: bold;'] * len(row)
                                _any_w = any(row[c] > 0 for c in _wrong_cols)
                                _any_b = any(row[c] > 0 for c in _blank_cols)
                                out = []
                                for c in row.index:
                                    if c in _wrong_cols and row[c] > 0:
                                        out.append(_red)
                                    elif c in _blank_cols and row[c] > 0:
                                        out.append(_blue)
                                    elif c == "📝 कारण (Reason)" and row[c]:
                                        out.append(_red if _any_w else (_blue if _any_b else ""))
                                    else:
                                        out.append("")
                                return out

                            # 📄 शीट 2 के लिए: Reason वाले (गलत/खाली) छात्रों की व्यक्तिगत लिस्ट
                            _any_flag = pd.Series(False, index=_db.index)
                            for _lbl, _rk, _cn in _present_cats:
                                _any_flag = _any_flag | _db[f"_w_{_rk}"] | _db[f"_b_{_rk}"]
                            _stu = _db[_any_flag].sort_values(["Degree (डिग्री)", "Branch (ब्रांच)"], kind="stable")
                            _orig_cols = [c for c in df_deg_filtered.columns if c in _stu.columns]

                            def _stu_reason(r):
                                out_ = []
                                for _lbl, _rk, _cn in _present_cats:
                                    if r[f"_w_{_rk}"]:
                                        _rd_ = r["_rd"] if r["_rd"] else "इस डिग्री"
                                        out_.append(f"🔴 {_lbl}: '{str(r[_cn]).strip()}' — {_rd_} के मास्टर नियम में मान्य नहीं")
                                    elif r[f"_b_{_rk}"]:
                                        out_.append(f"🔵 {_lbl}: खाली (डेटा नहीं भरा गया)")
                                return "\n".join(out_)

                            students_df = _stu[_orig_cols].copy().reset_index(drop=True)
                            students_df.insert(0, "क्र.सं.", range(1, len(students_df) + 1))
                            students_df["📝 कारण (Reason)"] = [_stu_reason(r_) for _, r_ in _stu.iterrows()]
                            student_flags = {}
                            for _lbl, _rk, _cn in _present_cats:
                                student_flags[_cn] = [
                                    "w" if w_ else ("b" if b_ else "")
                                    for w_, b_ in zip(_stu[f"_w_{_rk}"].tolist(), _stu[f"_b_{_rk}"].tolist())
                                ]

                            dm1, dm2, dm3 = st.columns(3)
                            with dm1:
                                st.metric("🎓 कुल डिग्री+ब्रांच कॉम्बिनेशन", len(_db_core))
                            with dm2:
                                st.metric("🔴 कुल गलत एंट्री (सभी श्रेणी)", int(_db_core[_wrong_cols].to_numpy().sum()))
                            with dm3:
                                st.metric("🔵 कुल खाली सेल (सभी श्रेणी)", int(_db_core[_blank_cols].to_numpy().sum()))

                            show_list(
                                db_summary.style.apply(_db_cell_styler, axis=1),
                                hide_index=True,
                                use_container_width=True,
                                height=min(38 * (len(db_summary) + 1) + 3, 650),
                                column_config={"📝 कारण (Reason)": st.column_config.TextColumn(width=900)}
                            )

                            # 📝 लंबा कारण टेबल के सेल में कट सकता है, इसलिए पूरा कारण यहाँ भी दिखाना
                            _reason_rows = db_summary[db_summary["📝 कारण (Reason)"] != ""]
                            if not _reason_rows.empty:
                                with st.expander(f"📝 पूरा कारण देखें (लाल/नीली {len(_reason_rows)} ब्रांच)"):
                                    for _, _rr in _reason_rows.iterrows():
                                        _rtxt = str(_rr["📝 कारण (Reason)"])
                                        _lines_html = ""
                                        for _ln in _rtxt.split("  ||  "):
                                            _lc = "red" if "🔴" in _ln else "blue"
                                            _lines_html += f'<div class="rs-line {_lc}">{_html.escape(_ln).replace("$", "&#36;")}</div>'
                                        _cc = "red" if "🔴" in _rtxt else "blue"
                                        _ttl = _html.escape(f"{_rr['Degree (डिग्री)']} → {_rr['Branch (ब्रांच)']}").replace("$", "&#36;")
                                        st.markdown(
                                            f'<div class="reason-card {_cc}"><div class="rc-title">{_ttl}</div>{_lines_html}</div>',
                                            unsafe_allow_html=True
                                        )
                        else:
                            # इस डेटा में Minor/MDC/Voc/PW में से कोई कॉलम नहीं है — तब भी डिग्री+ब्रांच की गिनती दिखाना
                            students_df, student_flags = None, None
                            st.info("ℹ️ इस डेटा में Minor / MDC / Vocational / Project-PW में से किसी का कॉलम नहीं मिला, इसलिए नीचे सिर्फ डिग्री + ब्रांच के हिसाब से छात्रों की कुल संख्या दिखाई जा रही है।")
                            st.caption("इस डेटा में उपलब्ध कॉलम: " + ", ".join(str(c) for c in df_deg_filtered.columns))
                            db_summary = (
                                _db.groupby(["Degree (डिग्री)", "Branch (ब्रांच)"]).size().reset_index(name="कुल छात्र (Total)")
                                .sort_values(["Degree (डिग्री)", "कुल छात्र (Total)"], ascending=[True, False]).reset_index(drop=True)
                            )
                            dm1, dm2 = st.columns(2)
                            with dm1:
                                st.metric("🎓 कुल डिग्री+ब्रांच कॉम्बिनेशन", len(db_summary))
                            with dm2:
                                st.metric("👥 कुल छात्र", int(db_summary["कुल छात्र (Total)"].sum()))
                            db_summary = pd.concat([db_summary, pd.DataFrame([{
                                "Degree (डिग्री)": "कुल योग (GRAND TOTAL)", "Branch (ब्रांच)": "",
                                "कुल छात्र (Total)": int(db_summary["कुल छात्र (Total)"].sum())}])], ignore_index=True)
                            show_list(
                                db_summary,
                                hide_index=True,
                                use_container_width=True,
                                height=min(38 * (len(db_summary) + 1) + 3, 650)
                            )

                        # 📥 डाउनलोड पैनल (CSV + 2-शीट Excel)
                        _n_reason_stu = 0 if students_df is None else len(students_df)
                        _chips = f'<span class="dl-chip">📑 {len(db_summary) - 1 if len(db_summary) > 1 else len(db_summary)} डिग्री+ब्रांच रो</span>'
                        if students_df is not None:
                            _chips += f'<span class="dl-chip red">👥 Reason वाले छात्र: {_n_reason_stu}</span>'
                        st.markdown(
                            f'<div class="dl-panel-head"><span class="h">📥 समरी डाउनलोड करें</span>{_chips}</div>',
                            unsafe_allow_html=True
                        )
                        st.markdown(
                            '<div class="dl-hint">📄 <b>CSV</b> — सिर्फ़ यह समरी टेबल (Total रो सहित)<br>'
                            '📊 <b>Excel</b> — रंगीन, <b>2 शीट</b>: शीट 1 = समरी, शीट 2 = Reason वाले छात्रों की पूरी लिस्ट</div>',
                            unsafe_allow_html=True
                        )
                        _dl1, _dl2 = st.columns(2)
                        with _dl1:
                            st.download_button(
                                label="📄  CSV डाउनलोड  (सिर्फ़ समरी)",
                                data=db_summary.to_csv(index=False).encode("utf-8-sig"),
                                file_name=f"{deg_info['display']}_Degree_Branch_All_Categories_Summary.csv",
                                mime="text/csv",
                                key=f"db_dl_{deg_info['display']}_all",
                                use_container_width=True
                            )
                        with _dl2:
                            st.download_button(
                                label="📊  Excel डाउनलोड  (2 शीट: समरी + Reason वाले छात्र)",
                                data=generate_summary_excel_bytes(
                                    db_summary,
                                    sheet_name=f"{deg_info['display']}_Summary",
                                    students_df=students_df,
                                    student_flags=student_flags,
                                    students_sheet_name="Reason_Students"
                                ),
                                file_name=f"{deg_info['display']}_Degree_Branch_All_Categories_Summary.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                key=f"db_dl_xlsx_{deg_info['display']}_all",
                                use_container_width=True
                            )

                        # ---------------------------------------------------------------------
                        # 📑 ब्रांच-वाइज विषय शीट: Degree/Branch/Total Admission मर्ज,
                        # नीचे हर रो में Minor / MDC / Voc / PW के अलग-अलग नाम + count
                        # ---------------------------------------------------------------------
                        if _present_cats:
                            st.divider()
                            st.markdown(
                                '<div class="sum-banner"><div class="t">📑 ब्रांच-वाइज विषय शीट — Total Admission + Minor / MDC / Voc / PW के नाम व संख्या</div></div>',
                                unsafe_allow_html=True
                            )
                            st.caption("हर Degree/Branch के लिए Degree, Branch और Total Admission एक बार (मर्ज) दिखते हैं, और उसके नीचे की रो में हर श्रेणी के अलग-अलग विषय अपनी संख्या के साथ आते हैं। जिस श्रेणी में विषय कम हैं वहाँ बाकी सेल खाली रहते हैं। (ऊपर चुना गया डिग्री फ़िल्टर यहाँ भी लागू है)")
                            _bs_cats = [(l_, c_) for (l_, k_, c_) in _present_cats]
                            _bs_labels = [l_ for l_, _c in _bs_cats]
                            _bs_blocks = build_branch_subject_blocks(_db, "Degree (डिग्री)", "Branch (ब्रांच)", _bs_cats)
                            st.markdown(branch_subject_sheet_html(_bs_blocks, _bs_labels), unsafe_allow_html=True)
                            st.download_button(
                                label="📊  Excel डाउनलोड  (ब्रांच-वाइज विषय शीट, merged)",
                                data=generate_branch_subject_sheet_excel_bytes(_bs_blocks, _bs_labels, sheet_name=f"{deg_info['display']}_Branch_Subjects"),
                                file_name=f"{deg_info['display']}_Branch_Subject_Sheet.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                key=f"db_dl_bs_{deg_info['display']}_all",
                                use_container_width=True
                            )

                # -------------------------------------------------------------------------
                # 📋 केवल भाग 2 (छात्रों की विस्तृत लिस्ट) - 1 से शुरू होने वाला सीरियल नंबर फिक्स
                # -------------------------------------------------------------------------
                elif view_option == "📋 भाग 2: छात्रों की विस्तृत लिस्ट (Detailed Student List)":
                    st.markdown(f"### 📋 {deg_info['display']} के सभी छात्रों का विस्तृत डेटा")
                    
                    df_to_show = df_deg_filtered.copy()
                    
                    # 🔍 लाइव सर्च बार फीचर
                    search_query = st.text_input(
                        f"🔍 {deg_info['display']} डेटा में सर्च करें (नाम, रोल नंबर या विषय डालें):", 
                        key=f"search_{deg_info['display']}"
                    )
                    
                    if search_query:
                        mask = df_to_show.astype(str).apply(lambda row: row.str.contains(search_pattern(search_query) or re.escape(search_query), case=False).any(), axis=1)
                        df_to_show = df_to_show[mask]
                
                    # --- 🛠️ सटीक लाइव कॉलम डिटेक्शन ---
                    actual_minor = next((c for c in df_to_show.columns if 'minor' in c.lower()), None)
                    actual_mdc = next((c for c in df_to_show.columns if 'mdc' in c.lower()), None)
                    actual_voc = next((c for c in df_to_show.columns if 'voc' in c.lower() or 'skill' in c.lower()), None)
                    actual_pw = next((c for c in df_to_show.columns if any(k in c.lower() for k in ['pw', 'project', 'ce'])), None)
                    actual_br = next((c for c in df_to_show.columns if any(k in c.lower() for k in ['branch', 'stream', 'subject'])), None)
                
                    # 🔒 डेटाबेस से P3 के नियमों को लोड करना
                    current_deg_rules = {}
                    try:
                        cursor.execute("SELECT rules_json FROM locked_rules WHERE panel_prefix = 'ug_master'")
                        locked_row = cursor.fetchone()
                        if locked_row and locked_row[0]:
                            all_rules = json.loads(locked_row[0])
                            current_deg_rules = all_rules.get(deg_info['display'], {"minor":[], "mdc":[], "voc":[], "pw":[]})
                    except Exception as e:
                        pass
                
                    # --- 📊 लाइव काउंटर मीटर ---
                    blank_count = 0
                    wrong_count = 0
                    
                    targets_for_counting = {
                        actual_minor: 'minor', 
                        actual_mdc: 'mdc', 
                        actual_voc: 'voc', 
                        actual_pw: 'pw'
                    }
                    
                    _ex_prefix = "ug" if _scope == "UG" else ("pg" if _scope == "PG" else None)
                    _ex_list = blank_exempt_mask(df_to_show, _ex_prefix).tolist()   # ⚪ खाली-छूट वाली रो
                    for _pos, (index, row) in enumerate(df_to_show.iterrows()):
                        _row_rules = _rules_for_row(row)
                        for col_name, rule_key in targets_for_counting.items():
                            if col_name and col_name in df_to_show.columns:
                                val = row[col_name]
                                if pd.isna(val) or str(val).strip() == "":
                                    if not _ex_list[_pos]:
                                        blank_count += 1
                                else:
                                    val_clean = str(val).strip().lower().replace(".", "").replace(" ", "")
                                    valid_list = _row_rules.get(rule_key, [])
                                    valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}
                                    if valid_set and (val_clean not in valid_set):
                                        wrong_count += 1
                
                    # स्क्रीन पर लाइव स्टेट्स कार्ड्स दिखाना
                    metric_c1, metric_c2, metric_c3 = st.columns(3)
                    with metric_c1:
                        st.metric(label="👥 कुल छात्र रिकॉर्ड (Total Rows)", value=len(df_to_show))
                    with metric_c2:
                        st.metric(label="🔵 कुल खाली सेल (Missing Data)", value=blank_count)
                    with metric_c3:
                        st.metric(label="🔴 कुल गलत विषय (Rule Mismatch)", value=wrong_count)
                
                    st.caption("🔵 नीला सेल = डेटा गायब है | 🔴 लाल सेल = गलत विषय (Panel 3 में आपके द्वारा चुने गए विषयों के अलावा बाकी सब)")
                
                    # ✨ जादू यहाँ है: टेबल दिखाने से पहले इंडेक्स को 1 से शुरू करने के लिए शिफ्ट करना
                    df_to_show.index = range(1, len(df_to_show) + 1)
                
                    # --- 🎨 लाइव कलर कोडिंग स्टाइलर इंजन ---
                    def full_table_styler(dataframe):
                        s_df = pd.DataFrame('', index=dataframe.index, columns=dataframe.columns)
                        targets = {
                            actual_minor: 'minor', 
                            actual_mdc: 'mdc', 
                            actual_voc: 'voc', 
                            actual_pw: 'pw'
                        }
                        for _pos, (index, row) in enumerate(dataframe.iterrows()):
                            row_has_wrong = False
                            _row_rules = _rules_for_row(row)
                            for col_name, rule_key in targets.items():
                                if col_name and col_name in dataframe.columns:
                                    val = row[col_name]
                                    if pd.isna(val) or str(val).strip() == "":
                                        if not _ex_list[_pos]:
                                            s_df.at[index, col_name] = 'background-color: #d1ecf1; color: #0c5460; font-weight: bold; border: 2px solid #17a2b8;'
                                    else:
                                        val_clean = str(val).strip().lower().replace(".", "").replace(" ", "")
                                        valid_list = _row_rules.get(rule_key, [])
                                        valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}
                                        if valid_set and (val_clean not in valid_set):
                                            s_df.at[index, col_name] = 'background-color: #f8d7da; color: #721c24; font-weight: bold; border: 2px solid #dc3545;'
                                            row_has_wrong = True
                            # 🟡 फिक्स: अगर इस रो में कोई भी सेल (Minor/MDC/Voc/PW) लाल (गलत) है,
                            # तो उसी रो के Branch सेल को पीला (Yellow) कर देना
                            if row_has_wrong and actual_br and actual_br in dataframe.columns:
                                s_df.at[index, actual_br] = 'background-color: #fff3cd; color: #856404; font-weight: bold; border: 2px solid #ffc107;'
                        return s_df
                
                    # full screen view table render
                    show_list(
                        df_to_show.style.apply(full_table_styler, axis=None),
                        height=550,
                        use_container_width=True
                    )

                    # -------------------------------------------------------------------------
                    # 🟡 ब्रांच-वाइज सही/गलत समरी (जिस ब्रांच में कोई गलत छात्र है वो पीली दिखेगी)
                    # -------------------------------------------------------------------------
                    if actual_br and actual_br in df_to_show.columns:
                        st.divider()
                        st.markdown("### 🟡 ब्रांच-वाइज सही / गलत समरी")
                        st.caption("हर ब्रांच के सामने कुल कितने छात्र हैं, उनमें से कितने सही (✅) हैं और कितने गलत (🔴) हैं — जिस ब्रांच में कम-से-कम एक गलत छात्र है, वो रो पीली (Yellow) दिखेगी।")

                        targets_for_branch_summary = {
                            actual_minor: 'minor',
                            actual_mdc: 'mdc',
                            actual_voc: 'voc',
                            actual_pw: 'pw'
                        }

                        def _row_has_wrong_subject(row):
                            _row_rules = _rules_for_row(row)
                            for col_name, rule_key in targets_for_branch_summary.items():
                                if col_name and col_name in df_to_show.columns:
                                    val = row[col_name]
                                    if not (pd.isna(val) or str(val).strip() == ""):
                                        val_clean = str(val).strip().lower().replace(".", "").replace(" ", "")
                                        valid_list = _row_rules.get(rule_key, [])
                                        valid_set = {str(x).strip().lower().replace(".", "").replace(" ", "") for x in valid_list}
                                        if valid_set and (val_clean not in valid_set):
                                            return True
                            return False

                        branch_summary_rows = []
                        for branch_val, group in df_to_show.groupby(df_to_show[actual_br].fillna("(खाली/Blank)").replace("", "(खाली/Blank)")):
                            total_n = len(group)
                            wrong_n = int(group.apply(_row_has_wrong_subject, axis=1).sum())
                            correct_n = total_n - wrong_n
                            branch_summary_rows.append({
                                "Branch (ब्रांच)": branch_val,
                                "कुल छात्र (Total)": total_n,
                                "✅ सही (Correct)": correct_n,
                                "🔴 गलत (Wrong)": wrong_n
                            })

                        branch_summary_df = pd.DataFrame(branch_summary_rows).sort_values(
                            "कुल छात्र (Total)", ascending=False
                        ).reset_index(drop=True)

                        def branch_summary_row_styler(row):
                            if row["🔴 गलत (Wrong)"] > 0:
                                return ['background-color: #fff3cd; color: #856404; font-weight: bold; border: 1px solid #ffc107;'] * len(row)
                            return ['background-color: #d4edda; color: #155724; font-weight: bold; border: 1px solid #28a745;'] * len(row)

                        branch_dyn_height = min(38 * (len(branch_summary_df) + 1) + 3, 1500)
                        show_list(
                            branch_summary_df.style.apply(branch_summary_row_styler, axis=1),
                            hide_index=True,
                            use_container_width=True,
                            height=branch_dyn_height
                        )

                        # -------------------------------------------------------------------------
                        # ✅ Approve किए गए छात्रों का डेटा (Panel 3/4 से जिन्हें Approve किया गया है)
                        # -------------------------------------------------------------------------
                        st.divider()
                        st.markdown("### ✅ Approve किए गए छात्रों का डेटा")
                        st.caption("जिन छात्रों का 'गलत विषय' Nodal / Student / Principal द्वारा Approve किया जा चुका है, वो नीचे दिखेंगे — इन्हें अब गलत नहीं गिना जाएगा।")

                        _dash_key_col = find_student_key_col(df_to_show)
                        _approved_hits = []
                        for _pos, (_idx, _row) in enumerate(df_to_show.iterrows()):
                            _skey = get_student_key(_row, _pos, _dash_key_col)
                            _appr = get_approval(_skey, "pg" if _scope == "PG" else "ug")
                            if _appr:
                                _approved_hits.append((_idx, _appr[0], _appr[1]))

                        if not _approved_hits:
                            st.info("इस डिग्री/ब्रांच में अभी तक कोई भी छात्र Approve नहीं हुआ है।")
                        else:
                            _approved_students_df = df_to_show.loc[[i for i, _, _ in _approved_hits]].copy()
                            _approved_students_df.insert(0, "✅ Approve किया (By)", [a[1] for a in _approved_hits])
                            _approved_students_df.insert(1, "🕒 Approve समय", [a[2] for a in _approved_hits])
                            show_list(_approved_students_df, use_container_width=True, hide_index=True)
                            _dash_orientation = st.radio(
                                "🖨️ प्रिंट ओरिएंटेशन चुनें:",
                                options=["📄 Portrait (सीधा)", "📃 Landscape (आड़ा)"],
                                horizontal=True,
                                key=f"orientation_dash_{deg_info['display']}"
                            )
                            render_print_button(
                                _approved_students_df,
                                title=f"Approved Students List - {deg_info['display']}",
                                key_suffix=f"dash_{deg_info['display']}".replace(" ", "_").replace(".", ""),
                                orientation="landscape" if "Landscape" in _dash_orientation else "portrait"
                            )

        # =====================================================================
        # 📥 मास्टर एक्सेल डाउनलोड (P5 के सबसे नीचे) — ऊपर जितनी भी लिस्ट/डिग्री
        # बनी हैं (UG + PG दोनों), वो सब एक ही Excel फ़ाइल में 7 शीट के रूप में आ जाएँगी।
        # =====================================================================
        st.divider()
        st.markdown("### 📥 मास्टर एक्सेल डाउनलोड करें (7 शीट)")
        st.caption(
            "Sheet 1: Entry Panel (P1) में जो फ़ाइल अपलोड की गई थी, वह जस की तस  |  "
            "Sheet 2-3: UG/PG का पूरा रॉ डेटा (🔵 खाली | 🔴 गलत | 🟢 Approved)  |  "
            "Sheet 4: ब्रांच-वाइज विषय शीट (Total Admission + Minor/MDC/Voc/PW के नाम व संख्या)  |  "
            "Sheet 5: डिग्री+ब्रांच-वाइज समरी (Minor+MDC+Voc+PW सभी एक साथ)  |  "
            "Sheet 6: जिन छात्रों का कोई विषय गलत/खाली है, उनकी पूरी लिस्ट + कारण  |  "
            "Sheet 7: Sheet 6 में से जो पहले ही Approve हो चुके हैं, उनकी लिस्ट।"
        )

        _p5_sheet1_df, _p5_sheet1_name = load_p1_last_upload()
        if _p5_sheet1_df is not None and not _p5_sheet1_df.empty:
            st.caption(f"📎 Sheet 1 में जाएगी: '{_p5_sheet1_name}' ({len(_p5_sheet1_df)} रोज़, Entry Panel की आखिरी अपलोड)")
        else:
            st.caption("📎 Sheet 1 खाली रहेगी — अभी तक Entry Panel (P1) में कोई फ़ाइल अपलोड नहीं हुई है।")

        _p5_ug_key_col = find_student_key_col(df_ug_all) if (df_ug_all is not None and not df_ug_all.empty) else None
        _p5_pg_key_col = find_student_key_col(df_pg_all) if (df_pg_all is not None and not df_pg_all.empty) else None
        _p5_ug_approved_keys = {a[0] for a in get_all_approvals("ug")}
        _p5_pg_approved_keys = {a[0] for a in get_all_approvals("pg")}

        _p5_master_sheets = []
        if df_ug_all is not None and not df_ug_all.empty:
            _p5_master_sheets.append({
                "df": df_ug_all, "sheet_name": "UG_Master_List",
                "deg_col": deg_col, "br_col": br_col, "minor_col": minor_col, "mdc_col": mdc_col,
                "voc_col": voc_col, "pw_col": pw_col, "master_rules": ug_master_rules,
                "approved_keys": _p5_ug_approved_keys, "key_col": _p5_ug_key_col, "prefix": "ug"
            })
        if df_pg_all is not None and not df_pg_all.empty:
            _p5_master_sheets.append({
                "df": df_pg_all, "sheet_name": "PG_Master_List",
                "deg_col": deg_col, "br_col": br_col, "minor_col": minor_col, "mdc_col": mdc_col,
                "voc_col": voc_col, "pw_col": pw_col, "master_rules": None,
                "approved_keys": _p5_pg_approved_keys, "key_col": _p5_pg_key_col, "prefix": "pg"
            })

        # ---------------------------------------------------------------------
        # 🧮 UG और PG — दोनों के लिए ब्रांच-वाइज विषय ब्लॉक्स, डिग्री+ब्रांच समरी,
        # Reason वाले छात्रों की लिस्ट और उनमें से Approve हो चुके छात्रों की लिस्ट निकालना
        # (यह वही logic है जो ऊपर 'भाग 1' में UG/PG टैब पर दिखता है, बस यहाँ पूरे स्कोप के लिए)
        # ---------------------------------------------------------------------
        def _p5_build_scope_summary(df_scope, scope_rules, prefix):
            if df_scope is None or df_scope.empty:
                return [], pd.DataFrame(), pd.DataFrame(), {}, pd.DataFrame()

            _sdb = df_scope.copy()
            _skip_kw2 = ['minor', 'mdc', 'voc', 'skill', 'pw', 'project']
            _sdc = deg_col if (deg_col and deg_col in _sdb.columns) else next(
                (c for c in _sdb.columns if any(k in str(c).lower() for k in ['deg', 'course', 'class'])), None)
            _sbc = br_col if (br_col and br_col in _sdb.columns and br_col != _sdc) else None
            if _sbc is None:
                _sbc = next((c for c in _sdb.columns if c != _sdc and any(k in str(c).lower() for k in ['branch', 'stream'])), None)
            if _sbc is None:
                _sbc = next((c for c in _sdb.columns if c != _sdc and 'subject' in str(c).lower()
                            and not any(k in str(c).lower() for k in _skip_kw2)), None)

            def _sclean_key(series):
                s_ = series.astype(str).str.strip()
                return s_.mask(series.isna() | (s_ == "") | (s_.str.lower() == "nan"), "(खाली/Blank)")

            _sdb["Degree (डिग्री)"] = _sclean_key(_sdb[_sdc]) if _sdc else "—"
            _sdb["Branch (ब्रांच)"] = _sclean_key(_sdb[_sbc]) if _sbc else "—"

            _all_cats2 = [("Minor", "minor", minor_col), ("MDC", "mdc", mdc_col), ("Voc", "voc", voc_col), ("PW", "pw", pw_col)]
            _present_cats2 = [(l_, k_, c_) for (l_, k_, c_) in _all_cats2 if c_ and c_ in _sdb.columns]

            _blocks2 = build_branch_subject_blocks(_sdb, "Degree (डिग्री)", "Branch (ब्रांच)", [(l_, c_) for l_, k_, c_ in _present_cats2])

            if not _present_cats2:
                _summary2 = _sdb.groupby(["Degree (डिग्री)", "Branch (ब्रांच)"]).size().reset_index(name="कुल छात्र (Total)")
                _summary2 = _summary2.sort_values(["Degree (डिग्री)", "कुल छात्र (Total)"], ascending=[True, False]).reset_index(drop=True)
                _summary2 = pd.concat([_summary2, pd.DataFrame([{
                    "Degree (डिग्री)": "कुल योग (GRAND TOTAL)", "Branch (ब्रांच)": "",
                    "कुल छात्र (Total)": int(_summary2["कुल छात्र (Total)"].sum())}])], ignore_index=True)
                return _blocks2, _summary2, pd.DataFrame(), {}, pd.DataFrame()

            if scope_rules is not None and len(_sdb):
                _sdb["_rd"] = _sdb.apply(_row_degree_name, axis=1)
            else:
                _sdb["_rd"] = None

            _ex_pairs2 = get_blank_exempt_pairs(prefix)
            _ex_s2 = pd.Series([(d_, b_) in _ex_pairs2 for d_, b_ in zip(_sdb["Degree (डिग्री)"], _sdb["Branch (ब्रांच)"])], index=_sdb.index)

            for _lbl, _rk, _cn in _present_cats2:
                _empty_s2 = _sdb[_cn].isna() | (_sdb[_cn].astype(str).str.strip() == "")
                _blank_s2 = _empty_s2 & ~_ex_s2
                _norm_s2 = _sdb[_cn].astype(str).map(_norm_txt)
                _wrong_s2 = pd.Series(False, index=_sdb.index)
                if scope_rules is not None:
                    for _rd_name in _sdb["_rd"].dropna().unique():
                        _allowed2 = {_norm_txt(x) for x in ((scope_rules.get(_rd_name) or {}).get(_rk, []))}
                        if _allowed2:
                            _wrong_s2 = _wrong_s2 | ((_sdb["_rd"] == _rd_name) & ~_empty_s2 & ~_norm_s2.isin(_allowed2))
                _sdb[f"_w_{_rk}"] = _wrong_s2
                _sdb[f"_b_{_rk}"] = _blank_s2

            _first_rk2 = _present_cats2[0][1]
            _agg2 = {"_total": (f"_w_{_first_rk2}", "size")}
            for _lbl, _rk, _cn in _present_cats2:
                _agg2[f"_w_{_rk}"] = (f"_w_{_rk}", "sum")
                _agg2[f"_b_{_rk}"] = (f"_b_{_rk}", "sum")
            _grp2 = _sdb.groupby(["Degree (डिग्री)", "Branch (ब्रांच)"]).agg(**_agg2).reset_index()

            def _reason_for_group2(g):
                lines = []
                for _lbl, _rk, _cn in _present_cats2:
                    parts = []
                    w = g[g[f"_w_{_rk}"]]
                    if len(w):
                        for _rd_name, _wg in w.groupby("_rd"):
                            _vc = _wg[_cn].astype(str).str.strip().value_counts()
                            _subj = ", ".join(f"{k} ({v})" for k, v in _vc.items())
                            parts.append(f"🔴 {len(_wg)} छात्रों का विषय {_rd_name or 'इस डिग्री'} के मास्टर नियम में मान्य नहीं है → {_subj}")
                    _bn = int(g[f"_b_{_rk}"].sum())
                    if _bn:
                        parts.append(f"🔵 {_bn} छात्रों का खाली है (डेटा नहीं भरा गया)")
                    if parts:
                        lines.append(f"{_lbl}: " + " ; ".join(parts))
                return "  ||  ".join(lines)

            _reasons2 = {}
            for (_d_k, _b_k), _g in _sdb.groupby(["Degree (डिग्री)", "Branch (ब्रांच)"]):
                _reasons2[(_d_k, _b_k)] = _reason_for_group2(_g)

            _summary2 = _grp2[["Degree (डिग्री)", "Branch (ब्रांच)"]].copy()
            _summary2["कुल छात्र (Total)"] = _grp2["_total"].astype(int)
            for _lbl, _rk, _cn in _present_cats2:
                _w_col2 = _grp2[f"_w_{_rk}"].astype(int)
                _b_col2 = _grp2[f"_b_{_rk}"].astype(int)
                _summary2[f"{_lbl} ✅ सही"] = _summary2["कुल छात्र (Total)"] - _w_col2 - _b_col2
                _summary2[f"{_lbl} 🔴 गलत"] = _w_col2
                _summary2[f"{_lbl} 🔵 खाली"] = _b_col2
            _summary2["📝 कारण (Reason)"] = [
                _reasons2.get((_d_k, _b_k), "")
                for _d_k, _b_k in zip(_grp2["Degree (डिग्री)"], _grp2["Branch (ब्रांच)"])
            ]
            _summary2 = _summary2.sort_values(["Degree (डिग्री)", "कुल छात्र (Total)"], ascending=[True, False]).reset_index(drop=True)
            _tot2 = {c_: "" for c_ in _summary2.columns}
            _tot2["Degree (डिग्री)"] = "कुल योग (GRAND TOTAL)"
            _tot2["Branch (ब्रांच)"] = ""
            for c_ in _summary2.columns:
                if c_ not in ("Degree (डिग्री)", "Branch (ब्रांच)", "📝 कारण (Reason)"):
                    _tot2[c_] = int(_summary2[c_].sum())
            _summary2 = pd.concat([_summary2, pd.DataFrame([_tot2])], ignore_index=True)

            _any_flag2 = pd.Series(False, index=_sdb.index)
            for _lbl, _rk, _cn in _present_cats2:
                _any_flag2 = _any_flag2 | _sdb[f"_w_{_rk}"] | _sdb[f"_b_{_rk}"]
            _stu2 = _sdb[_any_flag2].sort_values(["Degree (डिग्री)", "Branch (ब्रांच)"], kind="stable")
            _orig_cols2 = [c for c in df_scope.columns if c in _stu2.columns]

            def _stu_reason2(r):
                out_ = []
                for _lbl, _rk, _cn in _present_cats2:
                    if r[f"_w_{_rk}"]:
                        _rd_ = r["_rd"] if r["_rd"] else "इस डिग्री"
                        out_.append(f"🔴 {_lbl}: '{str(r[_cn]).strip()}' — {_rd_} के मास्टर नियम में मान्य नहीं")
                    elif r[f"_b_{_rk}"]:
                        out_.append(f"🔵 {_lbl}: खाली (डेटा नहीं भरा गया)")
                return "\n".join(out_)

            _students_df2 = _stu2[_orig_cols2].copy().reset_index(drop=True)
            _students_df2.insert(0, "क्र.सं.", range(1, len(_students_df2) + 1))
            _reason_texts2 = [_stu_reason2(r_) for _, r_ in _stu2.iterrows()]
            _students_df2["📝 कारण (Reason)"] = _reason_texts2
            _student_flags2 = {}
            for _lbl, _rk, _cn in _present_cats2:
                _student_flags2[_cn] = [
                    "w" if w_ else ("b" if b_ else "")
                    for w_, b_ in zip(_stu2[f"_w_{_rk}"].tolist(), _stu2[f"_b_{_rk}"].tolist())
                ]

            # 🟢 Sheet 6 के लिए: इनमें से जो पहले ही Approve किए जा चुके हैं
            _dash_key_col2 = find_student_key_col(_sdb)
            _approved_hits2 = []
            for _pos, (_idx, _row) in enumerate(_stu2.iterrows()):
                _skey2 = get_student_key(_row, _pos, _dash_key_col2)
                _appr2 = get_approval(_skey2, prefix)
                if _appr2:
                    _approved_hits2.append((_idx, _appr2[0], _appr2[1]))

            if _approved_hits2:
                _hit_idx2 = [i for i, _, _ in _approved_hits2]
                _approved_df2 = _stu2.loc[_hit_idx2][_orig_cols2].copy().reset_index(drop=True)
                _approved_df2.insert(0, "✅ Approve किया (By)", [a[1] for a in _approved_hits2])
                _approved_df2.insert(1, "🕒 Approve समय", [a[2] for a in _approved_hits2])
                _approved_df2["📝 कारण (जो गलत/खाली था)"] = [_stu_reason2(r_) for _, r_ in _stu2.loc[_hit_idx2].iterrows()]
            else:
                _approved_df2 = pd.DataFrame()

            return _blocks2, _summary2, _students_df2, _student_flags2, _approved_df2

        _p5_ug_blocks, _p5_ug_summary, _p5_ug_students, _p5_ug_flags, _p5_ug_approved = _p5_build_scope_summary(df_ug_all, ug_master_rules, "ug")
        _p5_pg_blocks, _p5_pg_summary, _p5_pg_students, _p5_pg_flags, _p5_pg_approved = _p5_build_scope_summary(df_pg_all, None, "pg")
        _p5_cat_labels = [l_ for l_, k_, c_ in [("Minor", "minor", minor_col), ("MDC", "mdc", mdc_col), ("Voc", "voc", voc_col), ("PW", "pw", pw_col)] if c_]

        if _p5_master_sheets or _p5_ug_blocks or _p5_pg_blocks:
            _p5_master_excel_bytes = generate_p5_master_full_excel(
                _p5_master_sheets, _p5_cat_labels,
                _p5_ug_blocks, _p5_pg_blocks,
                _p5_ug_summary, _p5_pg_summary,
                _p5_ug_students, _p5_ug_flags, _p5_ug_approved,
                _p5_pg_students, _p5_pg_flags, _p5_pg_approved,
                sheet1_df=_p5_sheet1_df, sheet1_name=_p5_sheet1_name
            )
            st.download_button(
                label="📥 मास्टर एक्सेल डाउनलोड करें (7 शीट: अपलोड फ़ाइल, UG+PG लिस्ट, ब्रांच-वाइज विषय, समरी, Reason, Approved)",
                data=_p5_master_excel_bytes,
                file_name="P5_Master_Dashboard_Data.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="p5_master_excel_download_btn",
                use_container_width=True
            )
        else:
            st.info("मास्टर एक्सेल के लिए फिलहाल कोई डेटा उपलब्ध नहीं है।")
else:
    if admin_section_toggle("backup", "📥 डेटाबेस बैकअप डाउनलोड करें", "🔵 नीला सेल = डेटा गायब है | 🔴 लाल सेल = गलत विषय (मास्टर गाइडलाइन से मिसमैच) | 🟢 हरा सेल = Approved (मान्य किया गया)"):
        df_ug_download = load_permanent_data("UG")
        df_pg_download = load_permanent_data("PG")

        # 🔒 UG मास्टर रूल्स लोड करना ताकि Admin की रंगीन डाउनलोड भी बाकी पैनल्स जैसी सही हो
        _admin_ug_rules = {}
        try:
            cursor.execute("SELECT rules_json FROM locked_rules WHERE panel_prefix = 'ug_master'")
            _locked_row = cursor.fetchone()
            if _locked_row and _locked_row[0]:
                _admin_ug_rules = json.loads(_locked_row[0])
        except Exception:
            pass

        def _detect_cols(df):
            deg_c = next((c for c in df.columns if any(k in c.lower() for k in ['deg', 'course', 'class'])), df.columns[0] if len(df.columns) else None)
            br_c = next((c for c in df.columns if any(k in c.lower() for k in ['branch', 'stream', 'subject'])), None)
            min_c = next((c for c in df.columns if 'minor' in c.lower()), None)
            mdc_c = next((c for c in df.columns if 'mdc' in c.lower()), None)
            voc_c = next((c for c in df.columns if 'voc' in c.lower() or 'skill' in c.lower()), None)
            pw_c = next((c for c in df.columns if any(k in c.lower() for k in ['pw', 'project', 'ce'])), None)
            return deg_c, br_c, min_c, mdc_c, voc_c, pw_c

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### 🎓 UG डेटा बैकअप")
            if df_ug_download is not None and not df_ug_download.empty:
                st.download_button(
                    label="📥 UG डेटा CSV डाउनलोड करें (सादा)", 
                    data=df_ug_download.to_csv(index=False).encode('utf-8'), 
                    file_name="Approved_UG_Data_Backup.csv", 
                    mime="text/csv",
                    key="admin_ug_csv_dl"
                )
                deg_c, br_c, min_c, mdc_c, voc_c, pw_c = _detect_cols(df_ug_download)
                _ug_key_col = find_student_key_col(df_ug_download)
                _ug_approved_keys = {a[0] for a in get_all_approvals("ug")}
                ug_colored = generate_colored_excel_bytes(
                    df_ug_download, deg_c, br_c, min_c, mdc_c, voc_c, pw_c,
                    master_rules=_admin_ug_rules, sheet_name="UG_Backup",
                    approved_keys=_ug_approved_keys, key_col=_ug_key_col, prefix="ug"
                )
                st.download_button(
                    label="📥 रंगीन (🔴/🔵) UG डेटा एक्सेल डाउनलोड करें",
                    data=ug_colored,
                    file_name="Approved_UG_Colored_Backup.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="admin_ug_colored_dl"
                )
            else: 
                st.info("UG डेटाबेस खाली है।")
            
        with c2:
            st.markdown("#### 📜 PG डेटा बैकअप")
            if df_pg_download is not None and not df_pg_download.empty:
                st.download_button(
                    label="📥 PG डेटा CSV डाउनलोड करें (सादा)", 
                    data=df_pg_download.to_csv(index=False).encode('utf-8'), 
                    file_name="Approved_PG_Data_Backup.csv", 
                    mime="text/csv",
                    key="admin_pg_csv_dl"
                )
                deg_c, br_c, min_c, mdc_c, voc_c, pw_c = _detect_cols(df_pg_download)
                _pg_key_col = find_student_key_col(df_pg_download)
                _pg_approved_keys = {a[0] for a in get_all_approvals("pg")}
                pg_colored = generate_colored_excel_bytes(
                    df_pg_download, deg_c, br_c, min_c, mdc_c, voc_c, pw_c,
                    master_rules=None, sheet_name="PG_Backup",
                    approved_keys=_pg_approved_keys, key_col=_pg_key_col, prefix="pg"
                )
                st.download_button(
                    label="📥 रंगीन (🔵) PG डेटा एक्सेल डाउनलोड करें",
                    data=pg_colored,
                    file_name="Approved_PG_Colored_Backup.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="admin_pg_colored_dl",
                    help="PG के लिए फिलहाल कोई मास्टर सब्जेक्ट नियम सेट नहीं है, इसलिए सिर्फ खाली सेल नीले दिखेंगे।"
                )
            else: 
                st.info("PG डेटाबेस खाली है।")

    st.divider()
