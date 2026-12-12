from flask import Flask, render_template_string, request
import pandas as pd
import os
import traceback
from datetime import datetime

try:
    from groq import Groq
    from dotenv import load_dotenv
    load_dotenv()
    _groq_key = os.getenv("GROQ_API_KEY")
    client = Groq(api_key=_groq_key) if _groq_key else None
except Exception:
    client = None

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── Medical standards (Dr. Merhi, June 21) ──
SLEEP_RED_HIGH = 11.0
SLEEP_RED_LOW = 4.0
SLEEP_RECOMMENDED_MIN = 7.0
NIGHT_GREEN_MAX = 30
NIGHT_YELLOW_MAX = 150


def col_mean(frame, name, default=0.0):
    """Safely average a column that may not exist."""
    try:
        if name in frame.columns and len(frame) > 0:
            v = frame[name].mean()
            return float(v) if pd.notna(v) else default
    except Exception:
        pass
    return default


def sleep_color(hours):
    if hours > SLEEP_RED_HIGH or hours < SLEEP_RED_LOW:
        return "red", "Outside standard"
    if hours < SLEEP_RECOMMENDED_MIN:
        return "yellow", "Below recommended"
    return "green", "Within standard"


def night_color(minutes):
    if minutes > NIGHT_YELLOW_MAX:
        return "red", "Elevated"
    if minutes > NIGHT_GREEN_MAX:
        return "yellow", "Above typical"
    return "green", "Within standard"


def circadian_color(current, baseline):
    drop = baseline - current
    pct = abs(current - baseline) / baseline * 100 if baseline else 0
    if drop > 2:
        return "red", "Significant disruption"
    if drop > 1 or pct > 50:
        return "yellow", "Change detected"
    return "green", "Stable"


def movement_color(pct_change):
    if abs(pct_change) > 50:
        return "yellow", "Change detected"
    return "green", "Within standard"


# ── LANDING PAGE (loads instantly, even on cold start) ──
LANDING = """
<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr — Clinical Decision Support</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'DM Sans',sans-serif;background:#0d1a14;color:#e8f0eb;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:2rem;}
.wrap{max-width:640px;text-align:center;}
.brand{font-size:52px;font-weight:700;color:#1D9E75;letter-spacing:.08em;margin-bottom:8px;}
.tag{font-size:17px;color:#9ab5a8;margin-bottom:28px;font-weight:500;}
.desc{font-size:15px;color:#c3d4cb;line-height:1.7;margin-bottom:14px;}
.pills{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:26px 0;}
.pill{background:rgba(29,158,117,.12);border:1px solid rgba(29,158,117,.35);border-radius:100px;padding:6px 15px;font-size:12px;color:#1D9E75;font-weight:600;}
.cta{display:inline-block;background:#0F6E56;color:#fff;text-decoration:none;padding:15px 40px;border-radius:12px;font-size:17px;font-weight:700;margin-top:18px;box-shadow:0 6px 24px rgba(15,110,86,.4);transition:transform .15s;}
.cta:hover{transform:translateY(-2px);background:#1D9E75;}
.note{font-size:12px;color:#6d8578;margin-top:28px;font-style:italic;line-height:1.6;}
.val{font-size:13px;color:#9ab5a8;margin-top:22px;}
.val strong{color:#e8f0eb;}
</style></head>
<body>
<div class="wrap">
  <div class="brand">OHR</div>
  <div class="tag">Passive Behavioral Monitoring for Psychiatry</div>
  <div class="desc">
    Psychiatrists see patients with bipolar disorder for about an hour every few weeks,
    with little visibility into the time in between. Ohr builds each patient's individual
    baseline from existing phone and wearable data, tracks clinically relevant signals,
    and delivers a one-page Pre-Session Behavioral Summary before each appointment.
  </div>
  <div class="pills">
    <span class="pill">Individual baseline</span>
    <span class="pill">Zero patient effort</span>
    <span class="pill">Collateral tool</span>
    <span class="pill">AI-generated summary</span>
  </div>
  <a href="/demo" class="cta">Launch Clinical Demo →</a>
  <div class="val">
    Validated through discovery with <strong>five psychiatrists</strong> across
    Rutgers, Texas A&amp;M, and UTHealth Houston.
  </div>
  <div class="note">
    Research prototype. Clinical decision-support only — not a diagnostic tool.
    Demo runs on synthetic data and a de-identified real-data proof of concept.
  </div>
</div>
</body></html>
"""

ERROR_PAGE = """
<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'DM Sans',sans-serif;background:#0d1a14;color:#e8f0eb;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:2rem;text-align:center;}
.brand{font-size:40px;font-weight:700;color:#1D9E75;letter-spacing:.08em;margin-bottom:12px;}
.msg{font-size:15px;color:#9ab5a8;line-height:1.7;max-width:460px;margin-bottom:22px;}
.cta{display:inline-block;background:#0F6E56;color:#fff;text-decoration:none;padding:12px 30px;border-radius:10px;font-weight:700;}
</style></head>
<body><div>
<div class="brand">OHR</div>
<div class="msg">This demo is just waking up or hit a snag. Give it a moment and try again.</div>
<a href="/demo" class="cta">Reload Demo</a>
</div></body></html>
"""

DEMO = """
<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr — Pre-Session Summary</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'DM Sans',sans-serif;background:#f4f3ee;color:#2c2c2a;padding:2rem;}
body.dark{background:#1a1a18;color:#e8e6e0;}
.container{max-width:740px;margin:0 auto;}
.controls{position:fixed;top:16px;right:20px;display:flex;gap:8px;z-index:100;}
.btn-ctl{background:#fff;border:2px solid #0F6E56;border-radius:20px;padding:7px 14px;cursor:pointer;font-size:12px;font-weight:700;color:#0F6E56;}
body.dark .btn-ctl{background:#242421;border-color:#1D9E75;color:#1D9E75;}
.font-ctl{display:flex;gap:4px;background:#fff;border:2px solid #0F6E56;border-radius:20px;padding:5px 10px;}
body.dark .font-ctl{background:#242421;border-color:#1D9E75;}
.fbtn{background:none;border:none;cursor:pointer;color:#0F6E56;font-weight:700;padding:2px 6px;border-radius:6px;}
body.dark .fbtn{color:#1D9E75;}
.fbtn.active{background:#0F6E56;color:#fff;}
.header{display:flex;justify-content:space-between;padding-bottom:14px;border-bottom:2px solid #0F6E56;margin:48px 0 16px;}
.tag{font-size:11px;font-weight:700;color:#0F6E56;text-transform:uppercase;letter-spacing:.1em;}
.pname{font-size:22px;font-weight:700;}
.pmeta{font-size:12px;color:#888780;margin-top:3px;}
.appt{text-align:right;}
.plain{background:#fff;border-left:5px solid #0F6E56;border-radius:0 12px 12px 0;padding:16px 20px;margin-bottom:16px;font-size:17px;font-weight:600;line-height:1.6;box-shadow:0 3px 10px rgba(0,0,0,.07);}
body.dark .plain{background:#242421;}
.plain.red{border-left-color:#C0392B;}.plain.yellow{border-left-color:#BA7517;}.plain.green{border-left-color:#0F6E56;}
.real-banner{background:rgba(29,158,117,.1);border:1.5px solid #1D9E75;border-radius:10px;padding:10px 16px;margin-bottom:14px;font-size:12px;color:#0F6E56;}
.section{font-size:11px;font-weight:700;color:#888780;text-transform:uppercase;letter-spacing:.08em;margin-bottom:10px;}
.cards{display:flex;flex-direction:column;gap:12px;margin-bottom:16px;}
.card{background:#fff;border-radius:14px;padding:18px 20px;box-shadow:0 4px 14px rgba(0,0,0,.09);border:1px solid #e8e6e0;border-left:5px solid #ccc;}
body.dark .card{background:#242421;border-color:#333331;}
.card.green{border-left-color:#0F6E56;}.card.yellow{border-left-color:#BA7517;}.card.red{border-left-color:#C0392B;}
.ctop{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;}
.cname{font-size:14px;font-weight:700;}
.badge{font-size:10px;padding:3px 10px;border-radius:10px;font-weight:700;}
.badge.green{background:#e8f8f0;color:#0F6E56;border:1.5px solid #0F6E56;}
.badge.yellow{background:#fef3e2;color:#854F0B;border:1.5px solid #BA7517;}
.badge.red{background:#fde8e8;color:#C0392B;border:1.5px solid #C0392B;}
body.dark .badge.green{background:#0d2218;}body.dark .badge.yellow{background:#2a1f0e;}body.dark .badge.red{background:#3a1a1a;}
.cval{font-size:28px;font-weight:700;}
.cval.green{color:#0F6E56;}.cval.yellow{color:#BA7517;}.cval.red{color:#C0392B;}
.cbase{font-size:12px;color:#888780;margin-top:4px;}
.med-card{background:#fff;border-radius:14px;padding:18px 20px;box-shadow:0 4px 14px rgba(0,0,0,.09);border:1px solid #e8e6e0;margin-bottom:16px;}
body.dark .med-card{background:#242421;border-color:#333331;}
.med-title{font-size:14px;font-weight:700;margin-bottom:10px;}
.med-stat{font-size:24px;font-weight:700;color:#0F6E56;margin-bottom:6px;}
.med-sub{font-size:12px;color:#888780;line-height:1.5;}
.timeline{display:flex;gap:3px;margin:12px 0;flex-wrap:wrap;}
.tday{width:20px;height:20px;border-radius:4px;font-size:9px;display:flex;align-items:center;justify-content:center;font-weight:700;}
.tday.taken{background:#0F6E56;color:#fff;}.tday.missed{background:#C0392B;color:#fff;}
.summary{background:#fff;border-radius:14px;padding:18px 20px;margin-bottom:16px;box-shadow:0 4px 14px rgba(0,0,0,.09);border:1px solid #e8e6e0;font-size:14px;line-height:1.8;white-space:pre-wrap;}
body.dark .summary{background:#242421;border-color:#333331;color:#c8c6c0;}
.footer{display:flex;justify-content:space-between;padding-top:14px;border-top:1.5px solid #e8e6e0;font-size:9px;color:#888780;gap:12px;}
.form-wrap{margin-top:56px;}
.brand{font-size:36px;font-weight:700;color:#0F6E56;letter-spacing:.06em;text-align:center;}
.tagline{font-size:15px;color:#888780;text-align:center;margin-top:6px;margin-bottom:28px;}
.form-sec{background:#fff;border-radius:16px;padding:28px;box-shadow:0 4px 16px rgba(0,0,0,.09);}
body.dark .form-sec{background:#242421;}
label{font-size:12px;color:#888780;display:block;margin-bottom:7px;text-transform:uppercase;font-weight:700;}
select,input[type=text]{width:100%;background:#f4f3ee;border:1.5px solid #d3d1c7;border-radius:10px;padding:12px 16px;font-size:15px;margin-bottom:16px;}
body.dark select,body.dark input{background:#1a1a18;border-color:#444;color:#e8e6e0;}
.btn{background:#0F6E56;color:#fff;border:none;border-radius:10px;padding:14px 24px;font-size:16px;font-weight:700;cursor:pointer;width:100%;}
.back{display:block;text-align:center;margin-top:18px;color:#0F6E56;font-weight:700;text-decoration:none;}
.home{display:inline-block;margin-top:40px;color:#888780;font-size:12px;text-decoration:none;}
</style></head>
<body id="body">
<div class="controls">
  <div class="font-ctl">
    <button class="fbtn" onclick="setFont('sm')" style="font-size:11px">A</button>
    <button class="fbtn active" onclick="setFont('md')" style="font-size:14px">A</button>
    <button class="fbtn" onclick="setFont('lg')" style="font-size:18px">A</button>
  </div>
  <button class="btn-ctl" onclick="tog()"><span id="ticon">🌙</span> <span id="tlbl">Dark</span></button>
</div>
<div class="container">
{% if not summary %}
<div class="form-wrap">
  <div class="brand">OHR</div>
  <div class="tagline">Pre-Session Behavioral Summary</div>
  <div class="form-sec">
    <form method="POST" action="/demo">
      <label>Patient File</label>
      <select name="patient_file">
        <option value="ohr_synthetic_patient_001.csv">Patient 001 — Manic (Synthetic)</option>
        <option value="ohr_synthetic_patient_002_depressive.csv">Patient 002 — Depressive (Synthetic)</option>
        <option value="ohr_real_patient_laura.csv">Patient 003 — Real Apple Watch Data</option>
      </select>
      <label>Patient</label>
      <input type="text" name="patient_id" value="James R. — #OHR-0042">
      <label>Clinician</label>
      <input type="text" name="clinician" value="Dr. N. Hussain · Rutgers Psychiatry">
      <label>Appointment</label>
      <input type="text" name="appt_date" value="Dec 15, 2026 · 11:00 AM">
      <button type="submit" class="btn">Generate Summary</button>
    </form>
  </div>
  <div style="text-align:center"><a href="/" class="home">← Back to overview</a></div>
</div>
{% endif %}
{% if summary %}
<div class="header">
  <div>
    <div class="tag">Pre-Session Behavioral Summary</div>
    <div class="pname">{{ patient_id }}</div>
    <div class="pmeta">Bipolar I · Outpatient · 21-day monitoring period</div>
  </div>
  <div class="appt">
    <div class="tag">Appointment</div>
    <div style="font-size:14px;font-weight:700">{{ appt_date }}</div>
    <div class="pmeta">{{ clinician }}</div>
  </div>
</div>
{% if real_data %}
<div class="real-banner">🔬 <strong>Real passive data</strong> — Apple Watch via Apple Health. Not synthetic.</div>
{% endif %}
<div class="plain {{ overall_color }}">{{ plain_english }}</div>
<div class="section">Behavioral Signals — 14 Days vs Individual Baseline</div>
<div class="cards">
  <div class="card {{ sleep_c }}">
    <div class="ctop"><span class="cname">Average Sleep Time</span><span class="badge {{ sleep_c }}">{{ sleep_lbl }}</span></div>
    <div class="cval {{ sleep_c }}">{{ sleep_avg }} hrs</div>
    <div class="cbase">{{ sleep_pattern_txt }} · Baseline {{ baseline_sleep }} hrs · {{ sleep_pct }}%</div>
  </div>
  <div class="card {{ circ_c }}">
    <div class="ctop"><span class="cname">Circadian Rhythm</span><span class="badge {{ circ_c }}">{{ circ_lbl }}</span></div>
    <div class="cval {{ circ_c }}">{{ circ_avg }} / 4</div>
    <div class="cbase">Baseline {{ baseline_circ }} / 4 · {{ circ_change }} point change</div>
  </div>
  <div class="card {{ night_c }}">
    <div class="ctop"><span class="cname">Late Night Usage</span><span class="badge {{ night_c }}">{{ night_lbl }}</span></div>
    <div class="cval {{ night_c }}">{{ night_avg }} min</div>
    <div class="cbase">12am–4am · Baseline {{ baseline_night }} min · {{ night_pct }}%</div>
  </div>
  <div class="card {{ move_c }}">
    <div class="ctop"><span class="cname">24-Hour Movement</span><span class="badge {{ move_c }}">{{ move_lbl }}</span></div>
    <div class="cval {{ move_c }}">{{ steps_avg }} steps</div>
    <div class="cbase">Baseline {{ baseline_steps }} steps · {{ steps_pct }}%</div>
  </div>
</div>
{% if med_total > 0 %}
<div class="section">Medication Adherence</div>
<div class="med-card">
  <div class="med-title">Medication Adherence — Behavioral Inference</div>
  <div class="med-stat">{{ med_taken }} / {{ med_total }} days</div>
  <div class="timeline">
    {% for d in med_timeline %}<div class="tday {{ d.status }}" title="Day {{ d.day }}">{{ d.day }}</div>{% endfor %}
  </div>
  <div class="med-sub">{{ med_note }}</div>
</div>
{% endif %}
<div class="section">AI-Generated Collateral Summary</div>
<div class="summary">{{ summary }}</div>
<div class="footer">
  <div><strong style="color:#0F6E56">OHR</strong><br>Collateral tool only. Not diagnostic. Signals relative to individual baseline.</div>
  <div style="text-align:right">Generated {{ generated_time }}<br>Discovery with five psychiatrists · Rutgers · Texas A&amp;M · UTHealth</div>
</div>
<a href="/demo" class="back">← Generate another summary</a>
{% endif %}
</div>
<script>
function tog(){const b=document.getElementById('body');b.classList.toggle('dark');
document.getElementById('tlbl').textContent=b.classList.contains('dark')?'Light':'Dark';
document.getElementById('ticon').textContent=b.classList.contains('dark')?'☀️':'🌙';}
function setFont(s){const sc={sm:0.85,md:1.0,lg:1.2}[s];
document.querySelectorAll('.plain,.cname,.cval,.cbase,.badge,.med-title,.med-stat,.med-sub,.summary,.pname,.pmeta,.section').forEach(e=>{
const b=parseFloat(e.dataset.base||getComputedStyle(e).fontSize);if(!e.dataset.base)e.dataset.base=b;e.style.fontSize=(b*sc)+'px';});
document.querySelectorAll('.fbtn').forEach(b=>b.classList.remove('active'));event.target.classList.add('active');}
</script>
</body></html>
"""


@app.route("/")
def landing():
    return render_template_string(LANDING)


@app.route("/health")
def health():
    return "ok", 200


@app.route("/demo", methods=["GET", "POST"])
def demo():
    if request.method == "GET":
        return render_template_string(DEMO, summary=None, real_data=False)

    try:
        patient_file = request.form.get("patient_file", "ohr_synthetic_patient_001.csv")
        patient_id = request.form.get("patient_id", "Patient")
        clinician = request.form.get("clinician", "")
        appt_date = request.form.get("appt_date", "")

        path = os.path.join(BASE_DIR, patient_file)
        if not os.path.exists(path):
            return render_template_string(ERROR_PAGE), 200
        df = pd.read_csv(path)
        real_data = patient_file == "ohr_real_patient_laura.csv"

        if "day" in df.columns:
            baseline = df[df["day"] <= 7]
            recent = df[df["day"] > 7]
        else:
            half = max(1, len(df) // 2)
            baseline, recent = df.iloc[:half], df.iloc[half:]

        # Sleep
        b_sleep = col_mean(baseline, "sleep_hours", 7.0)
        r_sleep = col_mean(recent, "sleep_hours", 7.0)
        sleep_pct = round(((r_sleep - b_sleep) / max(b_sleep, 0.1)) * 100)
        sleep_c, sleep_lbl = sleep_color(r_sleep)
        if "longest_sleep_block" in df.columns:
            longest = col_mean(recent, "longest_sleep_block", r_sleep)
            sleep_pattern_txt = (f"Fragmented — longest block {longest:.1f} hrs"
                                 if longest < r_sleep * 0.7 else "Consolidated")
        else:
            sleep_pattern_txt = "Consolidated"

        # Circadian
        b_circ = col_mean(baseline, "social_rhythm_score", 3.5)
        r_circ = col_mean(recent, "social_rhythm_score", 3.5)
        circ_change = round(r_circ - b_circ, 1)
        circ_c, circ_lbl = circadian_color(r_circ, b_circ)

        # Late night
        night_col = ("late_night_usage_minutes" if "late_night_usage_minutes" in df.columns
                     else "late_night_steps" if "late_night_steps" in df.columns else None)
        b_night = col_mean(baseline, night_col, 0) if night_col else 0
        r_night = col_mean(recent, night_col, 0) if night_col else 0
        night_pct = round(((r_night - b_night) / max(b_night, 1)) * 100)
        night_c, night_lbl = night_color(r_night)

        # Movement
        b_steps = col_mean(baseline, "step_count", 0)
        r_steps = col_mean(recent, "step_count", 0)
        steps_pct = round(((r_steps - b_steps) / max(b_steps, 1)) * 100)
        move_c, move_lbl = movement_color(steps_pct)

        # Medication
        med_timeline, med_taken, med_total = [], 0, 0
        if "medication_taken" in df.columns:
            for _, row in recent.iterrows():
                day = int(row["day"]) if "day" in recent.columns and pd.notna(row.get("day")) else len(med_timeline) + 1
                status = "taken" if row["medication_taken"] == 1 else "missed"
                med_timeline.append({"day": day, "status": status})
            med_taken = int((recent["medication_taken"] == 1).sum())
            med_total = len(recent)
        if med_total > 0:
            rate = round(med_taken / med_total * 100)
            med_note = (f"{rate}% adherence over the recent period. Inferred from behavioral "
                        "routine deviation, not confirmed intake. Green = taken, Red = missed.")
        else:
            med_note = ""

        # Overall
        reds = [sleep_c, circ_c, night_c, move_c].count("red")
        yellows = [sleep_c, circ_c, night_c, move_c].count("yellow")
        first = patient_id.split()[0] if patient_id else "Patient"
        if reds >= 1:
            overall_color, plain_english = "red", f"{first} has signals outside medical standard. Review flagged items today."
        elif yellows >= 2:
            overall_color, plain_english = "yellow", f"{first} shows changes from baseline worth exploring today."
        elif yellows == 1:
            overall_color, plain_english = "yellow", f"{first} shows one signal change from their normal baseline."
        else:
            overall_color, plain_english = "green", f"{first}'s patterns are consistent with their normal baseline."

        # AI summary (graceful fallback if no API key / failure)
        summary_text = None
        if client is not None:
            try:
                clinical_data = (
                    f"PATIENT: {patient_id} | Bipolar I | {appt_date} | {clinician}\n"
                    f"BASELINE: Sleep {b_sleep:.1f}h, Circadian {b_circ:.1f}/4, "
                    f"LateNight {b_night:.0f}, Steps {b_steps:.0f}\n"
                    f"RECENT: Sleep {r_sleep:.1f}h ({sleep_pct:+d}%) {sleep_c}, "
                    f"Circadian {r_circ:.1f}/4 ({circ_change:+.1f}) {circ_c}, "
                    f"LateNight {r_night:.0f} ({night_pct:+d}%) {night_c}, "
                    f"Steps {r_steps:.0f} ({steps_pct:+d}%) {move_c}\n"
                    f"MEDICATION: {med_taken}/{med_total} days"
                )
                prompt = (
                    "You are Ohr, a passive behavioral monitoring collateral tool for psychiatrists. "
                    "Generate a concise Pre-Session Behavioral Summary. Doctors know the signals; do not "
                    "define them. State score and indicator only. Never diagnose or recommend actions. "
                    "Use 'associated with'. Bullet points.\n\n" + clinical_data +
                    "\n\nFormat:\nOVERALL: [phrase]\n\nSIGNALS:\n• Average Sleep Time:\n"
                    "• Circadian Rhythm:\n• Late Night Usage:\n• 24-Hour Movement:\n\n"
                    "MEDICATION:\n\nCollateral tool only. Signals relative to individual baseline."
                )
                resp = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3, max_tokens=500,
                )
                summary_text = resp.choices[0].message.content
            except Exception:
                summary_text = None

        if not summary_text:
            # Deterministic fallback so the demo always renders a summary
            summary_text = (
                f"OVERALL: {overall_color.capitalize()} — patterns assessed against individual baseline.\n\n"
                "SIGNALS:\n"
                f"• Average Sleep Time: {r_sleep:.1f} hrs ({sleep_pct:+d}% vs baseline) — {sleep_lbl.lower()}.\n"
                f"• Circadian Rhythm: {r_circ:.1f}/4 ({circ_change:+.1f}) — {circ_lbl.lower()}.\n"
                f"• Late Night Usage: {r_night:.0f} min ({night_pct:+d}%) — {night_lbl.lower()}.\n"
                f"• 24-Hour Movement: {r_steps:.0f} steps ({steps_pct:+d}%) — {move_lbl.lower()}.\n\n"
                f"MEDICATION: {med_taken}/{med_total} days adherence (behavioral inference).\n\n"
                "Collateral tool only. All signals relative to individual baseline."
            )

        return render_template_string(
            DEMO, summary=summary_text, patient_id=patient_id, clinician=clinician,
            appt_date=appt_date, real_data=real_data, plain_english=plain_english,
            overall_color=overall_color, sleep_avg=round(r_sleep, 1), sleep_pct=f"{sleep_pct:+d}",
            sleep_c=sleep_c, sleep_lbl=sleep_lbl, sleep_pattern_txt=sleep_pattern_txt,
            baseline_sleep=round(b_sleep, 1), circ_avg=round(r_circ, 1), circ_change=f"{circ_change:+.1f}",
            circ_c=circ_c, circ_lbl=circ_lbl, baseline_circ=round(b_circ, 1), night_avg=round(r_night),
            night_pct=f"{night_pct:+d}", night_c=night_c, night_lbl=night_lbl, baseline_night=round(b_night),
            steps_avg=round(r_steps), steps_pct=f"{steps_pct:+d}", move_c=move_c, move_lbl=move_lbl,
            baseline_steps=round(b_steps), med_taken=med_taken, med_total=med_total,
            med_timeline=med_timeline, med_note=med_note,
            generated_time=datetime.now().strftime("%b %d, %Y · %I:%M %p"),
        )
    except Exception:
        traceback.print_exc()
        return render_template_string(ERROR_PAGE), 200


@app.errorhandler(500)
def internal_error(e):
    return render_template_string(ERROR_PAGE), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
