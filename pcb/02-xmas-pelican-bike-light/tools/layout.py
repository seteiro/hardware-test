"""Placement and point-to-point routes. Front anchors are footprint origins."""
from board import *
USB, LOGIC, SENSOR, BIKE, HAT = 'power_usbc','logic_passives','sun_sensor','bike_lights','xmas_hat_leds'
RES='Resistor_SMD:R_0805_2012Metric'
CAP='Capacitor_SMD:C_0805_2012Metric'
HATLED='LED_SMD:LED_0805_2012Metric'
ANGLES=[222,244,266]
HATPOS=[point(BRIM,43,a) for a in ANGLES]+[(20.6,34.8)]

def place():
    put('LDR1','LDR 7x6mm P5.08','OptoDevice:R_LDR_7x6mm_P5.1mm_Vertical',
        (SUN[0]-2.54,SUN[1]),0,'+5V SUN_NODE',SENSOR,F)
    for ref,center,model,color in [('D1',HEAD,'_Clear','Cool White'),('D2',TAIL,'','Deep Red')]:
        put(ref,'5mm '+color,'LED_THT:LED_D5.0mm'+model,(center[0]-1.27,center[1]),0,
            ref+'_K LAMP_5V',BIKE,F,color,'steady')
    for i,(p,color,phase) in enumerate(zip(HATPOS,['Red','Green','Warm White','Red'],'ABAB')):
        angle=270-ANGLES[i] if i<3 else 0
        put('D'+str(3+i),color,HATLED,p,angle,'OSC_'+phase+' D'+str(3+i)+'_A',HAT,F,color,phase)

    put('J1','USB-C 5V','Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal',
        (10.5,59.35),180,{'A5':'CC1','B5':'CC2','A9':'+5V','B9':'+5V',
                          'A12':'GND','B12':'GND','SH':'GND'},USB,legend=(3.8,59.4))
    put('R1','5.1k',RES,(12.4,53.5),0,'CC1 GND',USB,legend=(12.4,51.6))
    put('R2','5.1k',RES,(8.6,53.5),180,'CC2 GND',USB,legend=(8.9,51.6))
    put('C1','10uF',CAP,(17,53.5),0,'+5V GND',USB,legend=(17,51.6))
    put('U1','74HC132D','Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',(65.5,47.5),0,
        'SUN_NODE SUN_NODE NIGHT_EN NIGHT_EN NIGHT_EN NIGHT_EN_N GND '
        'OSC_A NIGHT_EN RC_OSC OSC_B NIGHT_EN OSC_A +5V',LOGIC,legend=(65.5,41.75))
    put('Q1','AO3401','Package_TO_SOT_SMD:SOT-23',(58.7,40.4),180,
        'NIGHT_EN_N +5V LAMP_5V',LOGIC,legend=(58.7,37.75))
    put('C2','100nF',CAP,(67.025,53.85),180,'+5V GND',LOGIC,legend=(70.1,53.85))
    put('R3','100k',RES,(58.65,51.31),180,'SUN_NODE GND',LOGIC,legend=(58.65,53.15))
    put('R4','220k',RES,(71.25,44.96),-90,'OSC_A RC_OSC',LOGIC,legend=(71.25,42.15))
    put('C3','2.2uF',CAP,(74.15,44.96),90,'RC_OSC GND',LOGIC,legend=(74.15,42.15))
    put('R5','150R',RES,(93,58.25),0,'D1_K GND',BIKE,legend=(93,56.5))
    put('R6','220R',RES,(4.5,53.1),-90,'D2_K GND',BIKE,legend=(4.5,50.2))
    for i,p in enumerate(HATPOS):
        pos=point(p,2.3575,ANGLES[i]-270) if i<3 else (22.96,34.8)
        pos=(pos[0]-2.45,pos[1])
        put('R'+str(i+7),['680R','510R','510R','680R'][i],RES,pos,180,
            'D'+str(3+i)+'_A +5V',HAT,legend=(pos[0],pos[1]-1.85))

def feed():
    route('CC1','J1.A5',(11,54.4),(11.4875,53.9125),'R1.1')
    route('CC2','J1.B5',(10,54.4),(9.5125,53.9125),'R2.1')
    route('+5V','J1.A9',(8.98,57.15),(9.58,57.75),(11.42,57.75),
          (12.02,57.15),'J1.B9',(12.02,55.53),(12.5,55.05),(15.55,55.05),
          (16.05,54.55),'C1.1',w=.45)
    route('+5V','C1.1',(16.05,52.45),(20.5,48),(42,48),(44,50),(47.46,50),'LDR1.1',w=.48)
    route('+5V','LDR1.1',(49.46,52),(53.15,55.69),(66.135,55.69),'C2.1','U1.14',w=.42)
    route('+5V','LDR1.1',(49.46,46.34),(51.35,44.45),(57.5,44.45),(59.6375,42.3125),'Q1.2',w=.4)
    route('SUN_NODE','LDR1.2',(55.75,48),(56.95,49.2),(58.56,49.2),
          (59.5625,50.2025),'R3.1','U1.1','U1.2',w=.25)
    route('NIGHT_EN','U1.3','U1.4','U1.5',w=.26)
    route('NIGHT_EN','U1.4',(64.75,47.5),(65.5,46.75),(65.5,45.71),
          (66.25,44.96),'U1.9',w=.26)
    route('NIGHT_EN',(65.5,46.75),(65.5,48.02),(66.25,48.77),'U1.12',w=.26)
    route('NIGHT_EN_N','U1.6',(61.9,44.96),(61.2,44.26),(61.2,40.25),
          (60.4,39.45),'Q1.1',w=.26)
    route('RC_OSC','U1.10',(69.6,46.23),(69.96,45.87),'R4.2','C3.1',w=.25)
    route('OSC_A','U1.8',(69.45,43.69),(69.8075,44.0475),'R4.1',w=.26)
    route('OSC_A',(67.975,42.45),(66.10,44.325),via('OSC_A',(66.10,50.04)),layer=F,w=.25)
    route('OSC_A',(66.10,50.04),'U1.13',w=.25)
    route('OSC_A','U1.8',via('OSC_A',(67.975,42.45)),w=.26)
    route('OSC_B','U1.11',via('OSC_B',(70.3,47.50)),w=.26)
    via('GND',(64.55,43.69))
    via('GND',(64.6,53.85))

def lamps():
    route('D2_K','D2.1',(5.8,48.8),(4.5,50.1),'R6.1',w=.35)
    route('D1_K','D1.1',(92.73,55.5),(92.0875,56.1425),'R5.1',w=.35)
    route('LAMP_5V','Q1.3',(52,40.4),(48.4,44),(29.5,44),(27.5,46),
          (12.07,46),'D2.2',w=.4)
    route('LAMP_5V','Q1.3',(57.7625,39.2),(59.4625,37.5),
           (70.65,37.5),(77.35,44.2),via('LAMP_5V',(77.35,45.85)),w=.4)
    route('LAMP_5V',(77.35,45.85),(79.95,45.85),
          (81.1,45.05),(86.9,45.05),(88.75,46.9),(88.75,50.7),
          (91.15,53.1),(91.15,55.05),(93.72,55.05),'D1.2',layer=F,w=.38)

def fairy():
    for i,p in enumerate(HATPOS):
        ref='D'+str(3+i)
        n=ref+'_A'
        a=xy(ref+'.2')
        end=(a[0]+1.42*cos(radians(270-ANGLES[i])),a[1]-1.42*sin(radians(270-ANGLES[i]))) if i<3 else (22.96,34.8)
        r='R'+str(7+i)+'.1'
        route(n,ref+'.2',via(n,end),layer=F,w=.24)
        route(n,end,r,w=.24)

    route('+5V','R10.2',(17.5,34.8),(16.45,33.75),(16.45,33.10),(14.7,31.35),
          (14.7,28.15),(19.2,23.65),(19.2,18),(24.7,12.5),(30.3,12.5),
          (37.255,19.455),'R7.2',w=.34)
    route('+5V','R7.2',(38,18.737),(38,17.2),(44.88,10.32),'R8.2',w=.34)
    route('+5V','R8.2',(54.1,7.1),(61.8,7.1),'R9.2',w=.34)
    route('+5V','R8.2',(50.905,15.3),(47,19.205),via('+5V',(47,35)),w=.34)
    route('+5V',(47,35),(40,42),via('+5V',(40,46)),layer=F,w=.34)
    route('+5V',(40,46),(40,48),w=.34)
    route('OSC_A','D3.1',(38.417463,22.6),(40.817463,25),(55.5,25),
          (58,27.5),(58,32.475),(67.975,42.45),layer=F,w=.26)
    route('OSC_A',(55.5,25),(57.3,23.2),(57.3,19.16),(67.065256,9.394744),'D5.1',layer=F,w=.26)
    route('OSC_B','D4.1',(48.55,11.762829),(42.5,17.812829),(36.5,17.812829),
          (33,14.312829),(25.5,14.312829),(21.1,18.712829),(21.1,24.9),
          (22.2,26),(22.2,31.4),(19.6625,33.9375),'D6.1',layer=F,w=.26)
    route('OSC_B','D4.1',(51.307421,10.45),(56.5,5.257421),(63,5.257421),
          (64,4.257421),(70.55,4.257421),(71.9,5.607421),(71.9,10.4),
          (70.3,12),(70.3,47.5),layer=F,w=.26)

def generate():
    mechanics()
    place()
    feed()
    lamps()
    fairy()
    from artwork import decorate
    decorate(HATPOS)
    save()

if __name__=='__main__':
    generate()
