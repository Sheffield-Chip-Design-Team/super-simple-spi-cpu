# KLayout: README views of a Tiny Tapeout layout - overall, cells (with Metal0, the SKY130 local
# interconnect), each metal from Metal1 up, vias, and the power network.
#   QT_QPA_PLATFORM=offscreen klayout -z -r render_layout.py -rd gds=<layout> -rd out=<dir> -rd pdk=sky130|gf180
# The power network is traced from the VPWR and VGND labels on Metal4 down through the vias (red VPWR, blue VGND).
import pya, os
W=1800; os.makedirs(out,exist_ok=True); sky=pdk=="sky130"
L=dict(diff=(65,20),poly=(66,20),li1=(67,20),mcon=(67,44),met1=(68,20),via1=(68,44),met2=(69,20),via2=(69,44),met3=(70,20),via3=(70,44),met4=(71,20)) if sky else \
  dict(diff=(22,0),poly=(30,0),met1=(34,0),via1=(35,0),met2=(36,0),via2=(38,0),met3=(42,0),via3=(40,0),met4=(46,0))
C=dict(diff=0x4c4c4c,poly=0x8a8a8a,li1=0x26a69a,met1=0xb4b4b4,met2=0xff8c00,met3=0xe02020,met4=0x9b30ff)
UP=dict(via4=(71,44),met5=(72,20)) if sky else dict(via4=(41,0),met5=(81,0),via5=(82,0),met6=(53,0))   # added below if drawn
C.update(met5=0x00c8e6,met6=0xffd700)
CELLS=[k for k in("diff","poly","li1") if k in L]; LABEL=(71,5) if sky else (46,10)
lv=pya.LayoutView(); lv.set_config("background-color","#101014"); lv.set_config("grid-visible","false"); lv.set_config("text-visible","false")
lv.load_layout(gds,True); lv.max_hier(); ly=lv.active_cellview().layout(); top=ly.top_cell(); die=top.dbbox()
for k,ld in UP.items():
    i=ly.find_layer(*ld)
    if i is not None and not pya.Region(top.begin_shapes_rec(i)).is_empty(): L[k]=ld
METALS=[k for k in L if k[:3]=="met"]; VIAS=[k for k in L if k[:3]=="via"]; STACK=[k for k in L if k not in("diff","poly")]
print("METALS",*METALS,*VIAS)
m=die.width()*0.012; box=die.enlarged(m,m); H=round(W*box.height()/box.width()); px=box.width()/W
def region(k):
    r=pya.Region(top.begin_shapes_rec(ly.find_layer(*L[k]))).merged(); assert r.count(),k; return r
def shot(name,layers):
    lv.clear_layers()
    for (l,d),col in layers:
        p=pya.LayerPropertiesNode(); p.source="%d/%d@1"%(l,d); p.fill_color=col; p.frame_color=col
        p.dither_pattern=0; p.transparent=False; p.visible=True; p.width=0; lv.insert_layer(lv.end_layers(),p)
    lv.zoom_box(box); lv.save_image(os.path.join(out,name+".png"),W,H)
shot("all_layers",[(L[k],C[k]) for k in CELLS+METALS]+[(L[k],0xffffff) for k in VIAS])
shot("layer_cells_M0" if sky else "layer_cells",[(L[k],C[k]) for k in CELLS])
for k in METALS: shot("layer_M"+k[-1],[(L[k],C[k])])
# vias: widened to 4 pixels, or they vanish at README size
v=[]
for i,k in enumerate(VIAS):
    r=region(k); s=min(min(p.bbox().width(),p.bbox().height()) for p in r.each())*ly.dbu; g=max(0,round((4*px-s)/2,2))
    top.shapes(ly.layer(900+i,0)).insert(r.sized(round(g/ly.dbu))); v.append(((900+i,0),0xffffff)); print("VIA",k,r.count(),"widened_um",g)
shot("vias",v)
l2n=pya.LayoutToNetlist(pya.RecursiveShapeIterator(ly,top,[])); reg={}
for k in STACK: reg[k]=l2n.make_layer(ly.find_layer(*L[k]),k); l2n.connect(reg[k])
for a,b in zip(STACK,STACK[1:]): l2n.connect(reg[a],reg[b])
l2n.extract_netlist(); got={}
for s in top.shapes(ly.find_layer(*LABEL)).each():
    if s.is_text() and s.text_string in("VPWR","VGND"):
        n=l2n.probe_net(reg["met4"],s.text.trans.disp.to_p()); got.setdefault(s.text_string,{})[(n.circuit().name,n.cluster_id)]=n
assert len(got["VPWR"])==len(got["VGND"])==1 and not set(got["VPWR"])&set(got["VGND"]),"supply nets"
P=[]
for j,(net,col) in enumerate((("VPWR",0xff4040),("VGND",0x4080ff))):
    li=ly.layer(950+j,0); P.append(((950+j,0),col))
    for k in STACK:
        if k.startswith("met"):
            for n in got[net].values(): top.shapes(li).insert(l2n.shapes_of_net(n,reg[k],True).merged())
shot("power",P)
print("DONE die %.2f x %.2f"%(die.width(),die.height()))
