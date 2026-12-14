#!/usr/bin/env python3
"""Post-save check for generated .pptx files (no python-pptx needed).
Exit code 0 = OK, 1 = problems found. Usage: check_pptx.py deck.pptx"""
import re,sys,zipfile
EMU_PT=12700
def boxes(xml):
    for sp in re.findall(r'<p:sp>.*?</p:sp>',xml,re.S):
        ph=re.search(r'<p:ph([^>]*)/?>',sp)
        key=None
        if ph:
            t=re.search(r'type="(\w+)"',ph.group(1)); i=re.search(r'idx="(\d+)"',ph.group(1))
            key=(t.group(1) if t else "body" if i else "obj", i.group(1) if i else "0")
        xf=None
        m=re.search(r'<p:spPr>\s*<a:xfrm[^>]*>(.*?)</a:xfrm>',sp,re.S)
        if m:
            o=re.search(r'<a:off x="(-?\d+)" y="(-?\d+)"',m.group(1)); e=re.search(r'<a:ext cx="(\d+)" cy="(\d+)"',m.group(1))
            xf=((o.groups() if o else (None,None))+(e.groups() if e else (None,None)))
        txt=[ "".join(re.findall(r'<a:t>([^<]*)</a:t>',p)) for p in re.findall(r'<a:p>.*?</a:p>',sp,re.S)]
        yield key,(tuple(None if v is None else int(v) for v in xf) if xf else None),[t for t in txt if t.strip()],sp
def layout_geo(z,slide):
    rel=z.read(f"ppt/slides/_rels/{slide}.xml.rels").decode()
    lay=re.search(r'Target="\.\./slideLayouts/([^"]+)"',rel).group(1)
    g={}; fs={}
    for key,xf,_,sp in boxes(z.read("ppt/slideLayouts/"+lay).decode()):
        if key and xf and None not in xf: g[key]=xf; g[("any",key[1])]=xf
        m=re.search(r'<a:lvl1pPr.*?sz="(\d+)"',sp,re.S) or re.search(r'<a:defRPr[^>]*sz="(\d+)"',sp) or re.search(r'<a:rPr[^>]*sz="(\d+)"',sp)
        if key and m: fs[key]=fs[("any",key[1])]=int(m.group(1))/100
    return lay,g,fs
def main(path):
    z=zipfile.ZipFile(path); pres=z.read("ppt/presentation.xml").decode()
    W,H=map(int,re.search(r'<p:sldSz cx="(\d+)" cy="(\d+)"',pres).groups())
    order=re.findall(r'<p:sldId [^>]*r:id="(rId\d+)"',pres)
    rels=dict(re.findall(r'Id="(rId\d+)"[^>]*Target="slides/(slide\d+)\.xml"',z.read("ppt/_rels/presentation.xml.rels").decode()))
    rels.update({k:v for v,k in re.findall(r'Target="slides/(slide\d+)\.xml"[^>]*Id="(rId\d+)"',z.read("ppt/_rels/presentation.xml.rels").decode())})
    probs=[]
    for n,rid in enumerate(order,1):
        s=rels[rid]; xml=z.read(f"ppt/slides/{s}.xml").decode(); lay,geo,fsz=layout_geo(z,s)
        for key,xf,txt,sp in boxes(xml):
            partial=False
            lg=geo.get(key) or geo.get(("any",key[1]) if key else None)
            if xf and None in xf:
                if lg is None: lg=(0,0,0,0)
                g=tuple(lg[i] if xf[i] is None else xf[i] for i in range(4))
                probs.append(f"Folie {n} ({lay}) Box {key or '-'}: unvollständige Position auf der Folie {xf} – Platzhalter nur teilweise gesetzt, ergibt {g}")
                partial=True
            else:
                g=xf or lg
            label=f"Folie {n} ({lay}) Box {key or '-'}"
            if g is None:
                if txt: probs.append(f"{label}: keine Position (weder Folie noch Layout)")
                continue
            x,y,cx,cy=g
            if (cx==0 or cy==0) and not partial: probs.append(f"{label}: Breite/Höhe 0 {g} – Platzhalter nur teilweise verschoben?")
            if x<0 or y<0 or x+cx>W or y+cy>H: probs.append(f"{label}: ragt über den Folienrand {g}")
            if txt and cy>0 and not partial:
                sz=re.search(r'sz="(\d+)"',sp); pt=int(sz.group(1))/100 if sz else (fsz.get(key) or fsz.get(("any",key[1]) if key else None) or 18)
                cpl=max(1,int(cx/EMU_PT/(pt*0.5)))           # Arial: ~0.5 em per char
                lines=sum(-(-len(t)//cpl) for t in txt)
                if lines>max(1,int(cy*1.05/(pt*1.2*EMU_PT))): probs.append(f"{label}: Text läuft vermutlich über ({lines} Zeilen à {pt:g}pt in {cy/EMU_PT:.0f}pt Höhe)")
            for t in txt:
                if re.search(r'(\*\*?[^*\s][^*]*\*\*?)|(^#+\s)|(`[^`]+`)|(\[[^\]]+\]\([^)]+\))',t):
                    probs.append(f"{label}: Markdown nicht umgewandelt: {t[:60]!r}")
            if re.search(r'hasCustomPrompt|Ebene \d+pt|Titel [AB] \(|Inhalt aus Inhaltverzeichnis',"".join(txt)):
                probs.append(f"{label}: Vorlagentext stehengeblieben")
    # notes language vs slides language (rough: German stopwords share)
    def de_share(t):
        w=re.findall(r'[A-Za-zÄÖÜäöüß]+',t.lower()); de={"und","der","die","das","nicht","mit","wir","ist","aus","wird","für","sich","bevor","über","kurz","ebenfalls"}
        return sum(x in de for x in w)/max(1,len(w))
    slides_txt=" ".join(" ".join(re.findall(r'<a:t>([^<]*)</a:t>',z.read(f"ppt/slides/{rels[r]}.xml").decode())) for r in order)
    sl=de_share(slides_txt)>0.04
    for f in sorted(n for n in z.namelist() if re.match(r'ppt/notesSlides/notesSlide\d+\.xml$',n)):
        t=re.sub(r"(?<=\s)['\"«„“].*?[.!?]?['\"»“”](?=[\s,.;]|$)"," "," ".join(re.findall(r'<a:t>([^<]*)</a:t>',z.read(f).decode())).replace("&apos;","'").replace("&quot;",'"'))
        if t.strip() and (de_share(t)>0.04)!=sl: probs.append(f"{f}: Notizen in anderer Sprache als die Folien: {t[:60]!r}")
    print("\n".join(probs) if probs else "OK: keine Probleme gefunden"); return 1 if probs else 0
if __name__=="__main__": sys.exit(main(sys.argv[1]))
