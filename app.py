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


def cmean(frame, name, default=0.0):
    try:
        if name and name in frame.columns and len(frame) > 0:
            v = frame[name].mean()
            return float(v) if pd.notna(v) else default
    except Exception:
        pass
    return default


def series(frame, name):
    try:
        if name in frame.columns:
            return [float(x) for x in frame[name].tolist() if pd.notna(x)]
    except Exception:
        pass
    return []


def nights(recent, col, unit="", fmt="{:.1f}"):
    out = []
    if col and col in recent.columns:
        rows = recent.tail(10)
        for _, r in rows.iterrows():
            try:
                d = int(r["day"]) if "day" in recent.columns and pd.notna(r.get("day")) else len(out) + 1
                v = r[col]
                val = (fmt.format(float(v)) + unit) if pd.notna(v) else "—"
            except Exception:
                d, val = len(out) + 1, "—"
            out.append({"label": f"Day {d}", "val": val})
    return out


def bars_html(recent_vals, baseline_mean, higher_is_concern=True):
    """Build 10 mini-bars scaled to the series max, colored baseline(teal) vs recent deviation."""
    vals = recent_vals[-10:] if len(recent_vals) >= 10 else recent_vals
    if not vals:
        vals = [baseline_mean]
    mx = max(vals + [baseline_mean, 0.1])
    out = []
    for v in vals:
        h = max(8, round(v / mx * 100))
        if baseline_mean > 0:
            dev = (v - baseline_mean) / baseline_mean
        else:
            dev = 0
        over = dev if higher_is_concern else -dev
        if over > 0.4:
            color = "#E24B4A"
        elif over > 0.15:
            color = "#EF9F27"
        else:
            color = "#1D9E75;opacity:.5"
        out.append(f'<div class="bar" style="height:{h}%;background:{color}"></div>')
    return "".join(out)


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
    <p class="p">Ohr watches that gap — not by asking the patient to do more, but by reading the signal already on their phone and wearable, always against the patient's own individual baseline.</p>
  </section>
  <section class="section reveal">
    <div class="kicker">How It Works</div>
    <div class="h2">Baseline. Track. <em>Translate.</em></div>
    <div class="flow">
      <div class="step"><div class="num">01</div><h3>Individual Baseline</h3><p>Built from the patient's existing Apple Health or Google Fit history — useful on day one, not after weeks.</p></div>
      <div class="step"><div class="num">02</div><h3>Continuous Tracking</h3><p>Sleep, social rhythm, late-night activity and movement, measured against that personal baseline.</p></div>
      <div class="step"><div class="num">03</div><h3>One-Page Summary</h3><p>Translated into a clinician-ready read — objective signals, 90 seconds before each session.</p></div>
    </div>
  </section>
  <section class="section reveal">
    <div class="kicker">What Ohr Reads</div>
    <div class="h2">Signals a clinician can trust <em>without interpreting.</em></div>
    <div class="sigrow">
      <div class="sig"><div class="ic">&#127769;</div><div><h4>Sleep Duration</h4><p>Average sleep over the monitoring window vs. the patient's baseline — the single strongest early signal.</p></div></div>
      <div class="sig"><div class="ic">&#128241;</div><div><h4>Phone Activity</h4><p>Late-night usage between midnight and 4am — a proxy for nocturnal restlessness.</p></div></div>
      <div class="sig"><div class="ic">&#128099;</div><div><h4>Mobility / Movement</h4><p>Daily step patterns relative to the patient's own norm.</p></div></div>
      <div class="sig"><div class="ic">&#128336;</div><div><h4>Social Rhythm</h4><p>Sleep/wake timing consistency against baseline.</p></div></div>
    </div>
  </section>
  <section class="section reveal">
    <div class="kicker">Clinical Validation</div>
    <div class="h2">Shaped by <em>five psychiatrists.</em></div>
    <p class="p">Every design choice — the objectivity standard, the baseline framing, the collateral-tool positioning — came from clinical discovery, not assumption. Across two states and three institutions.</p>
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
    <div class="disc">Research prototype. Clinical decision-support only — not a diagnostic tool. Demo runs on synthetic patient data.</div>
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

# ═══════════════════════════ DEMO — v3 clinical layout, live-generated ═══════════════════════════
DEMO_FORM = """
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr — Pre-Session Summary</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box;}
body{font-family:'DM Sans',sans-serif;background:#1a1a18;color:#e8e6e0;padding:2rem;min-height:100vh;}
.form-wrap{max-width:460px;margin:56px auto 0;}
.brand{font-size:40px;font-weight:700;color:#1D9E75;letter-spacing:.06em;text-align:center;}
.tagline{font-size:15px;color:#888780;text-align:center;margin-top:6px;margin-bottom:28px;}
.form-sec{background:#242421;border-radius:16px;padding:28px;border:1px solid #333331;}
label{font-size:12px;color:#888780;display:block;margin-bottom:7px;text-transform:uppercase;font-weight:700;}
select,input[type=text]{width:100%;background:#1a1a18;border:1.5px solid #444;border-radius:10px;padding:12px 16px;font-size:15px;margin-bottom:16px;color:#e8e6e0;}
.btn{background:#0F6E56;color:#fff;border:none;border-radius:10px;padding:14px 24px;font-size:16px;font-weight:700;cursor:pointer;width:100%;}
.home{display:block;text-align:center;margin-top:34px;color:#888780;font-size:12px;text-decoration:none;}
</style></head>
<body>
<div class="form-wrap">
  <div class="brand">OHR</div>
  <div class="tagline">Pre-Session Behavioral Summary</div>
  <div class="form-sec">
    <form method="POST" action="/demo">
      <label>Patient File</label>
      <select name="patient_file">
        <option value="ohr_synthetic_patient_001.csv">Patient 001 — Manic Episode (Synthetic)</option>
        <option value="ohr_synthetic_patient_002_depressive.csv">Patient 002 — Depressive Episode (Synthetic)</option>
        <option value="ohr_real_patient_laura.csv">Patient 003 — Real Apple Watch Data (Proof of Concept)</option>
      </select>
      <label>Patient</label>
      <input type="text" name="patient_id" value="James R. — Patient #OHR-0042">
      <label>Clinician</label>
      <input type="text" name="clinician" value="Dr. N. Hussain · Rutgers Psychiatry">
      <label>Appointment</label>
      <input type="text" name="appt_date" value="Dec 15, 2026 · 11:00 AM">
      <button type="submit" class="btn">Generate Summary</button>
    </form>
  </div>
  <a href="/" class="home">← Back to overview</a>
</div>
</body></html>
"""

DEMO_RESULT = """
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ohr — Pre-Session Summary</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'DM Sans',sans-serif;background:#111110;padding:2rem;}
.wrap{background:#1a1a18;border-radius:12px;padding:22px;color:#e8e6e0;max-width:700px;margin:0 auto}
.hdr{display:flex;justify-content:space-between;align-items:flex-start;padding-bottom:14px;border-bottom:0.5px solid #333331;margin-bottom:14px}
.orh-tag{font-size:10px;font-weight:600;color:#1D9E75;text-transform:uppercase;letter-spacing:.1em;margin-bottom:4px}
.pname{font-size:22px;font-weight:700;color:#f0ede6}
.pmeta{font-size:11px;color:#888780;margin-top:3px}
.hr{text-align:right}
.appt-lbl{font-size:10px;color:#1D9E75;text-transform:uppercase;letter-spacing:.08em;margin-bottom:3px}
.appt-date{font-size:13px;font-weight:600;color:#f0ede6}
.appt-dr{font-size:11px;color:#888780;margin-top:2px}
.alertbox{border-radius:8px;padding:12px 14px;margin-bottom:14px;display:flex;gap:12px;align-items:flex-start}
.alertbox.amber{background:#2a1f0e;border:0.5px solid #BA7517}
.alertbox.red{background:#2a1212;border:0.5px solid #A32D2D}
.alertbox.teal{background:#0d2218;border:0.5px solid #0F6E56}
.alert-main{flex:1}
.alert-title{font-size:14px;font-weight:700;margin-bottom:4px}
.alertbox.amber .alert-title{color:#EF9F27}.alertbox.red .alert-title{color:#E24B4A}.alertbox.teal .alert-title{color:#1D9E75}
.alert-body{font-size:13px;color:#c4a05a;line-height:1.6}
.alertbox.teal .alert-body{color:#8fcdб4;color:#7fc3a6}
.alert-confidence{text-align:right;flex-shrink:0}
.conf-lbl{font-size:9px;color:#888780;text-transform:uppercase;letter-spacing:.06em;margin-bottom:2px}
.conf-val{font-size:13px;font-weight:600;color:#EF9F27}
.conf-sub{font-size:9px;color:#888780;margin-top:2px;max-width:90px;line-height:1.3}
.statrow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-bottom:14px}
.scard{background:#242421;border:0.5px solid #333331;border-radius:8px;padding:10px 12px}
.scard-lbl{font-size:10px;color:#888780;text-transform:uppercase;letter-spacing:.06em;margin-bottom:4px}
.scard-val{font-size:16px;font-weight:700}
.scard-sub{font-size:9px;color:#888780;margin-top:2px;line-height:1.3}
.c-amber{color:#EF9F27}.c-red{color:#E24B4A}.c-teal{color:#1D9E75}.c-light{color:#e8e6e0}
.sec-lbl{font-size:9px;font-weight:600;color:#888780;text-transform:uppercase;letter-spacing:.1em;margin-bottom:8px;display:flex;align-items:center;justify-content:space-between}
.legend{display:flex;gap:12px}
.leg-item{display:flex;align-items:center;gap:4px;font-size:9px;color:#888780}
.leg-dot{width:6px;height:6px;border-radius:50%}
.signals-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:16px}
.sig-card{background:#242421;border:0.5px solid #333331;border-radius:10px;padding:0;perspective:1000px;cursor:pointer;min-height:200px}
.flip-inner{position:relative;width:100%;min-height:200px;transition:transform .5s;transform-style:preserve-3d}
.sig-card.flipped .flip-inner{transform:rotateY(180deg)}
.flip-face{position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;padding:16px 18px}
.flip-back{transform:rotateY(180deg);overflow-y:auto}
.flip-hint{position:absolute;bottom:6px;right:9px;font-size:8px;color:#5f5e5a;letter-spacing:.04em}
.back-ttl{font-size:12px;font-weight:700;color:#1D9E75;text-transform:uppercase;letter-spacing:.06em;margin-bottom:8px}
.nnight{display:flex;justify-content:space-between;font-size:11px;color:#aaa8a0;padding:2px 0;border-bottom:0.5px solid #2a2a28}
.nnight b{color:#e8e6e0;font-weight:500}
.p2note{font-size:8.5px;color:#C9963A;margin-top:6px;line-height:1.4;font-style:italic}
.sig-hdr{display:flex;align-items:center;justify-content:space-between;margin-bottom:8px}
.sig-name{font-size:15px;font-weight:700;color:#f0ede6}
.sig-badge{font-size:11px;padding:3px 11px;border-radius:10px;font-weight:700}
.b-red{background:#3a1a1a;color:#E24B4A;border:0.5px solid #A32D2D}
.b-amber{background:#2a1f0e;color:#EF9F27;border:0.5px solid #BA7517}
.b-teal{background:#0d2218;color:#1D9E75;border:0.5px solid #0F6E56}
.bars{display:flex;align-items:flex-end;gap:3px;height:40px;margin-bottom:10px}
.bar{border-radius:1px;flex:1;min-height:2px}
.sig-stats{display:flex;justify-content:space-between;align-items:baseline}
.sig-main{font-size:22px;font-weight:700;color:#f0ede6}
.sig-base{font-size:11px;color:#888780}
.sig-note{font-size:11px;color:#9a9890;margin-top:6px;line-height:1.5}
.sig-note span{color:#aaa8a0}
.med-row{background:#242421;border:0.5px solid #333331;border-radius:8px;padding:10px 12px;margin-bottom:6px;display:flex;align-items:flex-start;gap:10px}
.med-dot{width:8px;height:8px;border-radius:50%;flex-shrink:0;margin-top:4px}
.med-info{flex:1}
.med-name{font-size:12px;font-weight:600;color:#e8e6e0}
.med-note{font-size:10px;color:#888780;margin-top:2px;line-height:1.4}
.med-right{text-align:right;flex-shrink:0}
.med-status{font-size:11px;font-weight:600}
.focus-row{background:#242421;border:0.5px solid #333331;border-radius:8px;padding:9px 12px;margin-bottom:5px;display:flex;align-items:center;gap:10px}
.focus-tag{width:18px;height:18px;border-radius:50%;background:#0d2218;border:0.5px solid #0F6E56;display:flex;align-items:center;justify-content:center;font-size:9px;font-weight:600;color:#1D9E75;flex-shrink:0}
.focus-txt{font-size:13px;color:#d0cec8;line-height:1.5;flex:1;font-weight:500}
.focus-signal{font-size:9px;flex-shrink:0}
.summary-box{background:#242421;border:0.5px solid #333331;border-radius:8px;padding:14px;margin:14px 0;white-space:pre-wrap;font-size:12px;color:#c8c6c0;line-height:1.7}
.ftr{display:flex;justify-content:space-between;align-items:flex-end;padding-top:12px;border-top:0.5px solid #333331;margin-top:4px}
.ftr-brand{font-size:12px;font-weight:600;color:#1D9E75;letter-spacing:.08em}
.ftr-disc{font-size:8px;color:#666663;margin-top:2px;line-height:1.4;max-width:300px}
.ftr-right{text-align:right;font-size:9px;color:#666663;line-height:1.5}
.back{display:block;text-align:center;margin:18px auto 0;color:#1D9E75;font-weight:600;text-decoration:none;font-size:12px;max-width:700px}
</style></head>
<body>
<div class="wrap">
  <div class="hdr">
    <div>
      <div class="orh-tag">Pre-Session Behavioral Summary</div>
      <div class="pname">{{ patient_id }}</div>
      <div class="pmeta">Bipolar I Disorder &nbsp;·&nbsp; Outpatient &nbsp;·&nbsp; Monitoring period: 21 days</div>
    </div>
    <div class="hr">
      <div class="appt-lbl">Appointment</div>
      <div class="appt-date">{{ appt_date }}</div>
      <div class="appt-dr">{{ clinician }}</div>
    </div>
  </div>

  {% if real_data %}<div style="background:rgba(201,150,58,.12);border:1px solid #C9963A;border-radius:8px;padding:10px 14px;margin-bottom:14px;font-size:12px;color:#E8BA6A;font-weight:600">&#128300; Real Apple Watch data via Apple Health — not synthetic. Sleep = actual sleep stages (Core/Deep/REM); late-night = movement in steps. Phone screen time &amp; social rhythm arrive in Phase 2.</div>{% endif %}
  <div class="alertbox {{ alert_tone }}">
    <div class="alert-main">
      <div class="alert-title">{{ alert_title }}</div>
      <div class="alert-body">{{ alert_body }}</div>
    </div>
    <div class="alert-confidence">
      <div class="conf-lbl">Alert confidence</div>
      <div class="conf-val">{{ confidence }}</div>
      <div class="conf-sub">Based on signal agreement</div>
    </div>
  </div>

  <div class="statrow">
    <div class="scard"><div class="scard-lbl">Overall trend</div><div class="scard-val {{ trend_c }}">{{ overall_trend }}</div><div class="scard-sub">vs. patient baseline</div></div>
    <div class="scard"><div class="scard-lbl">Monitoring window</div><div class="scard-val c-light">21 days</div><div class="scard-sub">Baseline: days 1–7</div></div>
    {% if real_data %}<div class="scard"><div class="scard-lbl">Data source</div><div class="scard-val c-amber">Real</div><div class="scard-sub">Apple Watch export</div></div>{% else %}<div class="scard"><div class="scard-lbl">Medication signal</div><div class="scard-val {{ med_c }}">{{ med_status }}</div><div class="scard-sub">Behavioral inference</div></div>{% endif %}
    <div class="scard"><div class="scard-lbl">Signals flagged</div><div class="scard-val c-light">{{ flagged }} / 4</div><div class="scard-sub">deviating from baseline</div></div>
  </div>

  <div class="sec-lbl">Behavioral signals — recent vs. patient baseline
    <div class="legend">
      <div class="leg-item"><div class="leg-dot" style="background:#1D9E75"></div>Within baseline</div>
      <div class="leg-item"><div class="leg-dot" style="background:#EF9F27"></div>Change</div>
      <div class="leg-item"><div class="leg-dot" style="background:#E24B4A"></div>Significant</div>
    </div>
  </div>
  <div class="signals-grid">
    {% for s in signals %}
    <div class="sig-card" onclick="this.classList.toggle('flipped')">
      <div class="flip-inner">
        <div class="flip-face flip-front">
          <div class="sig-hdr"><span class="sig-name">{{ s.name }}</span><span class="sig-badge b-{{ s.c }}">{{ s.badge }}</span></div>
          <div class="bars">{{ s.bars|safe }}</div>
          <div class="sig-stats"><span class="sig-main {{ s.cc }}">{{ s.main }}</span><span class="sig-base">{{ s.base }}</span></div>
          <div class="sig-note">{{ s.note|safe }}</div>
          <div class="flip-hint">tap for detail &#8635;</div>
        </div>
        <div class="flip-face flip-back">
          <div class="back-ttl">{{ s.name }} — night by night</div>
          {% for n in s.nights %}<div class="nnight"><span>{{ n.label }}</span><b>{{ n.val }}</b></div>{% endfor %}
          <div class="p2note">{{ s.p2 }}</div>
          <div class="flip-hint">tap to return &#8634;</div>
        </div>
      </div>
    </div>
    {% endfor %}
  </div>

  {% if show_med %}
  <div class="sec-lbl">Medication adherence signal</div>
  <div class="med-row">
    <div class="med-dot" style="background:{{ med_dot }}"></div>
    <div class="med-info">
      <div class="med-name">Medication Adherence — Behavioral Inference</div>
      <div class="med-note">{{ med_note }}</div>
    </div>
    <div class="med-right"><div class="med-status {{ med_c }}">{{ med_status }}</div></div>
  </div>
  {% endif %}
  {% if real_data %}
  <div class="med-row" style="opacity:.75">
    <div class="med-dot" style="background:#C9963A"></div>
    <div class="med-info">
      <div class="med-name">Phone Activity — Phase 2</div>
      <div class="med-note">Screen-time data is not included in the Apple Health export. Specific app usage and timestamps arrive with the Screen Time API integration in Phase 2.</div>
    </div>
    <div class="med-right"><div class="med-status c-amber">Phase 2</div></div>
  </div>
  {% endif %}

  <div class="sec-lbl" style="margin-top:14px">Signals warranting clinical attention today</div>
  {% for f in focus %}
  <div class="focus-row"><div class="focus-tag">{{ loop.index }}</div><div class="focus-txt">{{ f.txt }}</div><div class="focus-signal {{ f.c }}">{{ f.tag }}</div></div>
  {% endfor %}

  <div class="ftr">
    <div>
      <div class="ftr-brand">OHR</div>
      <div class="ftr-disc">Clinical decision-support only. Not a diagnostic tool. All signals are relative to this patient's individual baseline. Clinician judgment supersedes all outputs.</div>
    </div>
    <div class="ftr-right">Generated {{ generated_time }}<br>Discovery with five psychiatrists · Rutgers · Texas A&amp;M · UTHealth</div>
  </div>
</div>
<a href="/demo" class="back">← Generate another summary</a>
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
        return render_template_string(DEMO_FORM)
    try:
        patient_file = request.form.get("patient_file", "ohr_synthetic_patient_001.csv")
        patient_id = request.form.get("patient_id", "Patient")
        clinician = request.form.get("clinician", "")
        appt_date = request.form.get("appt_date", "")

        path = os.path.join(BASE_DIR, patient_file)
        if not os.path.exists(path):
            return render_template_string(ERROR_PAGE), 200
        df = pd.read_csv(path)
        real_data = (patient_file == "ohr_real_patient_laura.csv")

        if "day" in df.columns:
            baseline, recent = df[df["day"] <= 7], df[df["day"] > 7]
        else:
            h = max(1, len(df) // 2)
            baseline, recent = df.iloc[:h], df.iloc[h:]
        if len(recent) == 0:
            recent = df

        tones = {"red": "c-red", "amber": "c-amber", "teal": "c-teal"}

        # ---- SLEEP ----
        b_sleep = cmean(baseline, "sleep_hours", 7.0)
        r_sleep = cmean(recent, "sleep_hours", 7.0)
        sleep_pct = round(((r_sleep - b_sleep) / max(b_sleep, 0.1)) * 100)
        if sleep_pct <= -25:
            sleep_c, sleep_badge = "red", "High concern"
        elif abs(sleep_pct) >= 12:
            sleep_c, sleep_badge = "amber", "Change"
        else:
            sleep_c, sleep_badge = "teal", "Within baseline"
        sleep_sig = {
            "name": "Sleep duration", "c": sleep_c, "cc": tones[sleep_c], "badge": sleep_badge,
            "bars": bars_html(series(recent, "sleep_hours"), b_sleep, higher_is_concern=False),
            "main": f"{r_sleep:.1f} hrs", "base": f"baseline {b_sleep:.1f} hrs",
            "note": f'<span>{sleep_pct:+d}% vs baseline</span> &nbsp;·&nbsp; averaged over recent window',
            "nights": nights(recent, "sleep_hours", " h", "{:.1f}"),
            "p2": "Phase 2: per-night sleep-stage timestamps (onset / waking clock times) via Oura & Apple HealthKit.",
        }

        # ---- PHONE / LATE-NIGHT ----
        ncol = ("late_night_usage_minutes" if "late_night_usage_minutes" in df.columns
                else "late_night_steps" if "late_night_steps" in df.columns else None)
        b_night = cmean(baseline, ncol, 0)
        r_night = cmean(recent, ncol, 0)
        night_pct = round(((r_night - b_night) / max(b_night, 1)) * 100)
        if night_pct >= 60:
            night_c, night_badge = "red", "High concern"
        elif night_pct >= 25:
            night_c, night_badge = "amber", "Elevated"
        else:
            night_c, night_badge = "teal", "Within baseline"
        night_sig = {
            "name": "Phone activity", "c": night_c, "cc": tones[night_c], "badge": night_badge,
            "bars": bars_html(series(recent, ncol) if ncol else [], b_night, higher_is_concern=True),
            "main": f"{r_night:.0f} min", "base": f"baseline {b_night:.0f} min",
            "note": f'Late-night usage (12am–4am) &nbsp;·&nbsp; <span>{night_pct:+d}% vs baseline</span>',
            "nights": nights(recent, ncol, " m", "{:.0f}") if ncol else [],
            "p2": "Phase 2: specific app usage and exact timestamps of late-night activity.",
        }

        # ---- MOBILITY ----
        b_steps = cmean(baseline, "step_count", 0)
        r_steps = cmean(recent, "step_count", 0)
        steps_pct = round(((r_steps - b_steps) / max(b_steps, 1)) * 100)
        if abs(steps_pct) >= 50:
            steps_c, steps_badge = "red", "High concern"
        elif abs(steps_pct) >= 25:
            steps_c, steps_badge = "amber", "Elevated"
        else:
            steps_c, steps_badge = "teal", "Within baseline"
        steps_sig = {
            "name": "Mobility / movement", "c": steps_c, "cc": tones[steps_c], "badge": steps_badge,
            "bars": bars_html(series(recent, "step_count"), b_steps, higher_is_concern=True),
            "main": f"{steps_pct:+d}%", "base": f"baseline {b_steps:.0f}/day",
            "note": f'Daily step count &nbsp;·&nbsp; <span>{r_steps:.0f} steps recent avg</span>',
            "nights": nights(recent, "step_count", "", "{:.0f}"),
            "p2": "Phase 2: hourly movement distribution to flag nighttime pacing vs. daytime activity.",
        }

        # ---- SOCIAL RHYTHM ----
        b_soc = cmean(baseline, "social_rhythm_score", 3.5)
        r_soc = cmean(recent, "social_rhythm_score", 3.5)
        soc_chg = round(r_soc - b_soc, 1)
        if soc_chg <= -2:
            soc_c, soc_badge = "red", "Disrupted"
        elif soc_chg <= -1:
            soc_c, soc_badge = "amber", "Disrupted"
        else:
            soc_c, soc_badge = "teal", "Stable"
        soc_sig = {
            "name": "Social rhythm", "c": soc_c, "cc": tones[soc_c], "badge": soc_badge,
            "bars": bars_html(series(recent, "social_rhythm_score"), b_soc, higher_is_concern=False),
            "main": f"{r_soc:.1f}/4", "base": f"baseline {b_soc:.1f}/4",
            "note": f'Routine consistency &nbsp;·&nbsp; <span>{soc_chg:+.1f} point change</span>',
            "nights": nights(recent, "social_rhythm_score", "/4", "{:.0f}"),
            "p2": "Phase 2: sleep/wake clock-time shift tracking against the patient's established rhythm.",
        }

        if real_data:
            signals = [sleep_sig, steps_sig, night_sig]
        else:
            signals = [sleep_sig, night_sig, steps_sig, soc_sig]
        flagged = sum(1 for s in signals if s["c"] in ("red", "amber"))

        # ---- MEDICATION (behavioral inference from routine deviation) ----
        med_missed = 0
        med_total = 0
        show_med = (not real_data) and ("medication_taken" in recent.columns)
        if "medication_taken" in recent.columns and not real_data:
            med_missed = int((recent["medication_taken"] == 0).sum())
            med_total = len(recent)
        if (not real_data) and (med_missed >= 3 or flagged >= 3):
            med_status, med_c, med_dot = "Possible gap", "c-red", "#E24B4A"
            med_note = ("Behavioral routine shift consistent with what is typically seen during "
                        "medication non-adherence. Behavioral inference only — confirm with patient.")
        else:
            med_status, med_c, med_dot = "No signal", "c-teal", "#1D9E75"
            med_note = ("No behavioral routine shift associated with adherence disruption at this time. "
                        "Behavioral inference only — not confirmed intake.")

        # ---- OVERALL + ALERT ----
        first = patient_id.split()[0] if patient_id else "Patient"
        reds = sum(1 for s in signals if s["c"] == "red")
        is_dep = sleep_pct > 12 and steps_pct < -20
        is_manic = sleep_pct < -15 and (night_pct > 40 or steps_pct > 25)
        if is_manic:
            overall_trend, trend_c, confidence = "Elevated", "c-red", "Medium–High"
            alert_tone, alert_title = "red", "Clinical alert — review recommended"
            alert_body = (f"Pattern consistent with a possible manic shift. Sleep {abs(sleep_pct)}% below baseline; "
                          f"late-night activity and movement elevated against this patient's own norm.")
        elif is_dep:
            overall_trend, trend_c, confidence = "Depressive pattern", "c-amber", "Medium"
            alert_tone, alert_title = "amber", "Clinical alert — review recommended"
            alert_body = (f"Pattern consistent with a possible depressive shift. Sleep {sleep_pct}% above baseline; "
                          f"mobility and routine reduced against this patient's own norm.")
        elif flagged >= 2:
            overall_trend, trend_c, confidence = "Elevated", "c-amber", "Medium"
            alert_tone, alert_title = "amber", "Behavioral change — review recommended"
            alert_body = "Multiple behavioral signals have shifted from this patient's individual baseline."
        else:
            overall_trend, trend_c, confidence = "Stable", "c-teal", "Low"
            alert_tone, alert_title = "teal", "No significant change from baseline"
            alert_body = f"{first}'s behavioral patterns are within their normal range since the last visit."

        # ---- FOCUS LIST (built from flagged signals) ----
        focus = []
        if sleep_c != "teal":
            focus.append({"txt": f"Sleep {('reduced' if sleep_pct<0 else 'increased')} {abs(sleep_pct)}% vs baseline "
                                 f"({r_sleep:.1f} hrs vs {b_sleep:.1f} hr baseline).",
                          "tag": sleep_badge, "c": tones[sleep_c]})
        if night_c != "teal":
            focus.append({"txt": f"Late-night phone activity {night_pct:+d}% vs baseline — possible proxy for "
                                 "nocturnal restlessness or reduced need for sleep.",
                          "tag": night_badge, "c": tones[night_c]})
        if steps_c != "teal":
            focus.append({"txt": f"Movement {steps_pct:+d}% vs baseline — consistent with a change in "
                                 "goal-directed activity.", "tag": steps_badge, "c": tones[steps_c]})
        if soc_c != "teal":
            focus.append({"txt": f"Social rhythm shifted {soc_chg:+.1f} points — routine timing less consistent "
                                 "with baseline.", "tag": soc_badge, "c": tones[soc_c]})
        if real_data:
            focus.append({"txt": "Context: subject is a university student — low step days may reflect study days "
                                 "spent in the dorm. All signals relative to this individual's personal baseline.",
                          "tag": "Context", "c": "c-teal"})
        if not focus:
            focus.append({"txt": f"All signals within {first}'s individual baseline. No notable deviations "
                                 "from baseline in this window.", "tag": "Stable", "c": "c-teal"})

        # ---- AI SUMMARY (fallback deterministic) ----
        summary = None
        if client is not None:
            try:
                cd = (f"PATIENT {patient_id} | Bipolar I | {appt_date} | {clinician}\n"
                      f"Sleep {r_sleep:.1f}h ({sleep_pct:+d}% vs baseline {b_sleep:.1f}) [{sleep_c}]; "
                      f"Late-night {r_night:.0f} ({night_pct:+d}%) [{night_c}]; "
                      f"Movement {steps_pct:+d}% [{steps_c}]; "
                      f"Social rhythm {r_soc:.1f}/4 ({soc_chg:+.1f}) [{soc_c}]; "
                      f"Medication {med_status}.")
                prompt = ("You are Ohr, a passive behavioral monitoring collateral tool for psychiatrists. "
                          "All signals are relative to the patient's INDIVIDUAL BASELINE, never population or medical norms. "
                          "Doctors know the signals; do not define them. State score and status only. Never diagnose or "
                          "recommend actions. Use 'associated with'. Concise bullets.\n\n" + cd +
                          "\n\nOVERALL: [phrase]\nSIGNALS: one bullet each for sleep, late-night, movement, social rhythm\n"
                          "MEDICATION: one bullet, behavioral inference\nCollateral tool only; relative to individual baseline.")
                resp = client.chat.completions.create(model="llama-3.3-70b-versatile",
                                                      messages=[{"role": "user", "content": prompt}],
                                                      temperature=0.3, max_tokens=450)
                summary = resp.choices[0].message.content
            except Exception:
                summary = None
        if not summary:
            summary = (f"OVERALL PATTERN: {overall_trend} — all signals relative to {first}'s individual baseline.\n\n"
                       f"• Sleep duration: {r_sleep:.1f} hrs ({sleep_pct:+d}% vs baseline) — {sleep_badge.lower()}.\n"
                       f"• Phone activity: {r_night:.0f} min late-night ({night_pct:+d}%) — {night_badge.lower()}.\n"
                       f"• Mobility: {steps_pct:+d}% vs baseline — {steps_badge.lower()}.\n"
                       f"• Social rhythm: {r_soc:.1f}/4 ({soc_chg:+.1f}) — {soc_badge.lower()}.\n\n"
                       f"MEDICATION: {med_status} — behavioral inference from routine deviation, not confirmed intake.\n\n"
                       "Collateral tool only. All signals relative to this patient's individual baseline.")

        return render_template_string(
            DEMO_RESULT, patient_id=patient_id, clinician=clinician, appt_date=appt_date,
            alert_tone=alert_tone, alert_title=alert_title, alert_body=alert_body, confidence=confidence,
            overall_trend=overall_trend, trend_c=trend_c, med_status=med_status, med_c=med_c,
            med_dot=med_dot, med_note=med_note, flagged=flagged, signals=signals, focus=focus,
            real_data=real_data, show_med=show_med,
            generated_time=datetime.now().strftime("%b %d, %Y · %I:%M %p"))
    except Exception:
        traceback.print_exc()
        return render_template_string(ERROR_PAGE), 200


@app.errorhandler(500)
def ie(e):
    return render_template_string(ERROR_PAGE), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
