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

# ── Medical standards (Dr. Merhi, June 21) ──
SLEEP_RED_HIGH, SLEEP_RED_LOW, SLEEP_REC_MIN = 11.0, 4.0, 7.0
NIGHT_GREEN_MAX, NIGHT_YELLOW_MAX = 30, 150


def col_mean(frame, name, default=0.0):
    try:
        if name and name in frame.columns and len(frame) > 0:
            v = frame[name].mean()
            return float(v) if pd.notna(v) else default
    except Exception:
        pass
    return default


def sleep_color(h):
    if h > SLEEP_RED_HIGH or h < SLEEP_RED_LOW:
        return "red", "Outside standard"
    if h < SLEEP_REC_MIN:
        return "yellow", "Below recommended"
    return "green", "Within standard"


def night_color(m):
    if m > NIGHT_YELLOW_MAX:
        return "red", "Elevated"
    if m > NIGHT_GREEN_MAX:
        return "yellow", "Above typical"
    return "green", "Within standard"


def circadian_color(cur, base):
    drop = base - cur
    pct = abs(cur - base) / base * 100 if base else 0
    if drop > 2:
        return "red", "Disrupted"
    if drop > 1 or pct > 50:
        return "yellow", "Change noted"
    return "green", "Stable"


def movement_color(pct):
    if abs(pct) > 50:
        return "yellow", "Change noted"
    return "green", "Within standard"


# ═══════════════════════════ INTRO PAGE (GOLD) ═══════════════════════════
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
.noise{position:fixed;inset:0;z-index:1;opacity:.035;pointer-events:none;
background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");}
.wrap{position:relative;z-index:2;max-width:860px;margin:0 auto;padding:0 28px;}

/* HERO */
.hero{min-height:100vh;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;position:relative;}
