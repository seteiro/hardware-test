"""Build the PCB, refill, gate in an empty directory, then generate release files."""
from collections import Counter
import hashlib
import subprocess
import shutil
import struct
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image
from layout import *

# Independent circuit specification. Repeated mechanical shield slots count separately.
EXPECTED = {
    'GND':'J1.A12 J1.B12 J1.SH J1.SH J1.SH J1.SH R1.2 R2.2 R3.2 C1.2 C2.2 C3.2 R5.2 R6.2 U1.7',
    '+5V':'J1.A9 J1.B9 C1.1 C2.1 U1.14 Q1.2 LDR1.1 R7.2 R8.2 R9.2 R10.2',
    'CC1':'J1.A5 R1.1', 'CC2':'J1.B5 R2.1',
    'SUN_NODE':'LDR1.2 R3.1 U1.1 U1.2',
    'NIGHT_EN':'U1.3 U1.4 U1.5 U1.9 U1.12',
    'NIGHT_EN_N':'U1.6 Q1.1',
    'LAMP_5V':'Q1.3 D1.2 D2.2',
    'D1_K':'D1.1 R5.1', 'D2_K':'D2.1 R6.1',
    'RC_OSC':'U1.10 R4.2 C3.1',
    'OSC_A':'U1.8 U1.13 R4.1 D3.1 D5.1', 'OSC_B':'U1.11 D4.1 D6.1',
    'D3_A':'D3.2 R7.1','D4_A':'D4.2 R8.1','D5_A':'D5.2 R9.1','D6_A':'D6.2 R10.1'
}
DRC='pcb drc --refill-zones --save-board --severity-all --all-track-errors --format json --exit-code-violations -o'.split()

def cli(*args,cwd=BUILD):
    result=subprocess.run([CLI,*args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if result.returncode:
        print(result.stdout)
        raise SystemExit(result.returncode)
    return result.returncode

def audit_drc():
    cli(*DRC,'project-drc.json',PCB.name)
    assert json.loads(PRO.read_text())['board']['design_settings']['drc_exclusions']==[]
    # This directory is intentionally external and ephemeral. It contains just one file at launch.
    with TemporaryDirectory(dir='/tmp',prefix='pelican-drc-') as t:
        temp=Path(t)
        shutil.copyfile(PCB,temp/PCB.name)
        assert [p.name for p in temp.iterdir()]==[PCB.name]
        status=cli(*DRC,'drc.json',PCB.name,cwd=temp)
        report=json.loads((temp/'drc.json').read_text())
        assert report['violations']==[] and report['unconnected_items']==[]
        assert 'exclusion' in report['included_severities']
        shutil.copyfile(temp/'drc.json',BUILD/'drc.json')
    return dict(kicad=report['kicad_version'],date=report['date'],
                initial_files=[PCB.name],command=' '.join(['kicad-cli',*DRC,'drc.json',PCB.name]),
                exit_code=status,violations=0,warnings=0,exclusions=0,unconnected_items=0,
                sha256=hashlib.sha256(PCB.read_bytes()).hexdigest())

def audit_board(b):
    data=json.loads((BUILD/'components_manifest.json').read_text())
    items={r['ref']:r for r in data['components']}
    pads=Counter()
    for part in b.GetFootprints():
        ref=part.GetReference()
        row=items[ref]
        assert part.GetFPIDAsString()==row['footprint']
        assert part.GetValue()==row['value']
        assert part.GetLayer()==(F if row['side']=='F.Cu' else B)
        assert dist(k.ToMM(part.GetPosition()),(row['x_mm'],row['y_mm']))<.00001
        assert abs((part.GetOrientationDegrees()-row['rot_deg']+180)%360-180)<1e-6
        assert part.Models().size()==1
        assert part.Models()[0].m_Filename==row['model']
        assert (SUPPORT/'3dmodels'/row['model'].split('/',1)[1]).is_file()
        for pad in part.Pads():
            n=pad.GetNumber()
            pads[(pad.GetNetname(),ref+'.'+n)]+=1
            if ref.startswith('D'):
                assert pad.GetPinFunction()=={'1':'K','2':'A'}[n]
                if ref in ('D1','D2') and n=='1':
                    assert pad.GetShape()==k.PAD_SHAPE_RECT
            if ref=='Q1':
                assert pad.GetPinFunction()=={'1':'G','2':'S','3':'D'}[n]
    target=Counter((name,pin) for name,entries in EXPECTED.items() for pin in entries.split())
    assert pads==target,(pads-target,target-pads)
    assert len(items)==len(b.GetFootprints())==23
    # Verify decorative openings with an extra 30 µm registration margin.
    zones={z.GetLayer():z.GetFilledPolysList(z.GetLayer()) for z in b.Zones()}
    assert set(zones)=={F,B}
    marks=[s for s in b.GetDrawings() if s.GetLayer()==GOLD]
    for s in marks:
        p=k.SHAPE_POLY_SET()
        s.TransformShapeToPolygon(p,GOLD,mm(.03),mm(.003),k.ERROR_OUTSIDE)
        assert p.OutlineCount()>0
        p.BooleanSubtract(zones[F])
        assert p.OutlineCount()==0,local(s.GetStart())
    # Intersection with a 3.10 mm radius clearance disc must be empty on both layers.
    guard=k.SHAPE_POLY_SET()
    guard.NewOutline()
    for a in range(360):
        guard.Append(pt(point(HOLE,3.11,a)))
    for layer in (F,B):
        clip=k.SHAPE_POLY_SET()
        clip.BooleanIntersection(guard,zones[layer])
        assert not clip.OutlineCount()
        for obj in list(b.GetTracks())+list(b.GetPads()):
            if not obj.IsOnLayer(layer):
                continue
            shape_set=k.SHAPE_POLY_SET()
            obj.TransformShapeToPolygon(shape_set,layer,0,mm(.003),k.ERROR_OUTSIDE)
            shape_set.BooleanIntersection(guard)
            assert not shape_set.OutlineCount()
    outline=k.SHAPE_POLY_SET()
    assert b.GetBoardPolygonOutlines(outline,False)
    assert outline.OutlineCount()==1 and outline.HoleCount(0)==13
    def path(chain):
        return [local(chain.CPoint(i)) for i in range(chain.PointCount())]
    holes=[path(outline.CHole(0,j)) for j in range(outline.HoleCount(0))]
    pcb_shape=Polygon(path(outline.COutline(0)),holes)
    assert pcb_shape.is_valid
    reduced=pcb_shape.buffer(-1.30)
    assert reduced.geom_type=='Polygon' and len(reduced.interiors)==13
    assert not pcb_shape.intersects(box(2.5,62.51,18.5,110))
    windows=[Polygon(h) for h in holes if 116<Polygon(h).area<118]
    assert len(windows)==10
    for c,_ in WHEELS:
        assert sum(Point(c).distance(w.centroid)<17 for w in windows)==5
    bore=[Polygon(h) for h in holes if Polygon(h).area<9]
    assert len(bore)==1 and bore[0].centroid.distance(Point(HOLE))<.005
    margin=Point(HOLE).distance(pcb_shape.exterior)-1.6
    assert margin>=1.5
    edge_arcs=[s for s in b.GetDrawings() if s.GetLayer()==EDGE and s.GetShape()==k.SHAPE_T_ARC]
    assert sum(abs(k.ToMM(s.GetRadius())-1.90)<.001 for s in edge_arcs)>=30
    tracks=list(b.GetTracks())
    return dict(footprints=len(items),pads=sum(pads.values()),nets=len(EXPECTED),verified_netlist=EXPECTED,
                tracks=sum(s.Type()==k.PCB_TRACE_T for s in tracks),vias=sum(s.Type()==k.PCB_VIA_T for s in tracks),
                gold_openings_over_ground=len(marks),connected_outline=True,
                wheel_windows=len(windows),window_corner_mm=FILLET,spoke_mm=SPOKE,rim_mm=round(RIM_R-WINDOW_R,2),
                connected_after_1_3mm_inset=True,lanyard_to_outer_edge_mm=round(margin,3),
                lanyard_copper_gap_gt_mm=1.5,clear_usb_width_mm=16)

def fab(b):
    # Assign the circular profile feature to a dedicated NPTH drill hit for CAM.
    # The working copy never contains a duplicate profile and drill operation.
    out=BUILD/'fab'
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=BUILD,prefix='cam-') as t:
        circles=[g for g in b.GetDrawings() if g.GetLayer()==EDGE and g.GetShape()==k.SHAPE_T_CIRCLE]
        assert len(circles)==1 and k.ToMM(circles[0].GetRadius())==1.6
        hole=k.FootprintLoad(str(SUPPORT/'footprints/MountingHole.pretty'),'MountingHole_3.2mm_M3')
        hole.SetReference('H1')
        hole.SetFPIDAsString('MountingHole:MountingHole_3.2mm_M3')
        hole.Reference().SetVisible(False)
        hole.Value().SetVisible(False)
        hole.SetPosition(circles[0].GetCenter())
        b.Remove(circles[0])
        b.Add(hole)
        assert k.SaveBoard(str(Path(t)/PCB.name),b,True)
        cli(*DRC,'cam-drc.json',PCB.name,cwd=t)
        layers='F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts'
        cli('pcb','export','gerbers','--layers',layers,'--no-protel-ext','-o',str(out)+'/',PCB.name,cwd=t)
        cli('pcb','export','drill','--format','excellon','--excellon-separate-th',
            '--excellon-units','mm','--excellon-oval-format','route','-o',str(out)+'/',PCB.name,cwd=t)
    assert len(list(out.glob('*.gbr')))==9 and len(list(out.glob('*.drl')))==2
    npth=next(out.glob('*-NPTH.drl')).read_text()
    assert 'C3.200' in npth and 'X98.2Y-78.7' in npth,npth
    with ZipFile(BUILD/'xmas_pelican_fab.zip','w',ZIP_DEFLATED) as z:
        for f in sorted(out.iterdir()):
            if f.suffix in ('.gbr','.gbrjob','.drl'):
                z.write(f,f.name)

def models():
    path=BUILD/'xmas_pelican.glb'
    cli('pcb','export','glb','--subst-models','--include-tracks','--include-pads','--include-zones',
        '--include-silkscreen','--include-soldermask','--cut-vias-in-body','--force','-o',path.name,PCB.name)
    blob=path.read_bytes()
    assert struct.unpack_from('<4sII',blob,0)==(b'glTF',2,len(blob))
    g=json.loads(blob[20:20+struct.unpack_from('<I',blob,12)[0]])
    nodes=g['nodes']
    def meshes(node):
        if 'mesh' in node:
            yield g['meshes'][node['mesh']]
        for child in node.get('children',[]):
            yield from meshes(nodes[child])
    refs=[]
    for row in json.loads((BUILD/'components_manifest.json').read_text())['components']:
        ref=row['ref']
        comp=next(n for n in nodes if n.get('name')==ref)
        solid=list(meshes(comp))
        assert any(s['name']==Path(row['model']).stem and s['primitives'] for s in solid)
        refs.append(ref)
    return dict(glb_bytes=len(blob),body_refs=refs,mesh_count=len(g['meshes']))

def render():
    for name in ['top','bottom','iso']:
        extra=['--side',name,'--zoom','1.04'] if name!='iso' else [
            '--rotate','-38,5,12','--pan','0,1.10,0','--perspective','--zoom','1.02']
        # KiCad 10.0.6 rounds the tile grid down. Leave extra transparent border.
        cli('pcb','render','-w','2048','-h','1648','--quality','high',
            '--background','transparent','--use-board-stackup-colors',*extra,
            '-o',name+'.png',PCB.name)
        path=BUILD/(name+'.png')
        with Image.open(path) as raw:
            original=raw.getchannel('A').getbbox()
            assert raw.width>=2000 and raw.height>=1600
            a,b,c,d=original
            assert min(a,raw.width-c)>(raw.width-2000)/2
            assert min(b,raw.height-d)>(raw.height-1600)/2
        subprocess.run(['/usr/bin/sips','--cropToHeightWidth','1600','2000',path],
                       stdout=subprocess.DEVNULL,check=True)
        with Image.open(path) as im:
            assert im.mode=='RGBA' and im.size==(2000,1600)
            xmin,ymin,xmax,ymax=im.getchannel('A').getbbox()
            assert min(xmin,ymin,2000-xmax,1600-ymax)>15
            assert (xmax-xmin,ymax-ymin)==(c-a,d-b)
        print('Rendered',name,flush=True)

def release():
    generate()
    audit={'standalone_drc':audit_drc()}
    b=k.LoadBoard(str(PCB))
    audit['board']=audit_board(b)
    print('Checked electrical and mechanical constraints',flush=True)
    fab(b)
    audit['models']=models()
    (BUILD/'verification.json').write_text(json.dumps(audit,indent=2)+'\n')
    print('Verified CAM and model exports',flush=True)
    render()
    PCB.with_suffix('.kicad_prl').unlink(missing_ok=True)

if __name__=='__main__':
    release()
