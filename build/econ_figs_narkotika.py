#!/usr/bin/env python3
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from econ_svg import Fig, BLUE, RED, CURVE, LAB

SUB={'1':'₁','2':'₂','0':'₀','m':'ₘ'}
def sb(s): return "".join(SUB.get(c,c) for c in s)

def f_marked():
    f=Fig("Markedet: stigende tilbudskurve og fallende etterspørselskurve møtes")
    p=f.panel(95,345,660,55).axes()
    p.seg((0.08,0.10),(0.86,0.86), BLUE, label="Tilbud", lcolor=BLUE, ldx=8, ldy=0)
    p.seg((0.08,0.86),(0.86,0.10), RED, label="Etterspørsel", lcolor=RED, ldx=8, ldy=12)
    return f

def f_demand_elastic():
    f=Fig("Flat (elastisk) etterspørsel: en liten prisendring gir en stor endring i mengde")
    p=f.panel(95,345,660,55).axes()
    A=(0.30,0.60); B=(0.80,0.44)
    p.seg((0.14,0.655),(0.92,0.405), RED, label="E", lcolor=RED, ldx=8, ldy=5)
    p.guide(A, yval="P2", xval="Q2"); p.guide(B, yval="P1", xval="Q1")
    return f

def f_demand_inelastic():
    f=Fig("Bratt (uelastisk) etterspørsel: en stor prisendring gir bare en liten endring i mengde")
    p=f.panel(95,345,660,55).axes()
    A=(0.34,0.82); B=(0.42,0.20)
    p.seg((0.30,0.94),(0.46,0.06), RED, label="E", lcolor=RED, ldx=8, ldy=16)
    p.guide(A, yval="P2", xval="Q2"); p.guide(B, yval="P1", xval="Q1")
    return f

def f_supply_two():
    f=Fig("Uelastisk vs. elastisk tilbud: bratt tilbudskurve (mengden reagerer lite på pris) mot flat tilbudskurve (mengden reagerer mye)")
    # left: uelastisk (steep), right: elastisk (flat)
    L=f.panel(70,330,330,60).axes(); R=f.panel(405,330,665,60).axes()
    # uelastisk: Q close, P far
    L.seg((0.34,0.06),(0.50,0.94), BLUE, label="T", lcolor=BLUE, ldx=6, ldy=-2)
    L.guide((0.38,0.30), yval="P1", xval="Q1"); L.guide((0.46,0.78), yval="P2", xval="Q2")
    L.caption("Uelastisk tilbud")
    # elastisk: Q far, P close
    R.seg((0.10,0.40),(0.90,0.66), BLUE, label="T", lcolor=BLUE, ldx=6, ldy=4)
    R.guide((0.26,0.455), yval="P1", xval="Q1"); R.guide((0.74,0.52), yval="P2", xval="Q2")
    R.caption("Elastisk tilbud")
    return f

def f_avh_two():
    f=Fig("Etterspørsel etter narkotika: avhengige har bratt (uelastisk) etterspørsel, ikke-avhengige har flatere (elastisk) etterspørsel")
    L=f.panel(70,330,330,60).axes(); R=f.panel(405,330,665,60).axes()
    L.seg((0.34,0.94),(0.50,0.06), RED, label=sb("E1"), lcolor=RED, ldx=8, ldy=14)
    L.caption("a) Avhengige")
    R.seg((0.12,0.64),(0.90,0.30), RED, label=sb("E2"), lcolor=RED, ldx=8, ldy=6)
    R.caption("b) Ikke avhengige")
    return f

def f_narko_demand():
    f=Fig("Etterspørsel etter narkotika: konveks kurve — svært bratt (uelastisk) ved høy pris, flatere (elastisk) ved lav pris")
    p=f.panel(95,345,660,55).axes()
    pts=[(0.18,0.95),(0.23,0.74),(0.29,0.55),(0.38,0.38),(0.52,0.24),(0.68,0.14),(0.85,0.08)]
    p.curve(pts, RED, label="E", lcolor=RED, ldx=8, ldy=6)
    return f

def f_optimal():
    f=Fig("Optimal mengde kriminalitet: totale kostnader = skadekostnader + forebyggingskostnader, minimert ved M0")
    p=f.panel(95,345,640,55).axes(xlabel="Mengde", ylabel="Kostnader", ysub="(kr)")
    import math
    P0,H0,n=0.9,1.05,1.8; S=1.05
    xs=[0.05+0.90*i/60 for i in range(61)]
    prev=[(x, (P0*(1-x)**n)/S) for x in xs]
    harm=[(x, (H0*x)/S) for x in xs]
    tot=[(x, (P0*(1-x)**n + H0*x)/S) for x in xs]
    M0=0.42; Km=(P0*(1-M0)**n+H0*M0)/S; FK0=(P0*(1-M0)**n)/S
    # guides first (under curves)
    p.p.append(f'<line x1="{p.X(M0):.1f}" y1="{p.Y(Km):.1f}" x2="{p.X(M0):.1f}" y2="{p.oy}" stroke="#9a9a9a" stroke-width="1.4" stroke-dasharray="4 4"/>')
    p.hguide(Km,"Km"); p.hguide(FK0,"FK0")
    p.note((M0,0),sb("M0"),anchor="middle",dx=0,dy=22)
    p.curve(harm, CURVE, width=2.4)
    p.curve(prev, CURVE, width=2.4)
    p.curve(tot, "#222", width=3)
    # labels in open space (two-line where needed), font 14
    p.note((0.66,0.95),"Totale kostnader",color="#222",anchor="start",dx=6,dy=0,size=14,weight="700")
    p.note((0.82,harm[52][1]-0.06),"Skadekostnader",color=LAB,anchor="start",dx=8,dy=-2,size=14)
    p.note((0.82,harm[52][1]-0.06),"(off. og private)",color=LAB,anchor="start",dx=8,dy=15,size=13)
    p.note((0.80,0.15),"Forebyggings-",color=LAB,anchor="start",dx=8,dy=-2,size=14)
    p.note((0.80,0.15),"kostnader",color=LAB,anchor="start",dx=8,dy=15,size=14)
    return f

FIGS=[("marked.png",f_marked),("elastisk_tilbud.png",f_supply_two),
      ("uelastisk_ettersporsel.png",f_demand_inelastic),("elastisk_ettersporsel.png",f_demand_elastic),
      ("avh_vs_ikke_ettersporsel.png",f_avh_two),("narko_ettersporsel.png",f_narko_demand),
      ("optimal_narko.png",f_optimal)]

def build_svgs():
    """Return {screenshot_filename: inline_svg} for the narkotika Markedsteori figures.
    These were generated once and inlined into slides/reveal/narkotika.html; kept here
    so the figures (and their house style, via econ_svg.py) are reproducible/editable."""
    return {fn: fb().svg() for fn, fb in FIGS}

if __name__=="__main__":
    for fn, svg in build_svgs().items():
        print(f"{fn}: {len(svg)} chars")
