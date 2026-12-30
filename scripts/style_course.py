"""Gives course.html the same look as the rest of the site. Run after the course page is rebuilt; safe to run twice."""
import re
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "course.html"
MARKER = '<style id="london">'
CV = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 110' preserveAspectRatio='none'%3E%3Cpath d='M0 111V110C360 0 980 -30 1440 60V111Z'/%3E%3C/svg%3E\")"
CSS = """:root{--gx:clamp(16px,4vw,56px);--cv:%s}h1,h2,h3{font-weight:600!important;letter-spacing:-.035em!important}
.hdr{background:none;border:0;padding:14px 0 0;position:relative;z-index:11}.hdr .wrap{max-width:calc(1240px - 2*var(--gx));width:calc(100%% - 2*var(--gx));height:64px;padding:0 12px 0 24px;background:rgba(255,255,255,.95);border-radius:36px;box-shadow:0 8px 30px rgba(14,27,61,.12)}.hdr .brand{font-weight:600;letter-spacing:-.02em}.hdr .mk{display:block;flex:none;position:static;margin:0!important;padding:0;width:32px;height:27px;transform:none;background:none;align-self:center}.hdr .m1{stroke:#0B1638}.hdr .m2{stroke:#2347F0}
.hdr .menu{gap:2px}.hdr .menu a{font-weight:500;font-size:16.5px;padding:9px 14px;border-radius:99px}.hdr .menu a[aria-current]::after{display:none}.hdr .menu .cr{border-radius:99px;background:#2347F0;color:#fff;margin:0 4px;padding:10px 20px;font-weight:600}.hdr .menu .cr:hover{background:#0B1638;color:#fff}.hdr .mcr{background:#2347F0;color:#fff;border-radius:99px}.hdr .mb{border-radius:99px}
.top,.home-on .top{background:none!important;border:0;backdrop-filter:none;top:8px!important;padding:8px 0 0;pointer-events:none}.top>div{pointer-events:auto;max-width:calc(1240px - 2*var(--gx));width:calc(100%% - 2*var(--gx));background:rgba(237,242,253,.96);border-radius:99px;padding:6px 8px 6px 24px;box-shadow:0 6px 20px rgba(14,27,61,.08)}.top .b{font-weight:600}.top .h{border-radius:99px!important}.top .h.go,.top .h.go:hover{background:#FFD23F;color:#0B1638}.rl{display:none}
.hero{position:relative;margin-top:-140px;background:linear-gradient(90deg,rgba(7,16,48,.86),rgba(7,16,48,.55) 60%%,rgba(7,16,48,.35)),url(/assets/home/evening.webp) 50%% 55%%/cover #0B1638}.hero .wrap{padding-top:clamp(200px,19vw,250px)!important;padding-bottom:clamp(96px,11vw,160px)!important}.hero h1{letter-spacing:-.045em!important;line-height:.98;font-size:clamp(44px,6vw,86px)!important}.hero::after,.hd::after{content:"";position:absolute;inset:auto 0 -1px;height:clamp(26px,5.4vw,78px);background:#fff;-webkit-mask:var(--cv) 0 0/100%% 100%% no-repeat;mask:var(--cv) 0 0/100%% 100%% no-repeat}.hero p,.hero .by{color:#E3E9FA}.hc{background:rgba(11,22,56,.9);border:0;border-radius:32px!important}
.hd{position:relative;margin-top:-140px}.hd .wrap{padding-top:180px;padding-bottom:clamp(60px,8vw,110px)}.hd h1:focus-visible{outline:0!important;box-shadow:none!important}
.btn{border-radius:99px!important;font-weight:600}.pr,.join,.tls,.tlp,.box,.me,#rt,.rp{border-radius:32px!important}.join{border-radius:40px!important}#guide .cd:first-child{border-radius:32px!important;overflow:hidden}#guide .cd:not(:first-child) .ar,#cg .cd .ar{border-radius:18px}.pad,.fr{border-radius:99px!important}.rg button{border-radius:99px!important}.join input{border-radius:99px!important}
.try{border-radius:0;position:relative;padding:clamp(30px,5vw,70px) 0 0;margin-top:0;background:none!important}.try::before{content:"";position:absolute;inset:0;background:#FFD23F;-webkit-mask:var(--cv) 0 0/100%% 110px no-repeat,linear-gradient(#000 0 0) 0 109px/100%% 100%% no-repeat;mask:var(--cv) 0 0/100%% 110px no-repeat,linear-gradient(#000 0 0) 0 109px/100%% 100%% no-repeat;z-index:-1}.try .wrap{padding-top:90px!important}.try{z-index:0;margin-top:40px}.try .an{border-radius:28px}
@media(max-width:1060px){.hdr .wrap{height:58px;padding:0 8px 0 18px}.menu-open .hdr{padding:0;background:#fff}.menu-open .hdr .wrap{width:100%%;max-width:none;box-shadow:none;background:none;border-radius:0;padding:14px 18px 40px}.menu-open .hdr .menu a{font-size:27px;padding:12px 18px}}
@media(max-width:480px){.hdr .brand{font-size:14px;gap:6px}.hdr .mk{width:25px;height:21px}.hdr .wrap{width:calc(100%% - 20px);padding:0 7px 0 14px}.hdr .mb,.hdr .mcr{padding:7px 12px}}@media(max-width:700px){.top>div{padding:5px 6px}.hero{margin-top:-130px}.hero .wrap{padding-top:170px!important}.hd{margin-top:-130px}.hd .wrap{padding-top:160px}}
@media print{.hd,.hero{margin-top:0}}
</style>""" % CV


def main():
    h = P.read_text(encoding="utf-8")
    h = re.sub(re.escape(MARKER) + r".*?</style>", "", h, flags=re.S)
    h = re.sub(r'@font-face\{font-family:"(?:Schibsted Grotesk|Instrument Sans)";src:url\([^)]*\) format\("woff2"\);font-weight:[^;]*;', '@font-face{font-family:"Instrument Sans";src:url(/assets/fonts/instrument.woff2) format("woff2");font-weight:400 700;', h)
    for a, b in {"0B1736": "0B1638", "1F47D6": "2347F0", "FFD447": "FFD23F", "F1F4FA": "EDF2FD", "FF6B4A": "E4472E"}.items(): h = re.sub("#" + a + r"\b", "#" + b, h, flags=re.I)
    h = h.replace("Schibsted Grotesk", "Instrument Sans").replace("</head>", MARKER + CSS + "</head>", 1)
    P.write_text(h, encoding="utf-8"); print("course.html styled")


if __name__ == "__main__":
    main()
