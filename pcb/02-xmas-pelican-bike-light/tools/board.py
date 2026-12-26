"""KiCad 10 board primitives. Global coordinates are derived from the local sketch."""
import json
from pathlib import Path
import pcbnew as k
from geometry import *

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
BUILD.mkdir(exist_ok=True)
KICAD = Path('/Applications/KiCad/KiCad.app/Contents')
SUPPORT = KICAD / 'SharedSupport'
CLI = KICAD / 'MacOS/kicad-cli'
PCB = BUILD / 'xmas_pelican_bike_light.kicad_pcb'
PRO = PCB.with_suffix('.kicad_pro')
ORIGIN = 80, 49
mm = k.FromMM
F, B, WHITE, GOLD, BACK, EDGE = k.F_Cu,k.B_Cu,k.F_SilkS,k.F_Mask,k.B_SilkS,k.Edge_Cuts
def world(p):
    return tuple(round(i+j,6) for i,j in zip(ORIGIN,p))
def pt(p):
    return k.VECTOR2I(*(mm(n) for n in world(p)))
def local(p):
    return tuple(round(i-j,6) for i,j in zip(k.ToMM(p),ORIGIN))
def vec(path):
    return k.VECTOR_VECTOR2I([pt(p) for p in path])

board = k.BOARD()
board.SetCopperLayerCount(2)
settings = board.GetDesignSettings()
settings.SetBoardThickness(mm(1.6))
settings.m_CopperEdgeClearance = mm(0.5)
settings.m_MinClearance = mm(0.2)
settings.m_SilkClearance = mm(0.10)
title=board.GetTitleBlock()
title.SetTitle("圣诞鹈鹕夜骑彩灯板  /  Christmas Pelican Bike Light")
title.SetRevision("A")
board.SetTitleBlock(title)
parts, nets, padmap, manifest = {}, {}, {}, []
def net(name):
    if name not in nets:
        n = k.NETINFO_ITEM(board,name)
        board.Add(n)
        nets[name]=n
    return nets[name]

def mark(kind,layer,w):
    g=k.PCB_SHAPE(board)
    g.SetShape(kind)
    g.SetLayer(layer)
    g.SetWidth(mm(w))
    return g

def stroke(points,w=.22,layer=WHITE):
    a,*middle,b=points
    if dist(a,b)<.0001:
        return
    if middle:
        g=mark(k.SHAPE_T_ARC,layer,w)
        g.SetArcGeometry(pt(a),pt(middle[0]),pt(b))
    else:
        g=mark(k.SHAPE_T_SEGMENT,layer,w)
        g.SetStart(pt(a))
        g.SetEnd(pt(b))
    board.Add(g)

def polyline(*path,w=.22,layer=WHITE):
    for p,q in zip(path,path[1:]):
        stroke((p,q),w,layer)
def draw(*path,w=.22,layer=WHITE):
    for s in fit(curve(*path),.012):
        stroke(s,w,layer)
def arc(p,r,a,b,w=.22,layer=WHITE):
    stroke((point(p,r,a),point(p,r,(a+b)/2),point(p,r,b)),w,layer)
def ring(p,r,w=.22,layer=WHITE,fill=False):
    g=mark(k.SHAPE_T_CIRCLE,layer,w)
    g.SetCenter(pt(p))
    g.SetEnd(pt((p[0]+r,p[1])))
    g.SetFilled(fill)
    board.Add(g)
    return g
def dot(p,r,layer=WHITE):
    ring(p,r,0,layer,True)
def shape(path,layer=WHITE):
    g=mark(k.SHAPE_T_POLY,layer,0)
    g.SetPolyPoints(vec(path))
    g.SetFilled(True)
    board.Add(g)
def label(p,s,size=.85,w=.14,layer=BACK,angle=0,width=1):
    t=k.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetMirrored(layer==BACK)
    t.SetPosition(pt(p))
    t.SetTextSize(k.VECTOR2I(mm(size*width),mm(size)))
    t.SetTextThickness(mm(w))
    t.SetTextAngleDegrees(angle)
    board.Add(t)

def mechanics():
    body=silhouette()
    for loop in [body.exterior,*body.interiors]:
        for s in fit(loop.coords):
            stroke(s,.05,EDGE)
    for center,theta in WHEELS:
        for i in range(5):
            for seg in window(center,theta+72*i):
                stroke(seg,.05,EDGE)
    # The round, non-plated lanyard bore belongs to the profile, not the BOM.
    ring(HOLE,1.6,.05,EDGE)
    # Explicit keepout for both copper pours beneath the lanyard cord.
    inset=body.buffer(-.68,quad_segs=12).simplify(.025)
    assert inset.geom_type=='Polygon'
    for layer in (F,B):
        z=k.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(net("GND"))
        z.SetZoneName("Ground return")
        z.SetLocalClearance(mm(.25))
        z.SetMinThickness(mm(.23))
        z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        z.AddPolygon(vec(list(inset.exterior.coords)[:-1]))
        for hole in inset.interiors:
            z.AddPolygon(vec(list(hole.coords)[:-1]))
        z.AddPolygon(vec([point(HOLE,3.25,i) for i in range(0,360,5)]))
        board.Add(z)

def put(ref,value,footprint,p,angle,pins,group,side=B,color=None,phase=None,legend=None):
    lib,identifier=footprint.split(':')
    f=k.FootprintLoad(str(SUPPORT/'footprints'/(lib+'.pretty')),identifier)
    assert f and f.Models().size()==1,footprint
    f.SetFPIDAsString(footprint)
    model=f.Models()[0].m_Filename
    assert model.startswith('${KICAD10_3DMODEL_DIR}/') and model.endswith('.step')
    step=SUPPORT/'3dmodels'/model.split('/',1)[1]
    assert step.is_file() and step.stat().st_size>1000
    board.Add(f)
    f.SetPosition(pt(p))
    if side==B:
        f.Flip(pt(p),k.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(angle)
    f.SetReference(ref)
    f.SetValue(value)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    if legend:
        label(legend,ref)
    if isinstance(pins,str):
        pins={str(i):n for i,n in enumerate(pins.split(),1)}
    assert set(pins)==set(pad.GetNumber() for pad in f.Pads())
    for pad in f.Pads():
        n=pad.GetNumber()
        pad.SetNet(net(pins[n]))
        if ref.startswith('D'):
            pad.SetPinFunction({'1':'K','2':'A'}[n])
        if ref=='Q1':
            pad.SetPinFunction({'1':'G','2':'S','3':'D'}[n])
        padmap[ref+'.'+n]=local(pad.GetPosition())
    parts[ref]=f
    x,y=world(p)
    manifest.append(dict(ref=ref,value=value,footprint=footprint,side='F.Cu' if side==F else 'B.Cu',
                         x_mm=x,y_mm=y,rot_deg=f.GetOrientationDegrees(),assembly_group=group,
                         led_color=color,led_phase=phase,model=model))

def xy(p):
    return padmap[p] if isinstance(p,str) else p

def route(n,*path,w=.3,layer=B):
    for a,b in zip(path,path[1:]):
        a,b=xy(a),xy(b)
        if dist(a,b)<.0001:
            continue
        t=k.PCB_TRACK(board)
        t.SetStart(pt(a))
        t.SetEnd(pt(b))
        t.SetNet(net(n))
        t.SetLayer(layer)
        t.SetWidth(mm(w))
        board.Add(t)

def via(n,p):
    v=k.PCB_VIA(board)
    v.SetPosition(pt(p))
    v.SetWidth(mm(.68))
    v.SetDrill(mm(.30))
    v.SetLayerPair(F,B)
    v.SetNet(net(n))
    board.Add(v)
    return p

STACKUP="""(stackup
            (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
            (layer "F.Paste" (type "Top Solder Paste"))
            (layer "F.Mask" (type "Top Solder Mask") (color "#004334F2") (thickness 0.01))
            (layer "F.Cu" (type "copper") (thickness 0.035))
            (layer "dielectric 1" (type "core") (thickness 1.51)
                (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
            (layer "B.Cu" (type "copper") (thickness 0.035))
            (layer "B.Mask" (type "Bottom Solder Mask") (color "#004334F2") (thickness 0.01))
            (layer "B.Paste" (type "Bottom Solder Paste"))
            (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
            (copper_finish "ENIG")
            (dielectric_constraints no)
        )"""
def save():
    assert k.SaveBoard(str(PCB),board)
    data=PCB.read_text()
    if '(stackup' not in data:
        PCB.write_text(data.replace('(setup\n', '(setup\n\t\t'+STACKUP+'\n',1))
    PCB.with_suffix('.kicad_prl').unlink(missing_ok=True)
    bounds=board.GetBoardEdgesBoundingBox()
    x,y=world(HOLE)
    info=dict(title='圣诞鹈鹕夜骑彩灯板 / Christmas Pelican Bike Light',
              thickness_mm=1.6,layers=2,soldermask='Green',finish='ENIG',
              bbox_mm=dict(min_x=k.ToMM(bounds.GetLeft()),max_x=k.ToMM(bounds.GetRight()),
                           min_y=k.ToMM(bounds.GetTop()),max_y=k.ToMM(bounds.GetBottom())),
              lanyard_hole_mm=dict(x=x,y=y,diameter=3.2,plated=False),
              components=manifest)
    (BUILD/'components_manifest.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
