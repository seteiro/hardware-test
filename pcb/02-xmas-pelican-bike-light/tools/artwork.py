"""Silk engraving and solder-mask apertures over the ground plane."""
from board import *
from shapely.ops import split

def painted(g,layer=WHITE):
    # Divide negative space into simple Gerber regions with no slit polygons.
    if g.geom_type!='Polygon':
        for item in g.geoms:
            painted(item,layer)
    elif g.interiors:
        x=Polygon(g.interiors[0]).representative_point().x
        painted(split(g,LineString([(x,-5),(x,115)])),layer)
    elif g.area>.002:
        shape(list(g.simplify(.008).exterior.coords)[:-1],layer)

def star(p,r,angle=0,layer=WHITE):
    shape([point(p,r if i%2==0 else r*.305,angle+i*45) for i in range(8)],layer)

def flake(p,r,angle=-90,layer=WHITE):
    thick=max(.16,r*.071)
    for i in range(6):
        a=angle+60*i
        polyline(point(p,.12*r,a),point(p,r,a),w=thick,layer=layer)
        for sign in [-1,1]:
            q=point(p,.53*r,a)
            polyline(q,point(q,.34*r,a+47*sign),w=thick,layer=layer)
        if r>2.45:
            dot(point(p,r,a),.15,layer)
    ring(p,r*.22,thick,layer)

def cap(leds):
    # Knit ribbing and sewn hem on the crown.
    draw((17.95,24.5),(18.8,18,14.2,14.4,20.4,8.95),(26.5,3.4,43,-.95,61,3.3),w=.34)
    draw((20.5,24.1),(21.9,15.9,24.6,13.6,29.9,15.5),(31.5,16,32.7,17.2,33.3,18),w=.28)
    draw((19.25,22.75),(18.9,16.4,20.1,12.6,23.5,11.7),w=.19)
    draw((29.8,14.8),(31.7,14.7,33.6,15.4,34.3,16.3),w=.17)
    flake((30.7,9.4),3.7,-73)
    flake((44.1,5.9),2.55,-100)
    for x,y,r in [(20.8,12.1,.8),(24.6,9.3,.48),(36.8,8.5,1.65),
                  (39,4.3,.65),(49,4.1,.85),(24,13.8,.64),(35,12.5,.52)]:
        star((x,y),r,12)
    for x,y in [(21.8,10),(26.8,11.2),(26.5,7.5),(34.5,6.1),(35.8,4.2),
                (38.9,9.6),(41,7),(46.5,3.5),(40,11),(53,3.6),(38,6.1)]:
        dot((x,y),.2)
    # White fleece across the curved band. The green eyelets are mask left in place.
    fleece=unary_union([disk(point(BRIM,43,a),3.48) for a in range(217,274,4)])
    for p in leds[:3]:
        fleece=fleece.difference(disk(p,2.34))
    for i,a in enumerate((228,233,238,250,255,260)):
        p=point(BRIM,43,a)
        r=1.72 if i%3==1 else .67
        fleece=fleece.difference(Polygon([point(p,r if j%2==0 else r*.34,a+45*j) for j in range(8)]))
    for a in range(219,273,4):
        for r in (40.46,45.54):
            if all(dist(point(BRIM,r,a),led)>2.88 for led in leds):
                fleece=fleece.difference(disk(point(BRIM,r,a),.22))
    painted(fleece)
    pom=unary_union([disk(point(POM,4.92,i),1.64) for i in range(0,360,30)]+[disk(POM,5.15)])
    pom=pom.difference(disk(HOLE,2.6)).difference(disk(leds[3],2.4))
    for x,y,r in [(22.9,29.6,1.15),(15.7,34.3,1.10),(24.1,33,.53),(17,36,.48)]:
        pom=pom.difference(Polygon([point((x,y),r if i%2==0 else r*.3,i*45) for i in range(8)]))
    painted(pom)
    ring(HOLE,2.12,.25)

def face():
    eye=(62.65,19.65)
    # Eye, specular star and brows.
    ring(eye,3.5,.52)
    ring(eye,2.73,.28,GOLD)
    dot((63.65,18.52),.74)
    dot((62.14,20.37),.32)
    draw((57.8,17.6),(58.4,15.3,61.5,13.15,64.8,14.1),w=.44)
    draw((60.3,14.45),(61.3,13.56,62.7,13.36,63.65,13.42),w=.18)
    for i in range(3):
        polyline((55.2+1.28*i,24.3),(54.55+1.28*i,25.6),w=.31)
    # Sweep down the long upper mandible and hook at its tip.
    draw((72.55,13.0),(77.4,18,85.8,18.65,96.2,20.45),
         (107.3,22.3,122.35,24.7,130.75,31.45),w=.36)
    draw((72.55,13),(74.7,21.2,65.2,24.2,65.35,27.3),
         (65.7,31.5,84,40.3,106,34.1),(117,31.9,126,29.8,130.75,31.45),w=.38)
    draw((66.1,26),(75.4,24.2,107.3,25.95,129.1,30.95),w=.48)
    draw((73,27.8),(84.35,27.0,107.25,28.25,120.6,30.0),w=.23,layer=GOLD)
    draw((72,29.45),(82.35,36.92,100.2,34.4,110,31.54),w=.26)
    draw((76.6,30.25),(81,32.3,86.3,32.85,89.2,32.7),w=.17)
    draw((71.8,23.25),(72.8,22.35,73.45,21.85,73.82,20.84),w=.34)
    draw((76,17.75),(78.25,19.6,81,20.6,84.4,21.1),w=.2)
    # Lower jaw, soft collar and three points of down.
    draw((42.4,28.35),(45.35,29.05,46.3,33.3,49.8,33.35),
         (48.45,32.65,48.35,31.15,48.42,30.15),
         (51,32.65,54.45,32.93,56.28,31.75),
         (55,31.45,54.3,30.96,53.75,30.0),
         (58.2,31.45,61.1,29.84,62.85,27.5),w=.36)
    draw((64.05,29.55),(65.4,32.75,69.55,34.1,71.6,37.4),
         (74.25,41,78.2,42.7,78,49.8),
         (77.75,54.15,74.8,57.4,70.45,59.12),w=.36)
    draw((65.7,34.1),(68.8,36.65,69.55,38.55,70.1,40.1),w=.19)
    star((51.1,25.45),1.65,7)
    dot((53.1,22.75),.27)
    dot((48.9,27.05),.22)

def medallion():
    ring(SUN,4.68,.34)
    ring(SUN,5.63,1.10,GOLD)
    ring(SUN,6.53,.20)
    for i in range(24):
        a=i*15
        r=10.38 if i%6==0 else (9.56 if i%2==0 else 8.12)
        if i%2==0:
            shape([point(SUN,7,a-3.5),point(SUN,r,a),point(SUN,7,a+3.5)],GOLD)
            dot(point(SUN,r+.36,a),.20,GOLD)
        else:
            polyline(point(SUN,7.1,a),point(SUN,r,a),w=.28)
            dot(point(SUN,r+.74,a),.19)
    for a in (36,54,126,144,216,234,306,324):
        dot(point(SUN,10.15,a),.17)

def breast():
    # Layered flight feathers curl back over the saddle.
    draw((43.6,35.95),(34.35,37,29.2,44.68,14.2,45.55),
         (19.6,50.11,29.7,47.65,35.75,44.1),w=.36)
    draw((38.7,38.5),(35.2,40.1,29.8,44.7,22.3,45.62),w=.2)
    draw((34.8,44.69),(30.18,48.9,25.2,50.85,17.31,50.35),
         (20.4,53.7,30.5,54.35,38.12,48.25),w=.36)
    draw((32.6,49.65),(30.17,50.78,27.35,51.65,24,51.6),w=.18)
    draw((34.64,50.6),(33.1,52.37,30.6,54.58,23.77,55.5),
         (29.85,58.03,37.15,55.52,40.84,52.45),w=.36)
    draw((37.6,54.63),(36.6,56,35,56.85,33.1,57.51),
         (38.6,58.54,42.32,56.42,43.61,55.34),w=.28)
    flake((68.6,48.9),4.3,-80)
    flake((21.3,57.36),2.55,-68)
    for x,y,r in [(63.6,41.45,1.77),(74.4,46.4,.82),(63.5,53.8,1.26),
                  (70.3,55.5,1.38),(36.2,45.76,1.0),(40,42,.88),(27.2,58.55,.68),
                  (17.76,54.2,.58),(57.4,34.7,.82),(62,37.3,.51)]:
        star((x,y),r)
    for p in [(60,38.1),(61.3,35.3),(64.8,38.8),(66.5,42.6),(71.6,43.9),
              (64,46.86),(72.6,53.4),(75,49.5),(74.4,51.4),(66.7,55.7),
              (61.1,56.1),(38.8,50),(42.1,40.2),(39.4,46.2),(24.8,57.55),
              (30.3,58.6),(19.2,53.9)]:
        dot(p,.21)
    label((48.8,60.64),'MERRY CHRISTMAS · PELICAN BIKE LIGHT',1.38,.24,WHITE,width=.965)
    draw((35.5,62.32),(45.9,65.65,57.3,65.17,65.05,62.37),w=.22)
    for x in [6.18,14.82]:
        for y in [56.35,60.15]:
            for a in [0,90,180,270]:
                polyline(point((x,y),1.18 if a%180 else .88,a),point((x,y),1.58,a),w=.18)
    flake((10.5,58.25),2.45)
    # Lamp bezels with studded rims.
    for c in (HEAD,TAIL):
        ring(c,3.86,.34)
        for a in range(0,360,30):
            dot(point(c,4.45,a),.175)

def bicycle():
    for center,theta in WHEELS:
        # Engraved sidewalls and inset brass pinstripes.
        ring(center,19.12,.26)
        ring(center,17.55,.29,GOLD)
        for i in range(5):
            a=theta+72*i
            arc(center,18.34,a+10,a+62,.32)
            for offset in (-5,0,5):
                dot(point(center,18.34,a+offset),.25)
            polyline(point(center,4.2,a),point(center,14.4,a),w=.28)
            dot(point(center,15.33,a),.37,GOLD)
            dot(point(center,3.3,a),.23)
        ring(center,2.53,.38)
        ring(center,1.64,.43,GOLD)
        star(center,.88,7)
    # Chain, cranks and seat stays.
    ring(CRANK,4.55,.32)
    ring(CRANK,3.63,.29,GOLD)
    ring(CRANK,1.68,.48)
    dot(CRANK,.84,GOLD)
    for i in range(12):
        dot(point(CRANK,2.73,30*i),.27)
    for dy in (-1.05,1.05):
        for i in range(12):
            x=43.65+1.29*i
            y=88.5-(x-39)*.03492+dy
            polyline((x,y),(x+.6,y-.021),w=.19)
    polyline((60.35,82.5),(61.2,83.38),w=.79)
    polyline((68.79,91.57),(70.85,93.73),w=.79)
    polyline((68.65,93.73),(73.33,93.73),w=.83)
    polyline((48.8,67.5),(60.2,81.1),w=.46)
    polyline((69.0,82.3),(88.43,59.16),w=.55)
    polyline((72.4,60.63),(87.48,56.07),w=.35)
    polyline((45.5,66.8),(44.69,69.45),w=.36)
    polyline((94.35,60.4),(99.02,70.0),w=.46)
    draw((79.25,46.78),(82.5,44.87,86.3,44.3,88.3,46),
         (90.7,48.4,87.5,49.5,89.2,52),(90.07,53.55),w=.37)
    for i in range(5):
        x=80.47+i*.66
        y=46.3-.31*i
        polyline((x-.23,y-.64),(x+.23,y+.64),w=.25)

def reverse(leds):
    for i,p in enumerate(leds):
        x,y=p
        if i<3:
            label((x,y+2.65),'D'+str(i+3)+'  /  '+['R','G','W'][i])
        else:
            label((19.5,37.1),'D6  /  R')
    label((8,46.57),'D2   RED')
    label((94,51.25),'D1   WHITE')
    label((52,45.87),'LDR1')
    label((21.25,59.38),'5 V   USB-C',1,.16)
    label((32.4,53.6),'74HC132D',1.2,.2)
    label((32.4,56.37),'DUSK SWITCH',.86,.14)
    # Reinforce library triangles with outboard pin-one dots.
    dot((61.43,51.31),.35,BACK)
    dot((60.96,39.45),.31,BACK)
    label((91.5,27.57),'PELICAN   /   01',1.6,.27)
    label((91.5,30.77),'CHRISTMAS  EDITION',.9,.145)
    flake((76.6,27.57),2.8,-72,BACK)
    flake((106.4,27.57),2.8,-72,BACK)
    for center,angle in WHEELS:
        ring(center,18.3,.25,BACK)
        ring(center,2.62,.28,BACK)
        star(center,1.76,angle,BACK)
        for i in range(5):
            a=angle+i*72
            for r in (4.55,14.63,18.3):
                dot(point(center,r,a),.32,BACK)
    ring(CRANK,3.9,.25,BACK)
    flake(CRANK,2.7,-82,BACK)

def decorate(leds):
    cap(leds)
    face()
    medallion()
    breast()
    bicycle()
    reverse(leds)
