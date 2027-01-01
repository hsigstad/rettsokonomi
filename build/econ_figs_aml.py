#!/usr/bin/env python3
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from econ_svg import Fig, BLUE, RED

def f_konkurranse():
    f=Fig("Markedet for banktjenester: konsumentoverskudd (rødt) over likevektsprisen og "
          "produsentoverskudd (blått) under, ved likevekt (M₁, P₁)")
    p=f.panel(95,345,660,55).axes()
    dA,dB=(0.05,0.88),(0.85,0.18)          # etterspørsel E (fallende)
    sA,sB=(0.08,0.12),(0.88,0.86)          # tilbud T (stigende)
    # intersection (equilibrium)
    dm=(dB[1]-dA[1])/(dB[0]-dA[0]); sm=(sB[1]-sA[1])/(sB[0]-sA[0])
    mx=(sA[1]-dA[1]-sm*sA[0]+dm*dA[0])/(dm-sm); my=dA[1]+dm*(mx-dA[0])
    d0=dA[1]+dm*(0-dA[0]); s0=sA[1]+sm*(0-sA[0])
    p.area([(0,my),(0,d0),(mx,my)], RED, 0.20)    # konsumentoverskudd
    p.area([(0,my),(0,s0),(mx,my)], BLUE, 0.20)   # produsentoverskudd
    p.seg(dA,dB, RED, label="E", lcolor=RED, ldx=8, ldy=6)
    p.seg(sA,sB, BLUE, label="T", lcolor=BLUE, ldx=8, ldy=0)
    p.guide((mx,my), yval="P1", xval="M1")
    return f

def build_svgs():
    return {"konkurranse.png": f_konkurranse().svg()}

if __name__=="__main__":
    svg=f_konkurranse().svg()
    open('./konk_preview.html','w').write(
      '<!doctype html><meta charset=utf-8><body style="margin:0;background:#f4f4f2;font-family:system-ui">'
      f'<div style="width:760px;margin:20px">{svg}</div></body>')
    print("konkurranse:", len(svg), "chars")
