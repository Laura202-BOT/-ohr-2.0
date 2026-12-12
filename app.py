from flask import Flask, render_template_string, request
import pandas as pd
import os
import traceback
from datetime import datetime

try:
    from groq import Groq
    from dotenv import load_dotenv
    load_dotenv()
    _k = os.getenv("GROQ_API_KEY")
    client = Groq(api_key=_k) if _k else None
except Exception:
    client = None

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── MEDICAL STANDARDS (Dr. Merhi, June 21) ──
SLEEP_RED_HIGH = 11.0
SLEEP_RED_LOW = 4.0
SLEEP_RECOMMENDED_MIN = 7.0
NIGHT_GREEN_MAX = 30
NIGHT_YELLOW_MAX = 150


def cmean(frame, name, default=0.0):
    try:
        if name and name in frame.columns and len(frame) > 0:
            v = frame[name].mean()
            return float(v) if pd.notna(v) else default
    except Exception:
        pass
    return default


def sleep_color(hours):
    if hours > SLEEP_RED_HIGH or hours < SLEEP_RED_LOW:
        return "red", "Outside medical standard"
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


# ═══════════════════════════ GOLD INTRO PAGE ═══════════════════════════
LANDING = """
<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr — Clinical Decision Support</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,600;1,9..144,500&family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;}
:root{--gold:#C9963A;--gold-lt:#E8BA6A;--gold-pl:#F5DFA0;--ink:#120d06;--ink2:#1c140a;--cream:#F7EFDF;--muted:#b09a74;}
html{scroll-behavior:smooth;}
body{font-family:'DM Sans',sans-serif;background:var(--ink);color:var(--cream);overflow-x:hidden;}
#stars{position:fixed;inset:0;z-index:0;}
.noise{position:fixed;inset:0;z-index:1;opacity:.035;pointer-events:none;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");}
.wrap{position:relative;z-index:2;max-width:860px;margin:0 auto;padding:0 28px;}
.hero{min-height:100vh;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;position:relative;}
.eyebrow{font-size:12px;letter-spacing:.42em;text-transform:uppercase;color:var(--gold);margin-bottom:26px;opacity:0;animation:rise .9s .1s forwards;}
.brand{font-family:'Fraunces',serif;font-size:clamp(84px,17vw,190px);font-weight:600;line-height:.9;letter-spacing:.02em;background:linear-gradient(135deg,var(--gold-pl) 0%,var(--gold-lt) 35%,var(--gold) 60%,#9a6f22 100%);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;opacity:0;animation:rise 1s .25s forwards;filter:drop-shadow(0 8px 40px rgba(201,150,58,.25));}
.lede{font-family:'Fraunces',serif;font-style:italic;font-weight:500;font-size:clamp(18px,3vw,26px);color:var(--cream);margin-top:18px;max-width:560px;line-height:1.5;opacity:0;animation:rise 1s .45s forwards;}
.sub{font-size:15px;color:var(--muted);margin-top:22px;max-width:480px;line-height:1.7;opacity:0;animation:rise 1s .6s forwards;}
.scrollcue{position:absolute;bottom:34px;left:50%;transform:translateX(-50%);font-size:11px;letter-spacing:.3em;text-transform:uppercase;color:var(--muted);opacity:0;animation:rise 1s 1s forwards,bob 2s 1.5s infinite;}
.strip{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:rgba(201,150,58,.18);border:1px solid rgba(201,150,58,.18);border-radius:18px;overflow:hidden;margin:0 0 90px;}
.stat{background:var(--ink2);padding:30px 20px;text-align:center;}
.stat .n{font-family:'Fraunces',serif;font-size:clamp(30px,5vw,46px);font-weight:600;color:var(--gold-lt);line-height:1;}
.stat .l{font-size:12px;color:var(--muted);margin-top:10px;line-height:1.5;}
.section{padding:30px 0 70px;}
.kicker{font-size:12px;letter-spacing:.34em;text-transform:uppercase;color:var(--gold);margin-bottom:16px;}
.h2{font-family:'Fraunces',serif;font-size:clamp(28px,5vw,42px);font-weight:600;line-height:1.15;margin-bottom:18px;}
.h2 em{font-style:italic;color:var(--gold-lt);}
.p{font-size:16px;line-height:1.8;color:#d8cbb0;max-width:640px;}
.p+.p{margin-top:16px;}
.flow{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:34px;}
.step{background:linear-gradient(160deg,rgba(201,150,58,.09),rgba(201,150,58,.02));border:1px solid rgba(201,150,58,.2);border-radius:16px;padding:24px 20px;transition:transform .3s,border-color .3s;}
.step:hover{transform:translateY(-6px);border-color:rgba(201,150,58,.5);}
.step .num{font-family:'Fraunces',serif;font-size:40px;font-weight:600;color:rgba(201,150,58,.35);line-height:1;}
.step h3{font-size:15px;font-weight:700;margin:12px 0 8px;color:var(--cream);}
.step p{font-size:13px;color:var(--muted);line-height:1.6;}
.sigrow{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-top:34px;}
.sig{display:flex;gap:14px;align-items:flex-start;background:var(--ink2);border:1px solid rgba(201,150,58,.14);border-left:3px solid var(--gold);border-radius:12px;padding:18px 20px;}
.sig .ic{font-size:22px;flex-shrink:0;}
.sig h4{font-size:14px;font-weight:700;margin-bottom:4px;}
.sig p{font-size:12px;color:var(--muted);line-height:1.55;}
.docs{display:flex;flex-wrap:wrap;gap:10px;margin-top:28px;}
.doc{background:rgba(201,150,58,.08);border:1px solid rgba(201,150,58,.22);border-radius:100px;padding:9px 18px;font-size:13px;color:var(--gold-lt);font-weight:600;}
.doc span{color:var(--muted);font-weight:400;}
.ctaband{text-align:center;padding:60px 30px 90px;}
.cta{display:inline-flex;align-items:center;gap:12px;font-size:17px;font-weight:700;text-decoration:none;color:var(--ink);background:linear-gradient(135deg,var(--gold-lt),var(--gold));padding:17px 44px;border-radius:14px;box-shadow:0 10px 40px rgba(201,150,58,.35);transition:transform .2s,box-shadow .2s;}
.cta:hover{transform:translateY(-3px);box-shadow:0 16px 50px rgba(201,150,58,.5);}
.cta .arw{transition:transform .2s;}
.cta:hover .arw{transform:translateX(5px);}
.disc{font-size:12px;color:#6d5c3c;margin-top:30px;font-style:italic;line-height:1.7;max-width:520px;margin:30px auto 0;}
@keyframes rise{to{opacity:1;transform:translateY(0);}}
@keyframes bob{0%,100%{transform:translateX(-50%) translateY(0);}50%{transform:translateX(-50%) translateY(7px);}}
.eyebrow,.brand,.lede,.sub,.scrollcue{transform:translateY(24px);}
.reveal{opacity:0;transform:translateY(30px);transition:opacity .8s,transform .8s;}
.reveal.on{opacity:1;transform:translateY(0);}
@media(max-width:640px){.strip,.flow{grid-template-columns:1fr;}.sigrow{grid-template-columns:1fr;}}
</style></head>
<body>
<canvas id="stars"></canvas>
<div class="noise"></div>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">Passive Behavioral Monitoring &middot; Bipolar Disorder</div>
    <div class="brand">Ohr</div>
    <div class="lede">Light on what goes unseen between appointments.</div>
    <div class="sub">A collateral tool that turns a patient's own passive data into a one-page behavioral summary — ready before the clinician walks in.</div>
    <div class="scrollcue">Scroll &darr;</div>
  </header>
  <section class="section reveal">
    <div class="strip">
      <div class="stat"><div class="n">1 hr</div><div class="l">of visibility every few weeks</div></div>
      <div class="stat"><div class="n">~50%</div><div class="l">of patients non-adherent, unseen</div></div>
      <div class="stat"><div class="n">$202B</div><div class="l">annual U.S. burden of bipolar disorder</div></div>
    </div>
  </section>
  <section class="section reveal">
    <div class="kicker">The Blind Spot</div>
    <div class="h2">Care is built on <em>one hour</em>, weeks apart.</div>
    <p class="p">Psychiatrists see their patients briefly and rely on self-report — which is least reliable exactly when a mood episode is building. Sleep collapses, routines unravel, nights grow restless. By the appointment, the window to intervene has often already closed.</p>
    <p class="p">Ohr watches that gap — not by asking the patient to do more, but by reading the signal already on their phone and wearable.</p>
  </section>
  <section class="section reveal">
    <div class="kicker">How It Works</div>
    <div class="h2">Baseline. Track. <em>Translate.</em></div>
    <div class="flow">
      <div class="step"><div class="num">01</div><h3>Individual Baseline</h3><p>Built from the patient's existing Apple Health or Google Fit history — useful on day one, not after weeks.</p></div>
      <div class="step"><div class="num">02</div><h3>Continuous Tracking</h3><p>Sleep, circadian rhythm, late-night activity and 24-hour movement, measured against that personal baseline.</p></div>
      <div class="step"><div class="num">03</div><h3>One-Page Summary</h3><p>Translated into a clinician-ready read — color-coded, objective, 90 seconds before each session.</p></div>
    </div>
  </section>
  <section class="section reveal">
    <div class="kicker">What Ohr Reads</div>
    <div class="h2">Signals a clinician can trust <em>without interpreting.</em></div>
    <div class="sigrow">
      <div class="sig"><div class="ic">&#127769;</div><div><h4>Average Sleep Time</h4><p>Actual sleep stages, consolidated vs. fragmented — the single strongest early signal.</p></div></div>
      <div class="sig"><div class="ic">&#128260;</div><div><h4>Circadian Rhythm</h4><p>Biological-clock consistency, aligned with the validated BRIAN framework.</p></div></div>
      <div class="sig"><div class="ic">&#127747;</div><div><h4>Late Night Usage</h4><p>Activity between midnight and 4am — a proxy for nocturnal restlessness.</p></div></div>
      <div class="sig"><div class="ic">&#128099;</div><div><h4>24-Hour Movement</h4><p>Step patterns across the full day, relative to the patient's own norm.</p></div></div>
    </div>
  </section>
  <section class="section reveal">
    <div class="kicker">Clinical Validation</div>
    <div class="h2">Shaped by <em>five psychiatrists.</em></div>
    <p class="p">Every design choice — the objectivity standard, the color logic, the collateral-tool framing — came from clinical discovery, not assumption. Across two states and three institutions.</p>
    <div class="docs">
      <div class="doc">Dr. Wirtz <span>&middot; Rutgers</span></div>
      <div class="doc">Dr. Hussain <span>&middot; Rutgers</span></div>
      <div class="doc">Dr. Luu <span>&middot; Rutgers</span></div>
      <div class="doc">Dr. Merhi <span>&middot; Texas A&amp;M</span></div>
      <div class="doc">Dr. Soares <span>&middot; UTHealth Houston</span></div>
    </div>
  </section>
  <section class="ctaband reveal">
    <a href="/demo" class="cta">Launch Clinical Demo <span class="arw">&rarr;</span></a>
    <div class="disc">Research prototype. Clinical decision-support only — not a diagnostic tool. Demo runs on synthetic data and a de-identified real-data proof of concept.</div>
  </section>
</div>
<script>
const c=document.getElementById('stars'),x=c.getContext('2d');
function size(){c.width=innerWidth;c.height=innerHeight;}size();addEventListener('resize',size);
const st=Array.from({length:70},()=>({x:Math.random()*c.width,y:Math.random()*c.height,r:Math.random()*1.3+.2,a:Math.random()*.5+.2,s:Math.random()*.4+.1}));
(function draw(){x.clearRect(0,0,c.width,c.height);for(const p of st){p.y-=p.s;if(p.y<0)p.y=c.height;x.beginPath();x.arc(p.x,p.y,p.r,0,7);x.fillStyle='rgba(201,150,58,'+p.a+')';x.fill();}requestAnimationFrame(draw);})();
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)e.target.classList.add('on');}),{threshold:.15});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
</script>
</body></html>
"""

ERROR_PAGE = """
<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ohr</title><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=DM+Sans:wght@400;700&display=swap" rel="stylesheet">
<style>*{margin:0;box-sizing:border-box}body{font-family:'DM Sans',sans-serif;background:#120d06;color:#F7EFDF;min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:2rem}
.b{font-family:'Fraunces',serif;font-size:64px;color:#E8BA6A;margin-bottom:14px}.m{color:#b09a74;max-width:420px;line-height:1.7;margin-bottom:22px}
.c{display:inline-block;background:linear-gradient(135deg,#E8BA6A,#C9963A);color:#120d06;text-decoration:none;padding:13px 32px;border-radius:12px;font-weight:700}</style></head>
<body><div><div class="b">Ohr</div><div class="m">This demo is waking up or hit a snag. Give it a moment and try again.</div><a href="/demo" class="c">Reload Demo</a></div></body></html>
"""

# ═══════════════════════════ DEMO (clinician interface) ═══════════════════════════
DEMO = """
<!DOCTYPE html>
<html><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr — Pre-Session Summary</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'DM Sans',sans-serif;background:#1a1a18;color:#e8e6e0;padding:2rem;}
body.light{background:#f4f3ee;color:#2c2c2a;}
.container{max-width:740px;margin:0 auto;}
.controls{position:fixed;top:16px;right:20px;display:flex;gap:8px;z-index:100;}
.btn-ctl{background:#242421;border:2px solid #1D9E75;border-radius:20px;padding:7px 14px;cursor:pointer;font-size:12px;font-weight:700;color:#1D9E75;}
body.light .btn-ctl{background:#fff;border-color:#0F6E56;color:#0F6E56;}
.font-ctl{display:flex;gap:4px;background:#242421;border:2px solid #1D9E75;border-radius:20px;padding:5px 10px;}
body.light .font-ctl{background:#fff;border-color:#0F6E56;}
.fbtn{background:none;border:none;cursor:pointer;color:#1D9E75;font-weight:700;padding:2px 6px;border-radius:6px;}
body.light .fbtn{color:#0F6E56;}
.fbtn.active{background:#1D9E75;color:#fff;}
body.light .fbtn.active{background:#0F6E56;}
.header{display:flex;justify-content:space-between;padding-bottom:14px;border-bottom:2px solid #1D9E75;margin:48px 0 16px;}
.tag{font-size:11px;font-weight:700;color:#1D9E75;text-transform:uppercase;letter-spacing:.1em;}
body.light .tag{color:#0F6E56;}
.pname{font-size:22px;font-weight:700;}
.pmeta{font-size:12px;color:#888780;margin-top:3px;}
.appt{text-align:right;}
.plain{background:#242421;border-left:5px solid #1D9E75;border-radius:0 12px 12px 0;padding:16px 20px;margin-bottom:16px;font-size:17px;font-weight:600;line-height:1.6;}
body.light .plain{background:#fff;box-shadow:0 3px 10px rgba(0,0,0,.07);}
.plain.red{border-left-color:#E24B4A;}.plain.yellow{border-left-color:#EF9F27;}.plain.green{border-left-color:#1D9E75;}
.real-banner{background:rgba(29,158,117,.12);border:1.5px solid #1D9E75;border-radius:10px;padding:10px 16px;margin-bottom:14px;font-size:12px;color:#1D9E75;}
.section{font-size:11px;font-weight:700;color:#888780;text-transform:uppercase;letter-spacing:.08em;margin-bottom:10px;}
.cards{display:flex;flex-direction:column;gap:12px;margin-bottom:16px;}
.card{background:#242421;border-radius:14px;padding:18px 20px;border:1px solid #333331;border-left:5px solid #555;}
body.light .card{background:#fff;border-color:#e8e6e0;box-shadow:0 4px 14px rgba(0,0,0,.09);}
.card.green{border-left-color:#1D9E75;}.card.yellow{border-left-color:#EF9F27;}.card.red{border-left-color:#E24B4A;}
.ctop{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;}
.cname{font-size:14px;font-weight:700;}
.badge{font-size:10px;padding:3px 10px;border-radius:10px;font-weight:700;}
.badge.green{background:#0d2218;color:#1D9E75;border:1.5px solid #0F6E56;}
.badge.yellow{background:#2a1f0e;color:#EF9F27;border:1.5px solid #BA7517;}
.badge.red{background:#3a1a1a;color:#E24B4A;border:1.5px solid #A32D2D;}
body.light .badge.green{background:#e8f8f0;color:#0F6E56;}
body.light .badge.yellow{background:#fef3e2;color:#854F0B;}
body.light .badge.red{background:#fde8e8;color:#C0392B;}
.cval{font-size:28px;font-weight:700;}
.cval.green{color:#1D9E75;}.cval.yellow{color:#EF9F27;}.cval.red{color:#E24B4A;}
body.light .cval.green{color:#0F6E56;}body.light .cval.yellow{color:#BA7517;}body.light .cval.red{color:#C0392B;}
.cbase{font-size:12px;color:#888780;margin-top:4px;}
.med-card{background:#242421;border-radius:14px;padding:18px 20px;border:1px solid #333331;margin-bottom:16px;}
body.light .med-card{background:#fff;border-color:#e8e6e0;box-shadow:0 4px 14px rgba(0,0,0,.09);}
.med-title{font-size:14px;font-weight:700;margin-bottom:10px;}
.med-stat{font-size:24px;font-weight:700;color:#1D9E75;margin-bottom:6px;}
body.light .med-stat{color:#0F6E56;}
.med-sub{font-size:12px;color:#888780;line-height:1.5;}
.timeline{display:flex;gap:3px;margin:12px 0;flex-wrap:wrap;}
.tday{width:20px;height:20px;border-radius:4px;font-size:9px;display:flex;align-items:center;justify-content:center;font-weight:700;}
.tday.taken{background:#0d2218;color:#1D9E75;border:1px solid #0F6E56;}
.tday.missed{background:#3a1a1a;color:#E24B4A;border:1px solid #A32D2D;}
.summary{background:#242421;border-radius:14px;padding:18px 20px;margin-bottom:16px;border:1px solid #333331;font-size:14px;line-height:1.8;white-space:pre-wrap;color:#c8c6c0;}
body.light .summary{background:#fff;border-color:#e8e6e0;color:#2c2c2a;box-shadow:0 4px 14px rgba(0,0,0,.09);}
.footer{display:flex;justify-content:space-between;padding-top:14px;border-top:1.5px solid #333331;font-size:9px;color:#888780;gap:12px;}
body.light .footer{border-top-color:#e8e6e0;}
.form-wrap{margin-top:56px;}
.brand{font-size:36px;font-weight:700;color:#1D9E75;letter-spacing:.06em;text-align:center;}
.tagline{font-size:15px;color:#888780;text-align:center;margin-top:6px;margin-bottom:28px;}
.form-sec{background:#242421;border-radius:16px;padding:28px;border:1px solid #333331;}
body.light .form-sec{background:#fff;box-shadow:0 4px 16px rgba(0,0,0,.09);border:none;}
label{font-size:12px;color:#888780;display:block;margin-bottom:7px;text-transform:uppercase;font-weight:700;}
select,input[type=text]{width:100%;background:#1a1a18;border:1.5px solid #444;border-radius:10px;padding:12px 16px;font-size:15px;margin-bottom:16px;color:#e8e6e0;}
body.light select,body.light input{background:#f4f3ee;border-color:#d3d1c7;color:#2c2c2a;}
.btn{background:#0F6E56;color:#fff;border:none;border-radius:10px;padding:14px 24px;font-size:16px;font-weight:700;cursor:pointer;width:100%;}
.back{display:block;text-align:center;margin-top:18px;color:#1D9E75;font-weight:700;text-decoration:none;}
body.light .back{color:#0F6E56;}
.home{display:inline-block;margin-top:40px;color:#888780;font-size:12px;text-decoration:none;}
</style></head>
<body id="body">
<div class="controls">
  <div class="font-ctl">
    <button class="fbtn" onclick="setFont('sm')" style="font-size:11px">A</button>
    <button class="fbtn active" onclick="setFont('md')" style="font-size:14px">A</button>
    <button class="fbtn" onclick="setFont('lg')" style="font-size:18px">A</button>
  </div>
  <button class="btn-ctl" onclick="tog()"><span id="ticon">☀️</span> <span id="tlbl">Light</span></button>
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
  <div><div class="tag">Pre-Session Behavioral Summary</div><div class="pname">{{ patient_id }}</div><div class="pmeta">Bipolar I · Outpatient · 21-day monitoring period</div></div>
  <div class="appt"><div class="tag">Appointment</div><div style="font-size:14px;font-weight:700">{{ appt_date }}</div><div class="pmeta">{{ clinician }}</div></div>
</div>
{% if real_data %}<div class="real-banner">🔬 <strong>Real passive data</strong> — Apple Watch via Apple Health. Not synthetic.</div>{% endif %}
<div class="plain {{ overall_color }}">{{ plain_english }}</div>
<div class="section">Behavioral Signals — 14 Days vs Individual Baseline</div>
<div class="cards">
  <div class="card {{ sleep_c }}"><div class="ctop"><span class="cname">Average Sleep Time</span><span class="badge {{ sleep_c }}">{{ sleep_lbl }}</span></div><div class="cval {{ sleep_c }}">{{ sleep_avg }} hrs</div><div class="cbase">{{ sleep_pattern_txt }} · Baseline {{ baseline_sleep }} hrs · {{ sleep_pct }}%</div></div>
  <div class="card {{ circ_c }}"><div class="ctop"><span class="cname">Circadian Rhythm</span><span class="badge {{ circ_c }}">{{ circ_lbl }}</span></div><div class="cval {{ circ_c }}">{{ circ_avg }} / 4</div><div class="cbase">Baseline {{ baseline_circ }} / 4 · {{ circ_change }} point change</div></div>
  <div class="card {{ night_c }}"><div class="ctop"><span class="cname">Late Night Usage</span><span class="badge {{ night_c }}">{{ night_lbl }}</span></div><div class="cval {{ night_c }}">{{ night_avg }} min</div><div class="cbase">12am–4am · Baseline {{ baseline_night }} min · {{ night_pct }}%</div></div>
  <div class="card {{ move_c }}"><div class="ctop"><span class="cname">24-Hour Movement</span><span class="badge {{ move_c }}">{{ move_lbl }}</span></div><div class="cval {{ move_c }}">{{ steps_avg }} steps</div><div class="cbase">Baseline {{ baseline_steps }} steps · {{ steps_pct }}%</div></div>
</div>
{% if med_total > 0 %}
<div class="section">Medication Adherence</div>
<div class="med-card">
  <div class="med-title">Medication Adherence — Behavioral Inference</div>
  <div class="med-stat">{{ med_taken }} / {{ med_total }} days</div>
  <div class="timeline">{% for d in med_timeline %}<div class="tday {{ d.status }}" title="Day {{ d.day }}">{{ d.day }}</div>{% endfor %}</div>
  <div class="med-sub">{{ med_note }}</div>
</div>
{% endif %}
<div class="section">AI-Generated Collateral Summary</div>
<div class="summary">{{ summary }}</div>
<div class="footer">
  <div><strong style="color:#1D9E75">OHR</strong><br>Collateral tool only. Not diagnostic. Signals relative to individual baseline.</div>
  <div style="text-align:right">Generated {{ generated_time }}<br>Discovery with five psychiatrists · Rutgers · Texas A&amp;M · UTHealth</div>
</div>
<a href="/demo" class="back">← Generate another summary</a>
{% endif %}
</div>
<script>
function tog(){const b=document.getElementById('body');b.classList.toggle('light');
document.getElementById('tlbl').textContent=b.classList.contains('light')?'Dark':'Light';
document.getElementById('ticon').textContent=b.classList.contains('light')?'🌙':'☀️';}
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
            baseline, recent = df[df["day"] <= 7], df[df["day"] > 7]
        else:
            h = max(1, len(df) // 2)
            baseline, recent = df.iloc[:h], df.iloc[h:]
        if len(recent) == 0:
            recent = df

        # Sleep (consolidated vs fragmented)
        b_sleep = cmean(baseline, "sleep_hours", 7.0)
        r_sleep = cmean(recent, "sleep_hours", 7.0)
        sleep_pct = round(((r_sleep - b_sleep) / max(b_sleep, 0.1)) * 100)
        sleep_c, sleep_lbl = sleep_color(r_sleep)
        if "longest_sleep_block" in df.columns:
            lg = cmean(recent, "longest_sleep_block", r_sleep)
            sleep_pattern_txt = f"Fragmented — longest block {lg:.1f} hrs" if lg < r_sleep * 0.7 else "Consolidated"
        elif "sleep_interrupted" in df.columns:
            sleep_pattern_txt = "Fragmented" if cmean(recent, "sleep_interrupted", 0) > 0.5 else "Consolidated"
        else:
            sleep_pattern_txt = "Consolidated"

        # Circadian
        b_circ = cmean(baseline, "social_rhythm_score", 3.5)
        r_circ = cmean(recent, "social_rhythm_score", 3.5)
        circ_change = round(r_circ - b_circ, 1)
        circ_c, circ_lbl = circadian_color(r_circ, b_circ)

        # Late night
        ncol = ("late_night_usage_minutes" if "late_night_usage_minutes" in df.columns
                else "late_night_steps" if "late_night_steps" in df.columns else None)
        b_night = cmean(baseline, ncol, 0)
        r_night = cmean(recent, ncol, 0)
        night_pct = round(((r_night - b_night) / max(b_night, 1)) * 100)
        night_c, night_lbl = night_color(r_night)

        # Movement
        b_steps = cmean(baseline, "step_count", 0)
        r_steps = cmean(recent, "step_count", 0)
        steps_pct = round(((r_steps - b_steps) / max(b_steps, 1)) * 100)
        move_c, move_lbl = movement_color(steps_pct)

        # Medication (quantified + timeline)
        med_timeline, med_taken, med_total = [], 0, 0
        if "medication_taken" in df.columns:
            for _, row in recent.iterrows():
                day = int(row["day"]) if "day" in recent.columns and pd.notna(row.get("day")) else len(med_timeline) + 1
                med_timeline.append({"day": day, "status": "taken" if row["medication_taken"] == 1 else "missed"})
            med_taken = int((recent["medication_taken"] == 1).sum())
            med_total = len(recent)
        if med_total > 0:
            rate = round(med_taken / med_total * 100)
            med_note = (f"{rate}% adherence over the recent period. Inferred from behavioral routine "
                        "deviation, not confirmed intake. Green = taken, Red = missed.")
        else:
            med_note = ""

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

        summary_text = None
        if client is not None:
            try:
                cd = (f"PATIENT: {patient_id} | Bipolar I | {appt_date} | {clinician}\n"
                      f"BASELINE: Sleep {b_sleep:.1f}h, Circadian {b_circ:.1f}/4, LateNight {b_night:.0f}, Steps {b_steps:.0f}\n"
                      f"RECENT: Sleep {r_sleep:.1f}h ({sleep_pct:+d}%) {sleep_c}, Circadian {r_circ:.1f}/4 ({circ_change:+.1f}) {circ_c}, "
                      f"LateNight {r_night:.0f} ({night_pct:+d}%) {night_c}, Steps {r_steps:.0f} ({steps_pct:+d}%) {move_c}\n"
                      f"MEDICATION: {med_taken}/{med_total} days")
                prompt = ("You are Ohr, a passive behavioral monitoring collateral tool for psychiatrists. "
                          "Generate a concise Pre-Session Behavioral Summary. Doctors know the signals; do not define them. "
                          "State score and indicator only. Never diagnose or recommend actions. Use 'associated with'. Bullet points.\n\n"
                          + cd + "\n\nFormat:\nOVERALL: [phrase]\n\nSIGNALS:\n• Average Sleep Time:\n• Circadian Rhythm:\n"
                          "• Late Night Usage:\n• 24-Hour Movement:\n\nMEDICATION:\n\nCollateral tool only. Signals relative to individual baseline.")
                resp = client.chat.completions.create(model="llama-3.3-70b-versatile",
                                                      messages=[{"role": "user", "content": prompt}],
                                                      temperature=0.3, max_tokens=500)
                summary_text = resp.choices[0].message.content
            except Exception:
                summary_text = None
        if not summary_text:
            summary_text = (
                f"OVERALL: {overall_color.capitalize()} — patterns assessed against individual baseline.\n\n"
                "SIGNALS:\n"
                f"• Average Sleep Time: {r_sleep:.1f} hrs ({sleep_pct:+d}% vs baseline) — {sleep_lbl.lower()}.\n"
                f"• Circadian Rhythm: {r_circ:.1f}/4 ({circ_change:+.1f}) — {circ_lbl.lower()}.\n"
                f"• Late Night Usage: {r_night:.0f} min ({night_pct:+d}%) — {night_lbl.lower()}.\n"
                f"• 24-Hour Movement: {r_steps:.0f} steps ({steps_pct:+d}%) — {move_lbl.lower()}.\n\n"
                f"MEDICATION: {med_taken}/{med_total} days adherence (behavioral inference).\n\n"
                "Collateral tool only. All signals relative to individual baseline.")

        return render_template_string(
            DEMO, summary=summary_text, patient_id=patient_id, clinician=clinician, appt_date=appt_date,
            real_data=real_data, plain_english=plain_english, overall_color=overall_color,
            sleep_avg=round(r_sleep, 1), sleep_pct=f"{sleep_pct:+d}", sleep_c=sleep_c, sleep_lbl=sleep_lbl,
            sleep_pattern_txt=sleep_pattern_txt, baseline_sleep=round(b_sleep, 1),
            circ_avg=round(r_circ, 1), circ_change=f"{circ_change:+.1f}", circ_c=circ_c, circ_lbl=circ_lbl,
            baseline_circ=round(b_circ, 1), night_avg=round(r_night), night_pct=f"{night_pct:+d}",
            night_c=night_c, night_lbl=night_lbl, baseline_night=round(b_night),
            steps_avg=round(r_steps), steps_pct=f"{steps_pct:+d}", move_c=move_c, move_lbl=move_lbl,
            baseline_steps=round(b_steps), med_taken=med_taken, med_total=med_total,
            med_timeline=med_timeline, med_note=med_note,
            generated_time=datetime.now().strftime("%b %d, %Y · %I:%M %p"))
    except Exception:
        traceback.print_exc()
        return render_template_string(ERROR_PAGE), 200


@app.errorhandler(500)
def ie(e):
    return render_template_string(ERROR_PAGE), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
