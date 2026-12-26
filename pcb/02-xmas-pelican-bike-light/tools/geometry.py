"""Mechanical geometry in mm. Positive y points down the drawing sheet."""
from math import sin, cos, radians, degrees, atan2, hypot, sqrt, asin, dist
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union

REAR, FRONT = (39, 88.5), (108, 88.5)
CRANK = (65, 87.5921)
WHEELS = [(REAR, -74), (FRONT, -116)]
RIM_R, WINDOW_R, SPOKE, FILLET = 20, 16.6, 3.4, 1.9
POM, HOLE, SUN = (19.5, 32), (18.2, 29.7), (52, 48)
BRIM = (71, 50)
HEAD, TAIL = (94, 53.5), (8, 48.8)

def point(p, r, a):
    return p[0] + r*cos(radians(a)), p[1] + r*sin(radians(a))

def curve(*path, steps=48):
    """Build a chain of straight lines and cubic segments."""
    out = [path[0]]
    for seg in path[1:]:
        if len(seg) == 2:
            out.append(seg)
            continue
        x, y = out[-1]
        a, b, c, d, e, f = seg
        for i in range(1, steps+1):
            t = i/steps
            s = 1-t
            out.append((s**3*x+3*t*s*s*a+3*t*t*s*c+t**3*e,
                        s**3*y+3*t*s*s*b+3*t*t*s*d+t**3*f))
    return out

def disk(p, r):
    return Point(p).buffer(r, quad_segs=90)

def tube(w, *path):
    return LineString(curve(*path)).buffer(w/2, quad_segs=32)

def silhouette():
    bird = Polygon(curve(
        (11, 62.5), (4.5, 62.5), (1.8,62.5,0.5,60.0,1.3,57.6),
        (2.8,53,1.2,49,4.4,45.3),
        (7.4,42.1,11,44.1,15,44),
        (26,44.8,32.5,35.1,44.8,33.8),
        (46.3,33.5,46,32.8,44.9,31.6),
        (41,27.5,36,28.1,33.8,23),
        (32,12,56,0.5,72,3.3),
        (78.2,4.5,74.5,10.9,81.5,14.2),
        (92.2,19.3,118,19.4,131.6,30.2),
        (133.7,31.9,132.1,34.8,129.9,34.0),
        (124,31.4,115.6,33.9,102.3,36.3),
        (88,39,80,37.6,74.5,34.7),
        (72.3,33.5,71.4,34.9,73.1,36.6),
        (81.1,44.5,82.4,53.7,73,59.9),
        (63.1,66.5,48.5,67.2,37.1,64.5),
        (31.7,63.3,25.5,62.5,18.5,62.5),
        (11,62.5)))
    hat = Polygon(curve(
        (16.4,29), (16.8,20,11.8,15.4,19.1,8.1),
        (26.7,0.6,44.6,-1.9,64.5,2.6),
        (72,4,73,5,71.1,7.5),
        (65,11,45,23,37,24.2),
        (31.9,21.3,30.4,17.4,28.5,18.3),
        (25,20.3,24.3,25.5,23.1,30.2),
        (16.4,29)))
    # Crown and brim, with an undercut on the left to define the fold.
    brim = LineString([point(BRIM,43,i) for i in range(217,273)]).buffer(4.55,quad_segs=32)
    frame = [
        tube(3.9,REAR,point(REAR,25,-74)), tube(3.9,REAR,CRANK),
        tube(4.5,(44,62),CRANK,(91.6,55)),
        tube(3.8,(58,65),(91,55)),
        tube(4.4,FRONT,point(FRONT,44,-116)),
        tube(3.8,(77,48),(82.5,44.5,86.3,44.3,88.3,46),
             (90.7,48.4,87.5,49.5,89.2,52),(91.6,56.1)),
        disk(HEAD,5.3), disk(CRANK,5.7),
        tube(3.6,(60.3,82.4),(70.6,93.7)), tube(3.7,(68.8,93.7),(73.4,93.7))]
    united=unary_union([bird,hat,brim,disk(POM,7.3),*frame,
                        disk(REAR,RIM_R),disk(FRONT,RIM_R)])
    # Remove tiny slivers and use a 3.3 mm diameter tool envelope at concave joins.
    united=united.buffer(1.65,quad_segs=32).buffer(-1.65,quad_segs=32)
    assert united.geom_type=='Polygon' and united.is_valid
    return united

def window(center,a):
    """Six tangent pieces per window, including three true circular fillets.
    Erode the wedge by the fillet radius, then sweep the tool along that locus.
    """
    b=a+72
    r, h = FILLET, SPOKE/2 + FILLET
    alpha = degrees(asin(h/(WINDOW_R-r)))
    outer1=point(center,WINDOW_R-r,a+alpha)
    outer2=point(center,WINDOW_R-r,b-alpha)
    inner=point(center,h/sin(radians(36)),a+36)
    first=point(inner,r,a-90)
    return [
        (first, point(outer1,r,a-90)),
        (point(outer1,r,a-90), point(outer1,r,a-45+alpha/2),point(center,WINDOW_R,a+alpha)),
        (point(center,WINDOW_R,a+alpha), point(center,WINDOW_R,a+36),point(center,WINDOW_R,b-alpha)),
        (point(center,WINDOW_R,b-alpha),point(outer2,r,b+45-alpha/2),point(outer2,r,b+90)),
        (point(outer2,r,b+90),point(inner,r,b+90)),
        (point(inner,r,b+90),point(inner,r,a+216),first)]

def fit(path,tolerance=0.014):
    """Fit circular arcs or straight pieces to a dense outline. Reject inflections."""
    pts=list(path)
    first=0
    while first<len(pts)-1:
        end=first+1
        best=pts[first],pts[end]
        for last in range(first+2,len(pts)):
            x,y=pts[first]
            u,v=pts[last][0]-x,pts[last][1]-y
            length=hypot(u,v)
            if length<1e-6:
                break
            local=[(p[0]-x,p[1]-y) for p in pts[first+1:last]]
            if max(abs(u*b-v*a) for a,b in local)<=tolerance*length and all(
                    0<=a*u+b*v<=length**2 for a,b in local):
                best=pts[first],pts[last]
            else:
                a,b=local[len(local)//2]
                det=2*(a*v-b*u)
                if abs(det)<1e-8:
                    break
                cx=((a*a+b*b)*v-(u*u+v*v)*b)/det
                cy=((u*u+v*v)*a-(a*a+b*b)*u)/det
                radius=hypot(cx,cy)
                if radius<0.8 or radius>2000 or length<0.28:
                    break
                if any(abs(hypot(ix-cx,iy-cy)-radius)>tolerance for ix,iy in local):
                    break
                if any(not 0<=ix*u+iy*v<=length*length for ix,iy in local):
                    break
                if any(hypot(p[0]-q[0],p[1]-q[1])**2>8.05*radius*tolerance for
                       p,q in zip(pts[first:last],pts[first+1:last+1])):
                    break
                best=pts[first],(x+a,y+b),pts[last]
            end=last
        yield best
        first=end

if __name__ == '__main__':
    form=silhouette()
    print(form.bounds,form.area,len(form.interiors))
    for loop in [form.exterior,*form.interiors]:
        seg=list(fit(loop.coords))
        print(loop.bounds, len(loop.coords),len(seg),min(dist(s[0],s[-1]) for s in seg))
