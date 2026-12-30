from PIL import Image, ImageDraw
from math import sin,cos,pi,hypot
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
base.putpalette(bytes.fromhex('0d1117 171e27 0e4429 006d32 26a641 39d353 12435c 16799d 00caff 55ecff 1396ff').ljust(768,b'\0'))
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
path+=turn(980,top[-1],bot[-1],1)
path+=[(x,bot[x-44]) for x in range(980,43,-1)]
path+=turn(44,bot[0],top[0],-1)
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
N=520
def frame(k):
    im=base.copy()
    p=ImageDraw.Draw(im)
    t=2*pi*k/N
    for x in range(28,997,12):
        y=12+round(1.5*sin(x*.09+t*4))
        p.line((x,y,x+8,y),7,2)
        if x%5<2:p.line((x+3,y+4,x+7,y+4),6,2)
    for x in (58,235,509,698,940):
        for j in range(2):
            p.line([(x+11*j+round(2*sin(i*.3+t*3+j)),228-i) for i in range(14+j*9)],7 if j else 6,3)
    s=length[-1]*(k/N+.285+.006*sin(6*t))
    def body(u,v=0):
        x,y=point(s-u)
        a,b=point(s-u+5)
        c,d=point(s-u-5)
        q=(v+(1+5*(u/54)**2)*sin(31*t-u*.104))/hypot(a-c,b-d)
        return round(x-(b-d)*q),round(y+(a-c)*q)
    for j in range(3):
        f=(k/52+j/3)%1
        x,y=point(s-140*f)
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
        assert im.crop(box).tobytes()==base.crop(box).tobytes(),(k,a,b)
    return im
frame(0).save('gabocardo.gif',save_all=True,append_images=(frame(k) for k in range(1,N)),duration=40,loop=0,optimize=False,disposal=1)

