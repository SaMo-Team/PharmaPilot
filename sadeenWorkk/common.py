
from __future__ import annotations

import base64
import html as _html
import sys
from pathlib import Path
from contextlib import contextmanager

import streamlit as st

# Add the project root to Python's import path.
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pharmapilot_agent import config, store


DEMO_USERS = {
    "Sara": {
        "username": "sara",
        "role": "qa_manager",
    },
    "Omar": {
        "username": "omar",
        "role": "qc_supervisor",
    },
    "Lina": {
        "username": "lina",
        "role": "procurement",
    },
    "Yousef": {
        "username": "yousef",
        "role": "rnd_lead",
    },
    "Planner": {
        "username": "planner",
        "role": "planner",
    },
}


ROLE_LABELS = {
    "qa_manager": "QA Manager",
    "qc_supervisor": "QC Supervisor",
    "procurement": "Procurement",
    "rnd_lead": "R&D Lead",
    "planner": "Planner",
    "admin": "Administrator",
}


ASSETS_DIR = Path(__file__).resolve().parent / "assets"

# Status → chip colour. One mapping so every page speaks the same visual language.
STATUS_KIND = {
    "pending": "warn", "queued": "warn", "running": "warn", "unknown": "muted",
    "approved": "info", "done": "ok", "executed": "ok", "sent": "ok",
    "processed": "ok", "complete": "ok", "success": "ok",
    "rejected": "bad", "failed": "bad", "error": "bad", "stopped": "bad",
}

_CSS = """
<style>
:root{--pp-ice:#BFEFFF;--pp-cyan:#42D5FF;--pp-blue:#168BD4;--pp-navy:#071D3B;--pp-text:#E8F7FF;--pp-muted:#9CC9E0;
--pp-glass:linear-gradient(145deg,rgba(218,243,255,.16),rgba(116,190,235,.07));--pp-line:rgba(211,241,255,.24);}
html,body,[data-testid="stAppViewContainer"],.stApp{color:var(--pp-text);}
[data-testid="stAppViewContainer"]{
 background-image:linear-gradient(100deg,rgba(4,20,45,.95) 0%,rgba(5,35,69,.86) 45%,rgba(5,39,75,.72) 100%),url('data:image/jpeg;base64,__BG__');
 background-size:cover;background-position:center;background-attachment:fixed;}
[data-testid="stMain"],[data-testid="stHeader"]{background:transparent!important;}
[data-testid="stToolbar"],[data-testid="stDecoration"],#MainMenu,footer{visibility:hidden;height:0;}
/* keep the "open sidebar" arrow visible: it sits inside the hidden toolbar */
[data-testid="stExpandSidebarButton"]{visibility:visible!important;}
.block-container{padding-top:1.6rem!important;padding-bottom:3rem!important;max-width:1400px;}

/* Sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,rgba(4,20,45,.97),rgba(8,40,76,.95));border-right:1px solid var(--pp-line);}
[data-testid="stSidebar"] *{color:#E1F5FF;}
[data-testid="stSidebarNav"] a{border-radius:12px;margin:2px 0;}
[data-testid="stSidebarNav"] a:hover{background:rgba(66,213,255,.12);}
[data-testid="stSidebarNav"] a[aria-current="page"]{background:linear-gradient(110deg,#DDF8FF,#5CD9FF);}
[data-testid="stSidebarNav"] a[aria-current="page"] *{color:#062849!important;font-weight:800;}
.pp-side-brand{display:flex;align-items:center;gap:11px;margin:6px 0 4px;font-size:19px;font-weight:900;letter-spacing:-.5px;}
.pp-brandmark{width:36px;height:36px;display:grid;place-items:center;border-radius:12px;color:#06284B;font-size:20px;background:linear-gradient(145deg,#DDF9FF,#55D7FF);box-shadow:0 0 22px rgba(66,213,255,.45);}
.pp-side-user{padding:12px 14px;border-radius:16px;margin:10px 0;background:var(--pp-glass);border:1px solid var(--pp-line);font-size:12px;line-height:1.7;color:var(--pp-muted);}
.pp-side-user b{display:block;color:#fff;font-size:14px;}

/* Typography */
.stApp h1,.stApp h2,.stApp h3,.stApp h4{color:#F4FBFF;letter-spacing:-.4px;}
.stApp p,.stApp label,.stApp li,.stApp span{color:inherit;}
[data-testid="stCaptionContainer"],.stApp small{color:var(--pp-muted)!important;}
hr{border-color:rgba(218,241,255,.15)!important;}
a{color:#79DFFF;}

/* Page header */
.pp-header{margin:2px 0 22px;}
.pp-kicker{color:#79DFFF;font-size:11px;font-weight:900;letter-spacing:3px;text-transform:uppercase;}
.pp-title{color:#F5FBFF;font-size:clamp(30px,4vw,46px);font-weight:900;letter-spacing:-1.6px;line-height:1.05;margin:8px 0 8px;text-shadow:0 8px 35px rgba(0,0,0,.3);}
.pp-title em{color:#61D8FF;font-style:normal;}
.pp-sub{color:#C1DDED;font-size:15px;line-height:1.7;max-width:760px;}

/* Glass surfaces */
.pp-glass,[data-testid="stExpander"],[data-testid="stMetric"],[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stFileUploaderDropzone"]{
 background:var(--pp-glass)!important;border:1px solid var(--pp-line)!important;border-radius:20px!important;
 backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);box-shadow:inset 0 1px 0 rgba(255,255,255,.14),0 12px 32px rgba(0,0,0,.14);}
[data-testid="stExpander"] summary{font-weight:700;}
[data-testid="stMetric"]{padding:16px 18px;}
[data-testid="stMetricLabel"]{color:var(--pp-muted)!important;text-transform:uppercase;letter-spacing:1px;font-size:11px;}
[data-testid="stMetricValue"]{color:#fff;font-weight:900;}
.pp-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px;margin:4px 0 24px;}
.pp-stat{min-height:108px;padding:16px 18px;border-radius:20px;position:relative;overflow:hidden;}
.pp-stat:after{content:"";position:absolute;width:100px;height:100px;right:-38px;bottom:-55px;border-radius:50%;background:rgba(61,209,255,.25);filter:blur(13px);}
.pp-stat-label{color:#C5E9FA;font-size:11px;font-weight:800;letter-spacing:1px;text-transform:uppercase;}
.pp-stat-value{color:#fff;font-size:30px;font-weight:900;letter-spacing:-1px;margin:8px 0 1px;}
.pp-stat-note{color:#9CDDF5;font-size:11px;}
.pp-card{padding:18px 20px;border-radius:20px;margin-bottom:14px;}
.pp-card-title{display:flex;align-items:center;gap:9px;color:#F4FBFF;font-size:14px;font-weight:850;margin-bottom:10px;}
.pp-line{display:flex;align-items:center;gap:10px;padding:10px 0;border-top:1px solid rgba(218,241,255,.13);color:#CBE8F8;font-size:13px;}
.pp-line strong{margin-left:auto;color:#fff;font-size:12px;text-align:right;}
.pp-mini-icon{width:28px;height:28px;border-radius:9px;display:grid;place-items:center;background:rgba(81,201,255,.18);color:#83E3FF;flex:none;}
.pp-empty{text-align:center;padding:34px 18px;color:#B9D9EB;}
.pp-empty .ico{font-size:34px;margin-bottom:8px;}
.pp-empty b{display:block;color:#fff;font-size:16px;margin-bottom:4px;}
.pp-dot{width:9px;height:9px;border-radius:50%;background:#25D5A2;box-shadow:0 0 13px #25D5A2;display:inline-block;}
.pp-step{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-top:1px solid rgba(218,241,255,.12);font-size:13px;color:#D6EEFA;}
.pp-step .n{width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font-size:11px;font-weight:900;color:#062849;background:linear-gradient(110deg,#DDF8FF,#5CD9FF);flex:none;}

/* Chips */
.pp-chip{display:inline-block;padding:3px 11px;border-radius:99px;font-size:11px;font-weight:800;letter-spacing:.4px;border:1px solid transparent;white-space:nowrap;}
.pp-chip.ok{color:#7DF2CC;background:rgba(37,213,162,.14);border-color:rgba(37,213,162,.4);}
.pp-chip.warn{color:#FFD98A;background:rgba(255,193,69,.13);border-color:rgba(255,193,69,.4);}
.pp-chip.bad{color:#FFA3A3;background:rgba(255,92,92,.14);border-color:rgba(255,92,92,.42);}
.pp-chip.info{color:#8FE3FF;background:rgba(66,213,255,.14);border-color:rgba(66,213,255,.4);}
.pp-chip.muted{color:#B9D0DE;background:rgba(190,215,230,.1);border-color:rgba(190,215,230,.3);}

/* Buttons, links, inputs */
.stButton>button,.stDownloadButton>button,[data-testid="stPageLink"] a,[data-testid="stBaseLinkButton-secondary"]{
 border-radius:99px!important;font-weight:750;background:rgba(192,230,255,.12)!important;color:#EAF9FF!important;
 border:1px solid rgba(214,243,255,.38)!important;backdrop-filter:blur(12px);transition:.15s;}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stPageLink"] a:hover{background:rgba(66,213,255,.2)!important;border-color:#79DFFF!important;}
.stButton>button[kind="primary"],button[data-testid="stBaseButton-primary"]{
 background:linear-gradient(110deg,#E5FBFF,#53D7FF)!important;color:#052849!important;font-weight:900;border:1px solid rgba(255,255,255,.5)!important;
 box-shadow:0 0 28px rgba(66,213,255,.32);min-height:42px;}
.stButton>button[kind="primary"] *,button[data-testid="stBaseButton-primary"] *{color:#052849!important;}
.stButton>button:disabled{opacity:.45;}
[data-testid="stPageLink"] a{display:flex;justify-content:center;padding:.55rem 1rem;}
[data-baseweb="textarea"],[data-baseweb="input"],[data-baseweb="select"]>div{background:rgba(7,32,64,.6)!important;border:1px solid var(--pp-line)!important;border-radius:14px!important;}
textarea,input{color:#F4FBFF!important;}
/* dropdown list (select options): dark background so the light text stays readable */
[data-baseweb="popover"] ul,[data-baseweb="popover"] li,[data-baseweb="menu"]{background:#0B2347!important;color:#F4FBFF!important;}
[data-baseweb="popover"] li:hover,[data-baseweb="popover"] li[aria-selected="true"]{background:#16497A!important;}
textarea{unicode-bidi:plaintext;text-align:start;}
[data-testid="stAlert"]{border-radius:16px;border:1px solid var(--pp-line);backdrop-filter:blur(10px);}
[data-testid="stStatus"],[data-testid="stDataFrame"]{border-radius:18px;}
[data-testid="stStatus"]{background:var(--pp-glass);border:1px solid var(--pp-line);}

@media(max-width:1050px){.pp-stats{grid-template-columns:repeat(2,minmax(0,1fr));}}
@media(max-width:640px){.pp-stats{grid-template-columns:1fr;}.block-container{padding-left:1rem;padding-right:1rem;}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important;}}

/* ===================== MOTION & GLOW (v4) ===================== */
@keyframes ppGlow{0%,100%{box-shadow:inset 0 1px 0 rgba(255,255,255,.14),0 12px 32px rgba(0,0,0,.14),0 0 18px 1px rgba(66,213,255,.14);}
 50%{box-shadow:inset 0 1px 0 rgba(255,255,255,.2),0 12px 32px rgba(0,0,0,.14),0 0 38px 7px rgba(66,213,255,.34);}}
@keyframes ppFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-3px);}}
@keyframes ppRise{from{opacity:0;transform:translateY(12px);}to{opacity:1;transform:none;}}
@keyframes ppDrift{0%{background-position:0% 50%;}100%{background-position:200% 50%;}}
@keyframes ppPulseDot{0%,100%{transform:scale(1);opacity:1;}50%{transform:scale(1.25);opacity:.75;}}
@keyframes ppPop{0%{transform:scale(.4);}60%{transform:scale(1.3);}100%{transform:scale(1);}}
@keyframes ppFill{from{transform:scaleX(0);}to{transform:scaleX(1);}}
@keyframes ppRing{0%{transform:scale(1);opacity:.7;}100%{transform:scale(2.3);opacity:0;}}
@keyframes ppOrb{0%,100%{transform:scale(.92);}50%{transform:scale(1.1);}}
@keyframes ppShake{10%,90%{transform:translateX(-2px);}20%,80%{transform:translateX(5px);}30%,50%,70%{transform:translateX(-9px);}40%,60%{transform:translateX(9px);}}
@keyframes ppRedGlow{0%,100%{box-shadow:0 0 22px 2px rgba(255,70,70,.35),inset 0 0 22px rgba(255,70,70,.12);}50%{box-shadow:0 0 48px 10px rgba(255,70,70,.6),inset 0 0 30px rgba(255,70,70,.2);}}
@keyframes ppSweep{0%{left:-60%;}100%{left:140%;}}
@keyframes ppChar{from{opacity:0;transform:translateY(6px) scale(.7);filter:blur(4px);}to{opacity:1;transform:none;filter:blur(0);}}
@keyframes ppBlink{50%{opacity:0;}}
@keyframes ppAvatar{0%,100%{box-shadow:0 0 10px 1px rgba(var(--c),.45),0 0 0 2px rgba(var(--c),.35);}50%{box-shadow:0 0 22px 5px rgba(var(--c),.75),0 0 0 2px rgba(var(--c),.7);}}
@keyframes ppBgShift{0%,100%{background-position:center 0%;}50%{background-position:center 100%;}}

/* every box: soft pulsing glow from behind + gentle float + entrance */
.pp-glass,[data-testid="stExpander"],[data-testid="stMetric"],[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stFileUploaderDropzone"],[data-testid="stStatus"],[data-testid="stAlert"],[data-testid="stDataFrame"]{
 animation:ppGlow 4.8s ease-in-out infinite,ppRise .6s ease-out both;}
.pp-glass,[data-testid="stExpander"],[data-testid="stMetric"]{animation:ppGlow 4.8s ease-in-out infinite,ppFloat 7s ease-in-out infinite,ppRise .6s ease-out both;}
.pp-stats .pp-stat:nth-child(1){animation-delay:0s,0s,0s;}
.pp-stats .pp-stat:nth-child(2){animation-delay:-1.2s,-1.7s,.08s;}
.pp-stats .pp-stat:nth-child(3){animation-delay:-2.4s,-3.4s,.16s;}
.pp-stats .pp-stat:nth-child(4){animation-delay:-3.6s,-5.1s,.24s;}
.pp-stat:after{animation:ppPulseDot 5s ease-in-out infinite;}
[data-testid="stExpander"]:nth-of-type(2n){animation-delay:-2s,-3s,0s;}
.pp-glass:hover,[data-testid="stExpander"]:hover{border-color:rgba(121,223,255,.6)!important;}
/* page background slowly breathes */
[data-testid="stAppViewContainer"]{animation:ppBgShift 40s ease-in-out infinite;background-size:cover,120% 120%;}
/* moving light across brand mark & primary buttons */
.pp-brandmark{animation:ppGlow 3.5s ease-in-out infinite;}
button[data-testid="stBaseButton-primary"]{background-size:200% 100%!important;animation:ppDrift 5s linear infinite;}
.pp-title em{background:linear-gradient(90deg,#61D8FF,#B8F1FF,#61D8FF);background-size:200% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:ppDrift 6s linear infinite;}

/* Agent orb */
.pp-orb-card{display:flex;align-items:center;gap:18px;padding:16px 20px;border-radius:20px;margin:4px 0 12px 0;padding-left:30px;position:relative;overflow:visible;}
.pp-orb{--c:66,213,255;position:relative;width:46px;height:46px;border-radius:50%;flex:none;
 background:radial-gradient(circle at 34% 30%,#fff 0%,rgba(var(--c),1) 42%,rgba(var(--c),.35) 100%);
 box-shadow:0 0 26px 6px rgba(var(--c),.55),0 0 70px 18px rgba(var(--c),.25);animation:ppOrb 1.5s ease-in-out infinite;transition:background .4s,box-shadow .4s;}
.pp-orb:before,.pp-orb:after{content:"";position:absolute;inset:0;border-radius:50%;border:2px solid rgba(var(--c),.8);animation:ppRing 1.8s ease-out infinite;}
.pp-orb:after{animation-delay:.9s;}
.pp-orb.thinking{--c:66,213,255;}
.pp-orb.tool{--c:255,193,69;animation-duration:.9s;}
.pp-orb.done{--c:37,213,162;animation-duration:3.2s;}
.pp-orb.error{--c:255,92,92;animation-duration:.6s;}
.pp-orb-t{font-weight:850;color:#fff;font-size:15px;}
.pp-orb-s{color:#9CC9E0;font-size:12px;margin-top:2px;}

/* Tool timeline */
.pp-tl{position:relative;margin:6px 0 8px 14px;padding-left:30px;}
.pp-tl:before{content:"";position:absolute;left:7px;top:10px;bottom:10px;width:2px;border-radius:2px;background:linear-gradient(180deg,rgba(66,213,255,.8),rgba(66,213,255,.15));}
.pp-tl-i{position:relative;padding:7px 0;font-size:13px;color:#D6EEFA;}
.pp-tl-i.new{animation:ppRise .45s ease-out both;}
.pp-tl-i .pt{position:absolute;left:-30px;top:11px;width:16px;height:16px;border-radius:50%;background:#FFC145;box-shadow:0 0 14px 2px #FFC145;animation:ppPulseDot 1s ease-in-out infinite;}
.pp-tl-i.done .pt{background:#25D5A2;box-shadow:0 0 18px 4px rgba(37,213,162,.8);animation:none;}
.pp-tl-i.done.new .pt{animation:ppPop .55s ease-out;}
.pp-tl-i.err .pt{background:#FF5C5C;box-shadow:0 0 18px 4px rgba(255,92,92,.8);animation:none;}
.pp-tl-i code{color:#8FE3FF;}
.pp-tl-i .ms{color:#8FB9D0;font-size:11px;margin-left:6px;}

/* Approval flow */
.pp-flow{display:flex;align-items:flex-start;margin:6px 4px 14px;}
.pp-fs{display:flex;flex-direction:column;align-items:center;gap:7px;flex:none;width:86px;font-size:11px;font-weight:800;color:var(--pp-muted);text-align:center;}
.pp-fs .c{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font-size:14px;border:2px solid rgba(190,215,230,.35);background:rgba(7,32,64,.7);transition:.3s;}
.pp-fs.cur{color:#fff;}
.pp-fs.cur .c{border-color:#42D5FF;color:#fff;box-shadow:0 0 24px 4px rgba(66,213,255,.8);animation:ppPulseDot 1.3s ease-in-out infinite;}
.pp-fs.done{color:#7DF2CC;}
.pp-fs.done .c{border-color:#25D5A2;background:rgba(37,213,162,.25);color:#7DF2CC;box-shadow:0 0 18px 2px rgba(37,213,162,.65);animation:ppPop .6s ease-out;}
.pp-fs.bad{color:#FFA3A3;}
.pp-fs.bad .c{border-color:#FF5C5C;background:rgba(255,92,92,.2);color:#FFA3A3;box-shadow:0 0 20px 3px rgba(255,92,92,.7);}
.pp-fl{flex:1;height:3px;margin-top:16px;border-radius:3px;background:rgba(190,215,230,.2);position:relative;overflow:hidden;}
.pp-fl.done:after{content:"";position:absolute;inset:0;transform-origin:left;background:linear-gradient(90deg,#25D5A2,#7DF2CC);animation:ppFill .8s ease-out both;}
.pp-fl.cur:after{content:"";position:absolute;inset:0;width:50%;background:linear-gradient(90deg,transparent,#42D5FF,transparent);animation:ppSweep 1.6s linear infinite;}

/* Wrong-role lock */
.pp-lock{display:flex;align-items:center;gap:18px;padding:20px 24px;border-radius:20px;margin:8px 0 16px;
 background:linear-gradient(145deg,rgba(255,92,92,.2),rgba(120,20,30,.18));border:1px solid rgba(255,110,110,.6);
 animation:ppShake .65s ease-in-out both,ppRedGlow 1.8s ease-in-out .65s infinite;}
.pp-lock .lk{font-size:44px;filter:drop-shadow(0 0 16px #FF4B4B);animation:ppPulseDot 1.3s ease-in-out infinite;}
.pp-lock b{color:#FFD1D1;font-size:16px;display:block;margin-bottom:3px;}
.pp-lock span.m{color:#FFB3B3;font-size:13px;line-height:1.6;}

/* Success + PO typewriter */
.pp-success{position:relative;overflow:hidden;padding:20px 24px;border-radius:20px;margin:8px 0 16px;
 background:linear-gradient(145deg,rgba(37,213,162,.2),rgba(10,90,80,.16));border:1px solid rgba(37,213,162,.55);
 box-shadow:0 0 36px 4px rgba(37,213,162,.3);animation:ppRise .5s ease-out both;}
.pp-success:before{content:"";position:absolute;top:0;bottom:0;left:-60%;width:40%;transform:skewX(-20deg);
 background:linear-gradient(90deg,transparent,rgba(190,255,230,.55),transparent);animation:ppSweep 1.5s ease-in-out .15s 1 both;}
.pp-success .st{color:#B8FFE6;font-size:13px;font-weight:800;letter-spacing:1px;text-transform:uppercase;}
.pp-po{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:34px;font-weight:900;color:#fff;letter-spacing:3px;margin-top:8px;text-shadow:0 0 22px rgba(37,213,162,.9);}
.pp-po .ch{display:inline-block;opacity:0;animation:ppChar .22s ease-out both;animation-delay:calc(.7s + var(--i)*.11s);}
.pp-po .caret{display:inline-block;width:3px;height:30px;margin-left:4px;background:#7DF2CC;vertical-align:-4px;animation:ppBlink .9s steps(1) infinite;}

/* Role avatars */
.pp-av{--c:167,139,250;display:inline-grid;place-items:center;border-radius:50%;flex:none;font-weight:900;letter-spacing:.3px;color:#fff;
 background:radial-gradient(circle at 32% 28%,rgba(var(--c),1),rgba(var(--c),.45));animation:ppAvatar 2.8s ease-in-out infinite;
 text-shadow:0 1px 6px rgba(0,0,0,.45);vertical-align:middle;}
.pp-av-row{display:inline-flex;align-items:center;gap:8px;}
.pp-av-row .t{color:#E8F7FF;font-weight:750;font-size:13px;}
.pp-side-user{display:flex;align-items:center;gap:12px;}
.pp-side-user .who{line-height:1.5;}
.pp-side-user .who b{display:block;color:#fff;font-size:14px;}

@media(prefers-reduced-motion:reduce){*{animation:none!important;}.pp-po .ch{opacity:1!important;}}

/* ============ BOX GLOW + MOTION on EVERY page (v4.1, forced) ============ */
@keyframes ppGlowX{
 0%,100%{box-shadow:0 0 22px 2px rgba(66,213,255,.30),0 0 60px 10px rgba(66,213,255,.14),inset 0 0 22px rgba(66,213,255,.07);border-color:rgba(121,223,255,.45);}
 33%{box-shadow:0 0 34px 6px rgba(90,160,255,.50),0 0 80px 16px rgba(90,160,255,.22),inset 0 0 26px rgba(90,160,255,.10);border-color:rgba(140,190,255,.7);}
 66%{box-shadow:0 0 38px 8px rgba(150,130,255,.46),0 0 84px 18px rgba(150,130,255,.20),inset 0 0 26px rgba(150,130,255,.10);border-color:rgba(180,165,255,.65);}
}
@keyframes ppFloatX{0%,100%{transform:translateY(0);}50%{transform:translateY(-4px);}}

/* glow on all boxes */
.pp-glass,.pp-card,.pp-stat,
[data-testid="stExpander"],[data-testid="stMetric"],[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stFileUploaderDropzone"],[data-testid="stStatus"],[data-testid="stAlert"],
[data-testid="stDataFrame"],[data-testid="stTable"],[data-testid="stJson"],[data-testid="stCode"],[data-testid="stForm"],
[data-testid="stImage"] img,[data-baseweb="textarea"],[data-baseweb="input"],[data-baseweb="select"]>div,
.stButton>button,.stDownloadButton>button,[data-testid="stPageLink"] a,[data-testid="stBaseLinkButton-secondary"],
[data-testid="stSidebar"] .pp-side-user{
 animation-name:ppGlowX!important;animation-duration:5.5s!important;animation-timing-function:ease-in-out!important;animation-iteration-count:infinite!important;
 border:1px solid rgba(121,223,255,.45);}
/* glow + float on the bigger boxes (not on tables or buttons: keep them steady to click/read) */
.pp-glass,.pp-card,.pp-stat,[data-testid="stExpander"],[data-testid="stMetric"],[data-testid="stAlert"],
[data-testid="stFileUploaderDropzone"],[data-testid="stStatus"],[data-testid="stJson"],[data-testid="stCode"]{
 animation-name:ppGlowX,ppFloatX!important;animation-duration:5.5s,7s!important;animation-timing-function:ease-in-out,ease-in-out!important;animation-iteration-count:infinite,infinite!important;}
/* de-sync so the boxes shimmer in waves instead of all at once */
[data-testid="stElementContainer"]:nth-child(3n+1) :is(.pp-glass,[data-testid="stExpander"],[data-testid="stDataFrame"],[data-testid="stAlert"],[data-testid="stJson"]){animation-delay:-1.8s,-2.3s!important;}
[data-testid="stElementContainer"]:nth-child(3n+2) :is(.pp-glass,[data-testid="stExpander"],[data-testid="stDataFrame"],[data-testid="stAlert"],[data-testid="stJson"]){animation-delay:-3.6s,-4.6s!important;}
.pp-stats .pp-stat:nth-child(2){animation-delay:-1.4s,-1.7s!important;}
.pp-stats .pp-stat:nth-child(3){animation-delay:-2.8s,-3.4s!important;}
.pp-stats .pp-stat:nth-child(4){animation-delay:-4.2s,-5.1s!important;}
[data-testid="stSidebar"] .pp-side-user{border-radius:16px;}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-2px) scale(1.02);}
.stButton>button,.stDownloadButton>button{transition:transform .15s;}
/* keep the special cards on their own animations */
.pp-lock{animation:ppShake .65s ease-in-out both,ppRedGlow 1.8s ease-in-out .65s infinite!important;border-color:rgba(255,110,110,.6);}
.pp-success{animation:ppRise .5s ease-out both!important;border-color:rgba(37,213,162,.55);}
.pp-orb-card{border-color:rgba(121,223,255,.45);}
@media(prefers-reduced-motion:reduce){*{animation:none!important;}}
</style>
"""


@st.cache_resource(show_spinner=False)
def _background_b64() -> str:
    path = ASSETS_DIR / "pharma_lab_bg.jpg"
    return base64.b64encode(path.read_bytes()).decode("ascii") if path.exists() else ""


def setup_page(title: str, icon: str = "💊"):
    st.set_page_config(
        page_title=f"{title} | PharmaPilot",
        page_icon=icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(_CSS.replace("__BG__", _background_b64()), unsafe_allow_html=True)


# ---------------------------------------------------------------- UI helpers
def esc(value) -> str:
    """HTML-escape any value (database text is never trusted as markup)."""
    return "—" if value is None else _html.escape(str(value))


def chip(text, kind: str | None = None) -> str:
    kind = kind or STATUS_KIND.get(str(text).lower(), "muted")
    return f'<span class="pp-chip {kind}">{esc(text)}</span>'


def page_header(kicker: str, title: str, subtitle: str = ""):
    st.html(
        f'<div class="pp-header"><div class="pp-kicker">{esc(kicker)}</div>'
        f'<div class="pp-title">{title}</div>'
        f'<div class="pp-sub">{esc(subtitle)}</div></div>'
    )


def stat_grid(items):
    """items: iterable of (label, value, note)."""
    cells = "".join(
        f'<div class="pp-glass pp-stat"><div class="pp-stat-label">{esc(l)}</div>'
        f'<div class="pp-stat-value">{esc(v)}</div><div class="pp-stat-note">{esc(n)}</div></div>'
        for l, v, n in items
    )
    st.html(f'<div class="pp-stats">{cells}</div>')


def empty_state(icon: str, title: str, text: str = ""):
    st.html(
        f'<div class="pp-glass pp-card pp-empty"><div class="ico">{icon}</div>'
        f"<b>{esc(title)}</b>{esc(text)}</div>"
    )


# ------------------------------------------------------------- motion helpers
ROLE_STYLE = {
    # role: (RGB glow colour, short label)
    "qa_manager": ("167,139,250", "QA"),       # purple
    "procurement": ("255,193,69", "PR"),       # gold
    "qc_supervisor": ("37,213,162", "QC"),     # green
    "rnd_lead": ("66,213,255", "R&D"),         # cyan
    "planner": ("255,138,76", "PL"),           # orange
    "admin": ("244,114,182", "AD"),            # pink
}


def role_avatar(role, size: int = 38, label: bool = False) -> str:
    """Round avatar whose glow colour depends on the role (QA purple, Procurement gold, QC green…)."""
    rgb, short = ROLE_STYLE.get(str(role), ("190,215,230", "?"))
    fs = max(10, int(size * (0.3 if len(short) > 2 else 0.36)))
    av = (f'<span class="pp-av" style="--c:{rgb};width:{size}px;height:{size}px;font-size:{fs}px;">{esc(short)}</span>')
    if not label:
        return av
    return f'<span class="pp-av-row">{av}<span class="t">{esc(ROLE_LABELS.get(role, role))}</span></span>'


_ORB_TEXT = {
    "thinking": "Agent is thinking…",
    "tool": "Agent is using a tool…",
    "done": "Agent finished",
    "error": "Agent stopped with an error",
}


def agent_orb(state: str = "thinking", sub: str = "") -> str:
    """Pulsing light orb: thinking (cyan) · tool (amber) · done (green) · error (red)."""
    state = state if state in _ORB_TEXT else "thinking"
    return (f'<div class="pp-glass pp-orb-card"><div class="pp-orb {state}"></div>'
            f'<div><div class="pp-orb-t">{esc(_ORB_TEXT[state])}</div>'
            f'<div class="pp-orb-s">{esc(sub)}</div></div></div>')


def tool_timeline(items) -> str:
    """items: list of dicts {name, state: running|done|error, ms}. Each tool is a dot on one connected line;
    the dot lights up green when the tool finishes. Only the newest item animates in (no flicker on refresh)."""
    if not items:
        # st.html("") raises "The body parameter is required" and hides the real agent error
        return '<div class="pp-step"><span>No tool calls yet.</span></div>'
    rows = []
    last = len(items) - 1
    for i, it in enumerate(items):
        state = it.get("state", "done")
        cls = {"running": "", "done": "done", "error": "err"}.get(state, "done")
        new = " new" if i == last else ""
        ms = f'<span class="ms">{esc(it["ms"])} ms</span>' if it.get("ms") is not None else ""
        rows.append(f'<div class="pp-tl-i {cls}{new}"><span class="pt"></span>'
                    f'🔧 <code>{esc(it.get("name", "tool"))}</code>{ms}</div>')
    return f'<div class="pp-tl">{"".join(rows)}</div>'


FLOW_STAGES = ["Proposal", "Approval", "Execution", "Email"]


def approval_stepper(stage: int, failed_at: int | None = None, stages=None, counts=None) -> str:
    """Stage bar. stage = index of the CURRENT stage; stage >= len(stages) means everything is complete.
    The current stage glows, completed ones turn green with a pop animation, failed_at marks a red stage.
    stages: custom labels (default Proposal/Approval/Execution/Email); counts: optional number under each label."""
    stages = list(stages or FLOW_STAGES)
    parts = []
    for i, name in enumerate(stages):
        if failed_at is not None and i == failed_at:
            cls, icon = "bad", "✕"
        elif i < stage:
            cls, icon = "done", "✓"
        elif i == stage:
            cls, icon = "cur", str(i + 1)
        else:
            cls, icon = "", str(i + 1)
        cnt = f'<span style="font-size:15px;color:#fff;">{esc(counts[i])}</span>' if counts else ""
        parts.append(f'<div class="pp-fs {cls}"><span class="c">{icon}</span>{esc(name)}{cnt}</div>')
        if i < len(stages) - 1:
            lcls = "done" if i < stage and (failed_at is None or i < failed_at) else ("cur" if i == stage else "")
            parts.append(f'<div class="pp-fl {lcls}"></div>')
    return f'<div class="pp-flow">{"".join(parts)}</div>'


def user_badge(user, prefix: str = "Signed in as") -> None:
    """Footer badge: role avatar with the role colour glow."""
    st.html(f'<div style="margin-top:14px;color:#9CC9E0;font-size:12px;">{esc(prefix)} '
            f'{role_avatar(user["role"], 26, label=True)}</div>')


def lock_card(title: str, message: str) -> str:
    """Shaking card with a glowing red lock (wrong role)."""
    return (f'<div class="pp-lock"><div class="lk">🔒</div><div><b>{esc(title)}</b>'
            f'<span class="m">{esc(message)}</span></div></div>')


def success_card(title: str, po_number: str | None = None, note: str = "") -> str:
    """Green shine sweeps over the card; the PO number appears character by character."""
    po = ""
    if po_number:
        chars = "".join(
            f'<span class="ch" style="--i:{i}">{"&nbsp;" if c == " " else esc(c)}</span>'
            for i, c in enumerate(str(po_number))
        )
        po = f'<div class="pp-po">{chars}<span class="caret"></span></div>'
    extra = f'<div style="color:#B8FFE6;font-size:13px;margin-top:8px;">{esc(note)}</div>' if note else ""
    return f'<div class="pp-success"><div class="st">✓ {esc(title)}</div>{po}{extra}</div>'


def init_session():
    if "current_user" not in st.session_state:
        st.session_state.current_user = None


def login_panel():
    """Demo identity selector. This is not production authentication."""
    init_session()

    if st.session_state.current_user:
        return

    left, right = st.columns([1.15, 1], gap="large")

    with left:
        st.html(
            '<div class="pp-glass pp-card" style="padding:34px 32px;min-height:440px;">'
            '<div class="pp-side-brand"><span class="pp-brandmark">✣</span> PharmaPilot</div>'
            '<div class="pp-kicker" style="margin-top:26px;">Intelligent pharmaceutical operations</div>'
            '<div class="pp-title" style="font-size:52px;">Precision in<br><em>Every Batch.</em></div>'
            '<div class="pp-sub">Smarter Science. Safer Manufacturing.<br>Laboratory insights, quality signals '
            "and manufacturing intelligence in one workspace, with human approval at every critical step.</div>"
            '<div style="margin-top:22px;display:flex;gap:8px;flex-wrap:wrap;">'
            f'{chip("Quality control","info")}{chip("Lab analytics","info")}{chip("Traceability","info")}</div></div>'
        )
    with right:
        st.html('<div style="height:18px"></div>')
        page_header("Secure workspace", "Welcome <em>back</em>", "Choose a demo identity to access your workspace.")
        st.info("Demo environment | Simulated login, not production authentication.")

        selected_name = st.selectbox("Select your demo user", list(DEMO_USERS.keys()))
        selected_user = DEMO_USERS[selected_name]
        role_label = ROLE_LABELS.get(selected_user["role"], selected_user["role"])
        st.html(
            '<div class="pp-glass pp-card" style="margin-top:6px;">'
            '<div class="pp-stat-label">Selected role</div>'
            f'<div style="display:flex;align-items:center;gap:14px;margin-top:8px;">{role_avatar(selected_user["role"], 46)}'
            f'<div style="font-size:19px;font-weight:800;color:#fff;">{esc(role_label)}</div></div></div>'
        )

        if st.button("Continue", type="primary", use_container_width=True):
            st.session_state.current_user = {"name": selected_name, **selected_user}
            st.rerun()

    st.caption("PharmaPilot | RoboCraft 2.0")


def current_user():
    init_session()
    return st.session_state.current_user


def require_login():
    user = current_user()

    if user is None:
        login_panel()
        st.stop()

    return user


def logout_button():
    if st.sidebar.button("Log out", use_container_width=True):
        st.session_state.current_user = None
        st.rerun()


def render_sidebar():
    user = require_login()

    st.sidebar.html(
        '<div class="pp-side-brand"><span class="pp-brandmark">✣</span> PharmaPilot</div>'
        '<div style="color:#9CC9E0;font-size:12px;">Pharmaceutical Operations Agent</div>'
        f'<div class="pp-side-user">{role_avatar(user["role"], 46)}<div class="who">Signed in<b>{esc(user["name"])}</b>'
        f'{esc(ROLE_LABELS.get(user["role"], user["role"]))}</div></div>'
    )
    logout_button()

    return user


@contextmanager
def database_connection():
    """Open and close the application database connection."""
    conn = store.connect(config.APP_DB)
    try:
        yield conn
    finally:
        conn.close()


def format_timestamp(value):
    if not value:
        return "—"
    return str(value).replace("T", " ")[:19]


def show_message(status: str, message: str):
    if status in ("success", "executed"):
        st.success(message)
    elif status in ("failed", "error"):
        st.error(message)
    elif status in ("warning", "pending"):
        st.warning(message)
    else:
        st.info(message)
