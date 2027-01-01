#!/usr/bin/env python3
"""Shared SVG helper for ELE econ plots — house style matching the existing
narkotika supply/demand SVGs (blue tilbud, red etterspørsel, grey axes/guides).
Reusable primitives: a Panel draws axes + lines/curves/points/guides in data
coords (0..1). Figures compose one or two Panels inside a 720x400 viewBox."""
AX="#555"; AXW=2.4; BLUE="#3676c4"; RED="#d1495b"; GUIDE="#9a9a9a"
PT="#222"; LAB="#333"; CURVE="#444"

_SUBMAP={'0':'₀','1':'₁','2':'₂','m':'ₘ'}
def _sub(s): return "".join(_SUBMAP.get(c,c) for c in s)

class Panel:
    def __init__(self, fig, ox, oy, x2, ytop):
        self.f=fig; self.ox=ox; self.oy=oy; self.x2=x2; self.ytop=ytop
        self.p=[]
    def X(self,t): return self.ox + t*(self.x2-24-self.ox)
    def Y(self,t): return self.oy - t*(self.oy-(self.ytop+18))
    def axes(self, xlabel="Mengde", ylabel="Pris", ysub=""):
        m=self.f.ax_marker
        self.p.append(f'<line x1="{self.ox}" y1="{self.oy}" x2="{self.ox}" y2="{self.ytop}" stroke="{AX}" stroke-width="{AXW}" marker-end="url(#{m})"/>')
        self.p.append(f'<line x1="{self.ox}" y1="{self.oy}" x2="{self.x2}" y2="{self.oy}" stroke="{AX}" stroke-width="{AXW}" marker-end="url(#{m})"/>')
        self.p.append(f'<text x="{self.ox-6}" y="{self.ytop-4}" text-anchor="end" fill="{AX}">{ylabel}</text>')
        if ysub: self.p.append(f'<text x="{self.ox-6}" y="{self.ytop+14}" text-anchor="end" fill="{AX}" font-size="14">{ysub}</text>')
        self.p.append(f'<text x="{self.x2-4}" y="{self.oy+26}" text-anchor="end" fill="{AX}">{xlabel}</text>')
        return self
    def area(self, pts, color, opacity=0.20):
        d="M"+" L".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x,y in pts)+" Z"
        self.p.append(f'<path d="{d}" fill="{color}" fill-opacity="{opacity}" stroke="none"/>')
        return self
    def seg(self, a, b, color, width=3, dash=None, label=None, lcolor=None, ldx=8, ldy=5):
        x1,y1=self.X(a[0]),self.Y(a[1]); x2,y2=self.X(b[0]),self.Y(b[1])
        d=f' stroke-dasharray="{dash}"' if dash else ""
        self.p.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{d}/>')
        if label:
            self.p.append(f'<text x="{x2+ldx:.1f}" y="{y2+ldy:.1f}" fill="{lcolor or color}" font-weight="700">{label}</text>')
        return self
    def curve(self, pts, color, width=3, label=None, lcolor=None, ldx=8, ldy=4, dash=None):
        d="M"+" L".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x,y in pts)
        da=f' stroke-dasharray="{dash}"' if dash else ""
        self.p.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"{da}/>')
        if label:
            ex,ey=pts[-1]
            self.p.append(f'<text x="{self.X(ex)+ldx:.1f}" y="{self.Y(ey)+ldy:.1f}" fill="{lcolor or color}" font-weight="700">{label}</text>')
        return self
    def guide(self, t, yval=None, xval=None, ysub=True, xsub=True, point=True):
        px,py=self.X(t[0]),self.Y(t[1])
        self.p.append(f'<g stroke="{GUIDE}" stroke-width="1.4" stroke-dasharray="4 4">'
                      f'<line x1="{self.ox}" y1="{py:.1f}" x2="{px:.1f}" y2="{py:.1f}"/>'
                      f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{px:.1f}" y2="{self.oy}"/></g>')
        if point: self.p.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{PT}"/>')
        if yval is not None:
            self.p.append(f'<text x="{self.ox-8}" y="{py+5:.1f}" text-anchor="end" fill="{LAB}" font-size="16">{_sub(yval) if ysub else yval}</text>')
        if xval is not None:
            self.p.append(f'<text x="{px:.1f}" y="{self.oy+22:.1f}" text-anchor="middle" fill="{LAB}" font-size="16">{_sub(xval) if xsub else xval}</text>')
        return self
    def hguide(self, yt, yval):  # horizontal guide to a cost axis only
        py=self.Y(yt)
        self.p.append(f'<line x1="{self.ox}" y1="{py:.1f}" x2="{self.X(0.62):.1f}" y2="{py:.1f}" stroke="{GUIDE}" stroke-width="1.4" stroke-dasharray="4 4"/>')
        self.p.append(f'<text x="{self.ox-8}" y="{py+5:.1f}" text-anchor="end" fill="{LAB}" font-size="16">{_sub(yval)}</text>')
        return self
    def note(self, t, txt, color=LAB, anchor="start", dx=0, dy=0, size=16, weight=None, italic=False):
        w=f' font-weight="{weight}"' if weight else ""; it=' font-style="italic"' if italic else ""
        self.p.append(f'<text x="{self.X(t[0])+dx:.1f}" y="{self.Y(t[1])+dy:.1f}" text-anchor="{anchor}" fill="{color}" font-size="{size}"{w}{it}>{txt}</text>')
        return self
    def caption(self, txt):
        cx=(self.ox+self.x2)/2
        self.p.append(f'<text x="{cx:.1f}" y="392" text-anchor="middle" fill="{LAB}" font-size="15">{txt}</text>')
        return self

class Fig:
    _n=0
    def __init__(self, aria, width="64%"):
        Fig._n+=1; self.key=f"f{Fig._n}"; self.ax_marker=f"{self.key}ax"
        self.aria=aria; self.width=width; self.panels=[]
    def panel(self, ox, oy, x2, ytop):
        pn=Panel(self, ox, oy, x2, ytop); self.panels.append(pn); return pn
    def svg(self):
        inner="".join("".join(pn.p) for pn in self.panels)
        return (f'<svg viewBox="0 0 720 400" role="img" aria-label="{self.aria}" '
                f'style="width:{self.width};max-width:760px;height:auto;font-family:inherit;font-size:18px">'
                f'<defs><marker id="{self.ax_marker}" markerUnits="userSpaceOnUse" markerWidth="12" '
                f'markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{AX}"/></marker></defs>'
                + inner + '</svg>')
