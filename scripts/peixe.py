from PIL import Image, ImageDraw
from math import sin,cos,pi,hypot,exp
from bisect import bisect
from urllib.request import urlopen
from pathlib import Path
import re,sys,datetime

html=Path(sys.argv[1]).read_text(encoding='utf8') if len(sys.argv)>1 else urlopen('https://github.com/users/gabocardo/contributions',timeout=25).read().decode()
days=sorted((datetime.date.fromisoformat(d),int(l)) for d,l in re.findall(r'data-date="([0-9-]+)"[^>]*data-level="([0-4])"',html))
assert 364<=len(days)<=371
start=days[0][0]
start-=datetime.timedelta(days=(start.weekday()+1)%7)
W,H=1024,240
base=Image.new('P',(W,H))
base.putpalette(bytes.fromhex('0d1117 171e27 0e4429 006d32 26a641 39d353 12435c 16799d 00caff 55ecff 1396ff 102432 103448 14516a 1c8199 55cddd 104341 146559 209881 55c9a4 203748 345566 172836 0e1923').ljust(768,b'\0'))
draw=ImageDraw.Draw(base)
rocks=[]
for date,v in days:
    i,j=divmod((date-start).days,7)
    x,y=44+round(i*936/max(52,(days[-1][0]-start).days//7)),66+j*18
    draw.rounded_rectangle((x-7,y-7,x+7,y+7),2,v+1)
    if v: rocks.append((x,y))
print(days[0],days[-1],len(rocks))
# Keep the centreline outside inflated obstacles, smoothing outward only.
def lane(side):
    raw=[]
    for x in range(-40,1065):
        free=31+18*sin(x/52+side)+6*cos(x/23)
        if x>550: free=11+8*sin(x/38)
        raw.append(max([free]+[side*(b-120)+(36**2-(a-x)**2)**.5 for a,b in rocks if abs(a-x)<36]))
    return [120+side*sum(raw[x+28:x+53])/25 for x in range(44,981)]
top,bot=lane(-1),lane(1)
path=[(x,top[x-44]) for x in range(44,981)]
def turn(x,a,b,sign):
    return [(x+sign*26*sin(i*pi/100),(a+b)/2+(a-b)/2*cos(i*pi/100)) for i in range(1,100)]


# O percurso desenhado à mão só serve enquanto os dois pares estiverem
# no lugar. Cada quadro ainda passa pelo teste de colisão abaixo.
def original(path):
    def curve(b,c,d,n=90):
        a=path[-1]
        for i in range(1,n+1):
            f=i/n
            g=1-f
            path.append(tuple(g**3*w+3*g*g*f*x+3*g*f*f*y+f**3*z for w,x,y,z in zip(a,b,c,d)))
    path=path[:540-44]
    curve((578,top[495]),(585,77),(692,81))

    curve((745,81),(743,177),(692,177))
    curve((645,177),(644,81),(692,81))
    curve((741,81),(750,114),(780,80))
    curve((828,22),(866,34),(909,34))
    curve((953,34),(967,66),(982,66))
    orbit2=len(path)-1
    def around():
        curve((1018,66),(1018,159),(982,159))
        curve((965,159),(962,137),(962,110))
        curve((962,82),(969,66),(982,66))
    around()

    curve((1015,66),(1026,190),(958,195))
    curve((920,198),(918,218),(885,204))
    curve((850,184),(863,168),(835,173))
    curve((814,178),(785,216),(760,171))
    curve((732,124),(754,176),(689,178))
    curve((638,181),(605,198),(570,161))
    curve((492,72),(456,181),(377,171))
    curve((318,165),(316,80),(374,79))
    curve((430,78),(439,171),(377,171))
    curve((286,171),(261,92),(173,127))
    curve((121,148),(98,bot[0]),(44,bot[0]))
    path+=turn(44,bot[0],top[0],-1)
    return path,orbit2

def adaptive(loops):
    route=[]
    columns={}
    for x,y in rocks:
        columns.setdefault(x,[]).append(y)
    # Procurar pares isolados primeiro. As laterais da elipse passam
    # pelos corredores livres à esquerda e à direita da coluna.
    targets=[]
    for x,ys in sorted(columns.items(),key=lambda item:(len(item[1])!=2,-item[0])):
        if len(targets)==2 or len(ys)>3 or max(ys)-min(ys)>36:
            continue
        if any(abs(x-a)<70 for a in columns if a!=x):
            continue
        if any(abs(x-a)<120 for a in targets):
            continue
        targets.append(x)
    focus=936
    for i,y in enumerate(top):
        x=i+44
        route.append((x,y))
        if loops and x in targets:
            focus=len(route)-1
            radius=(max(columns[x])+36-y)/2
            route.extend((x+34*sin(t),y+radius*(1-cos(t)))
                         for t in (2*pi*j/240 for j in range(1,241)))
    route.extend(turn(980,top[-1],bot[-1],1))
    # Uma cambalhota no trecho vazio, se houver espaço.
    flip=next((x for x in range(377,904,18)
               if all(abs(x-a)>78 for a in columns)),None)
    for i in reversed(range(len(bot))):
        x,y=i+44,bot[i]
        route.append((x,y))
        if loops and x==flip:
            route.extend((x-40*sin(t),y-36*(1-cos(t)))
                         for t in (2*pi*j/240 for j in range(1,241)))
    route.extend(turn(44,bot[0],top[0],-1))
    return route,focus

def trajectory(path,orbit2):
    for _ in range(6):
        path=[((a[0]+2*b[0]+c[0])/4,(a[1]+2*b[1]+c[1])/4) for a,b,c in zip(path[-1:]+path[:-1],path,path[1:]+path[:1])]
    path.append(path[0])
    length=[0]
    for a,b in zip(path,path[1:]): length.append(length[-1]+hypot(a[0]-b[0],a[1]-b[1]))
    def point(s):
        s%=length[-1]
        i=bisect(length,s)-1
        f=(s-length[i])/(length[i+1]-length[i])
        return tuple(a+(b-a)*f for a,b in zip(path[i],path[i+1]))
    clock=[0.]
    for i,(a,b) in enumerate(zip(length,length[1:])):
        x,y=path[i]
        delay=1+0.52*(x>940)+2.8*exp(-((a-length[orbit2]+12)/20)**2)+3*exp(-((x-620)/23)**2-((y-182)/30)**2)+.16*sin(a/42)
        clock.append(clock[-1]+(b-a)*delay)

    def distance(k):
        z=(k/N*clock[-1]+clock[orbit2]-155)%clock[-1]
        i=bisect(clock,z)-1
        return length[i]+(length[i+1]-length[i])*(z-clock[i])/(clock[i+1]-clock[i])
    return point,distance

N=840
class Collision(Exception):
    pass

def frame(k):
    im=base.copy()
    p=ImageDraw.Draw(im)
    t=2*pi*k/N

    # Ondas e reflexos
    for x in range(12,1012,2):
        h=round(7+1.8*sin(x*.047-5*t)+1.4*sin(x*.093+3*t))
        y=h*2
        p.rectangle((x,y,x+1,y+5),12)
        p.rectangle((x,y+6,x+1,y+9),11)
        p.line((x,y,x+1,y),14,2)
        a=sin(x*.081-6*t)+.56*sin(x*.22+4*t)
        if a>.7:p.line((x,y,x+1,y),15,2)
        if a<-.52:p.line((x,y+4,x+1,y+4),13,2)
        if sin(x*.15+t*7)+sin(x*.052-t*3)>1.1:p.line((x,y+12,x+1,y+12),12,2)
    for x in range(12,1012,2):
        y=230+round(2*sin(x*.032)+sin(x*.085))*2
        p.rectangle((x,y,x+1,239),23)
        if x%14<6:p.line((x,y,x+1,y),11,2)
    for x in (45,72,178,279,364,502,530,668,797,898,966):
        for i in range(5):
            w=2+(i*7+x)%5
            a=x+i*6-13
            b=231+(x*i+3*i)%6
            p.rounded_rectangle((a-w,b-w,a+w,b),2,20 if i%3==0 else 22)
            p.line((a-w+2,b-w,a+1,b-w),21 if i%3==0 else 20)
    for x,h in [(55,32),(179,16),(280,26),(488,16),(516,34),(673,22),(791,18),(960,28)]:
        for j in (-1,1,0):
            height=h if not j else int(h*(.57 if j<0 else .76))
            def stem(i):
                f=i/height
                return (x+5*j+round(7*j*f+f*(4*sin(3*t+x*.03-f*3)+2*sin(5*t-f*5))),232-i)
            p.line([stem(i) for i in range(height+1)],17 if j else 18,2)
            for i in range(4,height,5):
                a,b=stem(i)
                side=1 if (i//5+j)%2 else -1
                dx=side*(5 if height-i>5 else 3)
                c=16+(i//5%2) if j else 17+(i//5%2)
                p.polygon([(a,b),(a+dx,b-2),(a+dx+side,b-6),(a+side,b-4)],c)
                p.line((a+dx,b-4,a+dx+side,b-6),c+1,2)
            a,b=stem(height)
            p.line((a,b,a,b-3),18 if j else 19,2)
    for i,x in enumerate((67,273,523,667,968)):
        f=(t/(2*pi)*6+i*.37)%1
        a=x+round(4*sin(f*6+i))
        b=round(214-34*f)
        r=1+round(1.5*sin(pi*f))
        if b>192:p.ellipse((a-r,b-r,a+r,b+r),outline=14 if f<.45 else 13)
    s=distance(k)
    def body(u,v=0):
        x,y=point(s-u)
        a,b=point(s-u+5)
        c,d=point(s-u-5)
        tight=exp(-((x-962)/14)**2-((y-111)/61)**6)
        q=(v*(1-.16*tight)+(1+5*(u/54)**2)*(1-.83*tight)*sin(47*t-u*.104))/hypot(a-c,b-d)
        return round(x-(b-d)*q),round(y+(a-c)*q)
    for j in range(3):
        f=(k/56+j/3)%1
        x,y=point(distance(k-28*f))
        x+=round(5*sin(f*8))
        y-=12+f*46
        r=2+round(2*f)
        if y>20 and all(abs(x-a)>14 or abs(y-b)>14 for a,b in rocks):
            p.ellipse((x-r,y-r,x+r,y+r),outline=7 if f>.62 else 8,width=2)
    def stroke(coords,color=8,w=3):
        p.line([body(u,v) for u,v in coords],color,w,joint='curve')
    stroke([(52,-6),(45,0),(52,6)],10,3)
    stroke([(45,0),(39,0)])
    for u,r in [(34,4),(27,6),(20,7),(13,7)]:
        stroke([(u+3*(1-(i/r)**2),i) for i in range(-r,r+1)])
    p.polygon([body(u,v) for u,v in [(9,-7),(4,-6),(-3,-2),(-4,1),(4,6),(9,7),(7,0)]],9)
    x,y=body(3,-1)
    p.rectangle((x-1,y-1,x+1,y+1),0)
    for a,b in rocks:
        box=(a-7,b-7,a+8,b+8)
        if im.crop(box).tobytes()!=base.crop(box).tobytes():
            raise Collision(k,a,b)
    return im

routes=[]
if {(692,120),(692,138),(980,102),(980,120)}.issubset(rocks):
    routes.append(lambda:original(path.copy()))
routes.extend([lambda:adaptive(True),lambda:adaptive(False)])
for index,build in enumerate(routes):
    point,distance=trajectory(*build())
    try:
        frame(0).save('gabocardo.gif',save_all=True,
                      append_images=(frame(k) for k in range(1,N)),
                      duration=[40,30]*(N//2),loop=0,optimize=False,disposal=1)
        print('Percurso validado',index,N)
        break
    except Collision as error:
        if index==len(routes)-1:
            raise
        print('Recalculando o percurso',error)
