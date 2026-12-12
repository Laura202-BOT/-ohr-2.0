from flask import Flask, render_template_string, request
import pandas as pd
import os
from groq import Groq
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr — Pre-Session Behavioral Summary</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #1a1a18; color: #e8e6e0; min-height: 100vh; padding: 2rem; }
.container { max-width: 720px; margin: 0 auto; }
.header { display: flex; justify-content: space-between; align-items: flex-start; padding-bottom: 14px; border-bottom: 0.5px solid #333331; margin-bottom: 16px; }
.orh-tag { font-size: 10px; font-weight: 600; color: #1D9E75; text-transform: uppercase; letter-spacing: .1em; margin-bottom: 3px; }
.patient-name { font-size: 18px; font-weight: 500; color: #f0ede6; }
.patient-meta { font-size: 11px; color: #888780; margin-top: 2px; }
.appt-lbl { font-size: 10px; color: #1D9E75; text-transform: uppercase; letter-spacing: .06em; margin-bottom: 2px; text-align: right; }
.appt-date { font-size: 13px; font-weight: 500; color: #f0ede6; text-align: right; }
.appt-dr { font-size: 11px; color: #888780; margin-top: 2px; text-align: right; }
.alert-box { background: #2a1f0e; border: 0.5px solid #BA7517; border-radius: 8px; padding: 12px 14px; margin-bottom: 14px; }
.alert-title { font-size: 12px; font-weight: 500; color: #EF9F27; margin-bottom: 4px; }
.alert-body { font-size: 11px; color: #c4a05a; line-height: 1.5; }
.stable-box { background: #0d2218; border: 0.5px solid #0F6E56; border-radius: 8px; padding: 12px 14px; margin-bottom: 14px; }
.stable-title { font-size: 12px; font-weight: 500; color: #1D9E75; margin-bottom: 4px; }
.stable-body { font-size: 11px; color: #1D9E75; line-height: 1.5; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 14px; }
.stat-card { background: #242421; border: 0.5px solid #333331; border-radius: 8px; padding: 10px 12px; }
.stat-lbl { font-size: 9px; color: #888780; text-transform: uppercase; letter-spacing: .06em; margin-bottom: 3px; }
.stat-val { font-size: 14px; font-weight: 500; }
.stat-sub { font-size: 9px; color: #888780; margin-top: 2px; }
.c-amber { color: #EF9F27; }
.c-teal { color: #1D9E75; }
.c-red { color: #E24B4A; }
.c-light { color: #e8e6e0; }
.section-lbl { font-size: 9px; font-weight: 500; color: #888780; text-transform: uppercase; letter-spacing: .08em; margin-bottom: 8px; }
.signals { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-bottom: 14px; }
.sig-card { background: #242421; border: 0.5px solid #333331; border-radius: 8px; padding: 12px 14px; border-left-width: 3px; }
.sig-card.green { border-left: 3px solid #1D9E75; }
.sig-card.yellow { border-left: 3px solid #EF9F27; }
.sig-card.red { border-left: 3px solid #E24B4A; }
.sig-name { font-size: 12px; font-weight: 500; color: #e8e6e0; margin-bottom: 4px; }
.sig-val { font-size: 18px; font-weight: 600; margin-bottom: 2px; }
.sig-note { font-size: 10px; color: #888780; line-height: 1.4; }
.badge { font-size: 9px; padding: 2px 7px; border-radius: 8px; font-weight: 500; float: right; }
.b-green { background: #0d2218; color: #1D9E75; border: 0.5px solid #0F6E56; }
.b-yellow { background: #2a1f0e; color: #EF9F27; border: 0.5px solid #BA7517; }
.b-red { background: #3a1a1a; color: #E24B4A; border: 0.5px solid #A32D2D; }
.med-card { background: #242421; border: 0.5px solid #333331; border-radius: 8px; padding: 12px 14px; margin-bottom: 14px; }
.med-title { font-size: 12px; font-weight: 500; color: #e8e6e0; margin-bottom: 8px; }
.med-stat { font-size: 16px; font-weight: 600; color: #1D9E75; margin-bottom: 8px; }
.timeline { display: flex; gap: 3px; flex-wrap: wrap; margin-bottom: 8px; }
.tday { width: 18px; height: 18px; border-radius: 3px; font-size: 8px; display: flex; align-items: center; justify-content: center; font-weight: 600; }
.tday.taken { background: #0d2218; color: #1D9E75; border: 0.5px solid #0F6E56; }
.tday.missed { background: #3a1a1a; color: #E24B4A; border: 0.5px solid #A32D2D; }
.med-note { font-size: 10px; color: #888780; line-height: 1.4; }
.summary-box { background: #242421; border: 0.5px solid #333331; border-radius: 8px; padding: 14px; margin-bottom: 14px; white-space: pre-wrap; font-size: 12px; color: #c8c6c0; line-height: 1.7; }
.footer { display: flex; justify-content: space-between; align-items: flex-end; padding-top: 12px; border-top: 0.5px solid #333331; margin-top: 8px; }
.footer-brand { font-size: 12px; font-weight: 600; color: #1D9E75; letter-spacing: .08em; }
.footer-disc { font-size: 8px; color: #666663; margin-top: 2px; line-height: 1.4; max-width: 280px; }
.footer-right { font-size: 9px; color: #666663; text-align: right; line-height: 1.6; }
.form-section { background: #242421; border: 0.5px solid #333331; border-radius: 8px; padding: 20px; margin-bottom: 20px; }
.form-title { font-size: 14px; font-weight: 500; color: #f0ede6; margin-bottom: 16px; }
.form-group { margin-bottom: 14px; }
label { font-size: 11px; color: #888780; display: block; margin-bottom: 6px; text-transform: uppercase; letter-spacing: .04em; }
select, input[type=text] { width: 100%; background: #1a1a18; border: 0.5px solid #444442; border-radius: 6px; color: #e8e6e0; padding: 8px 12px; font-size: 13px; }
select:focus, input:focus { outline: none; border-color: #1D9E75; }
.btn { background: #0F6E56; color: #fff; border: none; border-radius: 6px; padding: 10px 24px; font-size: 13px; font-weight: 500; cursor: pointer; width: 100%; margin-top: 4px; }
.btn:hover { background: #1D9E75; }
</style>
</head>
<body>
<div class="container">

{% if not summary %}
<div style="text-align:center; margin-bottom: 24px;">
  <div style="font-size: 28px; font-weight: 500; color: #1D9E75; letter-spacing: .06em;">OHR</div>
  <div style="font-size: 13px; color: #888780; margin-top: 4px;">Pre-Session Behavioral Summary Generator</div>
  <div style="font-size: 11px; color: #444442; margin-top: 8px; font-style: italic;">Clinical decision-support only. Not a diagnostic tool.</div>
</div>

<div class="form-section">
  <div class="form-title">Generate Pre-Session Summary</div>
  <form method="POST">
    <div class="form-group">
      <label>Patient File</label>
      <select name="patient_file">
        <option value="ohr_synthetic_patient_001.csv">Patient 001 — Manic Episode (Synthetic)</option>
        <option value="ohr_synthetic_patient_002_depressive.csv">Patient 002 — Depressive Episode (Synthetic)</option>
      </select>
    </div>
    <div class="form-group">
      <label>Patient ID</label>
      <input type="text" name="patient_id" value="Marcus T. — Patient #OHR-0042">
    </div>
    <div class="form-group">
      <label>Clinician</label>
      <input type="text" name="clinician" value="Dr. N. Hussain · Rutgers Psychiatry">
    </div>
    <div class="form-group">
      <label>Appointment</label>
      <input type="text" name="appt_date" value="Dec 15, 2026 · 11:00 AM">
    </div>
    <button type="submit" class="btn">Generate Summary</button>
  </form>
</div>
{% endif %}

{% if summary %}
<div class="header">
  <div>
    <div class="orh-tag">Pre-Session Behavioral Summary</div>
    <div class="patient-name">{{ patient_id }}</div>
    <div class="patient-meta">Bipolar I Disorder · Outpatient · Monitoring period: 21 days</div>
  </div>
  <div>
    <div class="appt-lbl">Appointment</div>
    <div class="appt-date">{{ appt_date }}</div>
    <div class="appt-dr">{{ clinician }}</div>
  </div>
</div>

{% if alert %}
<div class="alert-box">
  <div class="alert-title">Behavioral Change — Review Recommended</div>
  <div class="alert-body">{{ alert }}</div>
</div>
{% else %}
<div class="stable-box">
  <div class="stable-title">No Significant Changes — Within Individual Baseline</div>
  <div class="stable-body">All signals within or near this patient's normal range. No significant deviations detected.</div>
</div>
{% endif %}

<div class="stats">
  <div class="stat-card">
    <div class="stat-lbl">Overall Pattern</div>
    <div class="stat-val {{ trend_color }}">{{ overall_trend }}</div>
    <div class="stat-sub">vs. patient baseline</div>
  </div>
  <div class="stat-card">
    <div class="stat-lbl">Summary Confidence</div>
    <div class="stat-val c-teal">{{ confidence }}</div>
    <div class="stat-sub">{{ corroborating }} signals corroborated</div>
  </div>
  <div class="stat-card">
    <div class="stat-lbl">Medication Pattern</div>
    <div class="stat-val {{ med_color }}">{{ med_status }}</div>
    <div class="stat-sub">behavioral inference only</div>
  </div>
</div>

<div class="section-lbl">Behavioral Signals — Last 14 Days vs. Individual Baseline</div>
<div class="signals">
  <div class="sig-card {{ sleep_c }}">
    <span class="badge b-{{ sleep_c }}">{{ sleep_label }}</span>
    <div class="sig-name">Average Sleep Time</div>
    <div class="sig-val {{ sleep_color }}">{{ sleep_avg }} hrs/night</div>
    <div class="sig-note">{{ sleep_pattern_txt }} · Baseline {{ baseline_sleep }} hrs · {{ sleep_pct }}%</div>
  </div>
  <div class="sig-card {{ circ_c }}">
    <span class="badge b-{{ circ_c }}">{{ circ_label }}</span>
    <div class="sig-name">Circadian Rhythm</div>
    <div class="sig-val {{ circ_color }}">{{ social_avg }}/4</div>
    <div class="sig-note">Baseline {{ baseline_social }}/4 · {{ social_change }} point change</div>
  </div>
  <div class="sig-card {{ night_c }}">
    <span class="badge b-{{ night_c }}">{{ night_label }}</span>
    <div class="sig-name">Late Night Usage</div>
    <div class="sig-val {{ night_color }}">{{ night_avg }} min</div>
    <div class="sig-note">12am–4am · Baseline {{ baseline_night }} min · {{ night_pct }}%</div>
  </div>
  <div class="sig-card {{ steps_c }}">
    <span class="badge b-{{ steps_c }}">{{ steps_label }}</span>
    <div class="sig-name">24-Hour Movement</div>
    <div class="sig-val {{ steps_color }}">{{ steps_avg }} steps/day</div>
    <div class="sig-note">Baseline {{ baseline_steps }} steps · {{ steps_pct }}%</div>
  </div>
</div>

<div class="section-lbl">Medication Adherence — Behavioral Inference</div>
<div class="med-card">
  <div class="med-title">Medication Adherence Pattern</div>
  <div class="med-stat {{ med_color }}">{{ med_taken }} / {{ med_total }} days taken</div>
  <div class="timeline">
    {% for d in med_timeline %}<div class="tday {{ d.status }}" title="Day {{ d.day }}">{{ d.day }}</div>{% endfor %}
  </div>
  <div class="med-note">{{ med_note }}</div>
</div>

<div class="section-lbl">AI-Generated Collateral Summary</div>
<div class="summary-box">{{ summary }}</div>

<div class="footer">
  <div>
    <div class="footer-brand">OHR</div>
    <div class="footer-disc">Clinical decision-support only. Not a diagnostic tool. All signals relative to individual baseline. Clinician judgment supersedes all outputs.</div>
  </div>
  <div class="footer-right">
    Generated {{ generated_time }}<br>
    Signal framework validated by Dr. Wirtz and Dr. Hussain<br>
    Rutgers University Hospital · Dept. of Psychiatry
  </div>
</div>

<div style="margin-top: 16px; text-align: center;">
  <a href="/" style="color: #1D9E75; font-size: 12px; text-decoration: none;">Generate another summary</a>
</div>
{% endif %}

</div>
</body>
</html>
"""


# ── Color logic (Dr. Merhi): one color for abnormal ──
# green = within medical standard; yellow = change or low-but-within-baseline; red = deviates from BOTH
def sleep_color_fn(hours):
    if hours > 11 or hours < 4:
        return "red", "Outside standard"
    if hours < 7:
        return "yellow", "Below recommended"
    return "green", "Within standard"

def night_color_fn(minutes):
    if minutes > 150:
        return "red", "Elevated"
    if minutes > 30:
        return "yellow", "Above typical"
    return "green", "Within standard"

def circadian_color_fn(current, baseline):
    drop = baseline - current
    pct = abs(current - baseline) / baseline * 100 if baseline else 0
    if drop > 2:
        return "red", "Disrupted"
    if drop > 1 or pct > 50:
        return "yellow", "Change noted"
    return "green", "Stable"

def movement_color_fn(pct_change):
    if abs(pct_change) > 50:
        return "yellow", "Change noted"
    return "green", "Within standard"


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template_string(HTML_TEMPLATE, summary=None)

    patient_file = request.form.get("patient_file")
    patient_id   = request.form.get("patient_id")
    clinician    = request.form.get("clinician")
    appt_date    = request.form.get("appt_date")

    df = pd.read_csv(os.path.join(BASE_DIR, patient_file))
    baseline = df[df['day'] <= 7]
    recent   = df[df['day'] > 7]

    b_sleep  = baseline['sleep_hours'].mean()
    b_night  = baseline['late_night_usage_minutes'].mean()
    b_steps  = baseline['step_count'].mean()
    b_social = baseline['social_rhythm_score'].mean()

    r_sleep  = recent['sleep_hours'].mean()
    r_night  = recent['late_night_usage_minutes'].mean()
    r_steps  = recent['step_count'].mean()
    r_social = recent['social_rhythm_score'].mean()

    sleep_pct  = round(((r_sleep - b_sleep) / b_sleep) * 100)
    night_pct  = round(((r_night - b_night) / max(b_night, 1)) * 100)
    steps_pct  = round(((r_steps - b_steps) / b_steps) * 100)
    social_chg = round(r_social - b_social, 1)

    # Sleep consolidated vs fragmented (Dr. Merhi)
    if 'sleep_interrupted' in df.columns:
        interrupted = recent['sleep_interrupted'].mean()
        sleep_pattern_txt = "Fragmented sleep" if interrupted > 0.5 else "Consolidated sleep"
    else:
        sleep_pattern_txt = "Consolidated sleep"

    # Colors (Dr. Merhi thresholds)
    sleep_c, sleep_label = sleep_color_fn(r_sleep)
    night_c, night_label = night_color_fn(r_night)
    circ_c, circ_label   = circadian_color_fn(r_social, b_social)
    steps_c, steps_label = movement_color_fn(steps_pct)

    color_map = {"green": "c-teal", "yellow": "c-amber", "red": "c-red"}
    sleep_color = color_map[sleep_c]
    night_color = color_map[night_c]
    circ_color  = color_map[circ_c]
    steps_color = color_map[steps_c]

    # Medication: quantified, plotted against the recent window (Dr. Merhi)
    med_timeline = []
    for _, row in recent.iterrows():
        status = "taken" if row['medication_taken'] == 1 else "missed"
        med_timeline.append({"day": int(row['day']), "status": status})
    med_taken = int((recent['medication_taken'] == 1).sum())
    med_total = len(recent)
    med_missed = med_total - med_taken
    med_rate = round(med_taken / med_total * 100) if med_total else 0

    if med_missed >= 3:
        med_status = "Routine Change"
        med_color  = "c-amber"
    else:
        med_status = "Consistent"
        med_color  = "c-teal"
    med_note = (f"{med_rate}% adherence over the recent period ({med_taken}/{med_total} days). "
                "Behavioral inference from routine deviation — not confirmed intake. "
                "Green = taken, Red = missed. Interpret against symptom pattern.")

    # Overall pattern — red if any signal deviates from both baseline and standard
    reds = [sleep_c, circ_c, night_c, steps_c].count("red")
    yellows = [sleep_c, circ_c, night_c, steps_c].count("yellow")

    is_depressive = sleep_pct > 15 and steps_pct < -20
    is_manic      = sleep_pct < -15 and (night_pct > 50 or steps_pct > 25)

    if is_manic:
        overall_trend = "Changes Detected"
        trend_color   = "c-red"
        alert_text    = f"Pattern consistent with possible manic shift. Sleep {sleep_pct}% below baseline, late-night activity elevated."
    elif is_depressive:
        overall_trend = "Changes Detected"
        trend_color   = "c-light"
        alert_text    = f"Pattern consistent with possible depressive episode. Sleep {sleep_pct}% above baseline, mobility reduced."
    elif reds >= 1 or yellows >= 2:
        overall_trend = "Some Changes"
        trend_color   = "c-amber"
        alert_text    = "Multiple behavioral signals deviating from this patient's baseline. Review flagged signals."
    else:
        overall_trend = "Stable"
        trend_color   = "c-teal"
        alert_text    = None

    confidence = "High" if (reds + yellows) >= 3 else ("Medium" if (reds + yellows) >= 1 else "Low")
    corroborating = reds + yellows

    clinical_data = f"""
PATIENT: {patient_id} | DIAGNOSIS: Bipolar I Disorder
APPOINTMENT: {appt_date} | {clinician}

BASELINE (Days 1-7):
  Average Sleep Time: {b_sleep:.1f} hrs/night | Late-night: {b_night:.0f} min | Steps: {b_steps:.0f}/day | Circadian: {b_social:.1f}/4

RECENT (Days 8-21):
  Average Sleep Time: {r_sleep:.1f} hrs/night ({sleep_pct:+d}%) [{sleep_c}] | Late-night: {r_night:.0f} min ({night_pct:+d}%) [{night_c}]
  Steps: {r_steps:.0f}/day ({steps_pct:+d}%) [{steps_c}] | Circadian: {r_social:.1f}/4 (change {social_chg:+.1f}) [{circ_c}]
  Medication: {med_taken}/{med_total} days taken ({med_rate}%)

COLOR LOGIC: green = within medical standard; yellow = change or low-but-within-baseline; red = deviates from both baseline AND standard.
"""

    prompt = f"""You are Ohr, a passive behavioral monitoring collateral tool for psychiatrists treating bipolar disorder.
Generate a concise Pre-Session Behavioral Summary. Doctors already know what these signals mean — do not define or explain them. State the score and its indicator only. Never make diagnostic conclusions. Never recommend actions. Use "associated with" rather than "indicates". Keep it to short bullet points.

{clinical_data}

Format:
OVERALL PATTERN: [one neutral phrase]

SIGNAL OBSERVATIONS:
• Average Sleep Time: [value, color status, one clause]
• Circadian Rhythm: [value, color status, one clause]
• Late Night Usage: [value, color status, one clause]
• 24-Hour Movement: [value, color status, one clause]

MEDICATION PATTERN: [adherence rate, note it is behavioral inference]

IMPORTANT: Collateral tool only. All patterns relative to individual baseline."""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=600
    )

    summary = response.choices[0].message.content
    generated_time = datetime.now().strftime("%b %d, %Y · %I:%M %p")

    return render_template_string(HTML_TEMPLATE,
        summary=summary,
        patient_id=patient_id,
        clinician=clinician,
        appt_date=appt_date,
        alert=alert_text,
        overall_trend=overall_trend,
        trend_color=trend_color,
        confidence=confidence,
        corroborating=corroborating,
        med_status=med_status,
        med_color=med_color,
        med_taken=med_taken,
        med_total=med_total,
        med_timeline=med_timeline,
        med_note=med_note,
        sleep_avg=round(r_sleep, 1),
        sleep_pct=f"{sleep_pct:+d}",
        sleep_c=sleep_c,
        sleep_color=sleep_color,
        sleep_label=sleep_label,
        sleep_pattern_txt=sleep_pattern_txt,
        baseline_sleep=round(b_sleep, 1),
        night_avg=round(r_night),
        night_pct=f"{night_pct:+d}",
        night_c=night_c,
        night_color=night_color,
        night_label=night_label,
        baseline_night=round(b_night),
        steps_avg=round(r_steps),
        steps_pct=f"{steps_pct:+d}",
        steps_c=steps_c,
        steps_color=steps_color,
        steps_label=steps_label,
        baseline_steps=round(b_steps),
        social_avg=round(r_social, 1),
        social_change=social_chg,
        circ_c=circ_c,
        circ_color=circ_color,
        circ_label=circ_label,
        baseline_social=round(b_social, 1),
        generated_time=generated_time
    )

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 5000)), debug=False)
