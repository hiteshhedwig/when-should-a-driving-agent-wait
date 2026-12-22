"""Synthetic lane change explainer. Run from demo/ with python3-cairo and NumPy."""
import csv,json,math,sys,subprocess,wave
from pathlib import Path
import cairo as ca
import numpy as np
from math import pi,cos,sin,exp

root=Path(__file__).resolve().parent
def table(f):
    with (root.parent/f).open() as ff: return list(csv.DictReader(ff))
r=next(d for d in table('study/cases.csv') if d['track']=='23' and d['age_s']=='2')
answers={d['model']:d for d in table('study/shift_cases.csv') if d['arm']=='interval' and d['track']=='23' and d['age']=='2'}
effect={(d['model'],d['subset']):d for d in table('exploratory/threshold.csv') if d['prompt']=='main'}
timing=json.loads((root/'timing.json').read_text())
starts=np.r_[0,np.cumsum(timing['seconds'])]
duration=float(starts[-1])
W,H=1600,900
fps=30
cream='F7F7F0'; mint='62ECD2'; orange='FFB476'; rust='FF886F'; dim='B1C4D0'; dark='0B1925'; linec='314654'; steel='6F94A7'; ink='081621'
def rgb(h):return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def color(h,a=1):c.set_source_rgba(*rgb(h),max(0,min(a,1)))
def clip(t):return max(0,min(t,1))
def ease(t):
    z=clip(t);return z*z*(3-2*z)
def move(t,a,b):return ease((t-a)/(b-a))
def grad(x,y,x1,y1,stops):
    g=ca.LinearGradient(x,y,x1,y1)
    for s,col,alpha in stops:g.add_color_stop_rgba(s,*rgb(col),alpha)
    c.set_source(g)
def rect(x,y,w,h,col,a=1,rad=0):
    if rad:
        rad=min(rad,w/2,h/2)
        c.new_sub_path()
        for cx,cy,angle in ((x+w-rad,y+rad,-pi/2),(x+w-rad,y+h-rad,0),(x+rad,y+h-rad,pi/2),(x+rad,y+rad,pi)):
            c.arc(cx,cy,rad,angle,angle+pi/2)
        c.close_path()
    else:c.rectangle(x,y,w,h)
    if col: color(col,a)
    c.fill()
def path(points):
    c.move_to(*points[0])
    for p in points[1:]:c.line_to(*p)
def stroke(points,col,w=2,a=1,dash=()):
    path(points);color(col,a);c.set_line_width(w);c.set_dash(dash);c.stroke();c.set_dash([])
def disk(x,y,r,col,a=1):
    color(col,a);c.arc(x,y,r,0,pi*2);c.fill()
def poly(points,col=None,a=1):
    path(points);c.close_path()
    if col:color(col,a)
    c.fill()
def txt(s,x,y,sz,col=cream,weight='normal',align='left',a=1,maxw=1550):
    c.select_font_face('Lato' if weight!='heavy' else 'Lato Heavy',ca.FONT_SLANT_NORMAL,ca.FONT_WEIGHT_BOLD if weight=='bold' else ca.FONT_WEIGHT_NORMAL)
    c.set_font_size(sz)
    size=c.text_extents(s)
    w=size.x_advance
    if w>maxw:
        sz*=maxw/w;c.set_font_size(sz);w=c.text_extents(s).x_advance
    if align=='center':x-=w/2
    if align=='right':x-=w
    color(col,a);c.move_to(x,y);c.show_text(s)
def glow(x,y,r,c1,alpha):
    g=ca.RadialGradient(x,y,0,x,y,r)
    g.add_color_stop_rgba(0,*rgb(c1),alpha)
    g.add_color_stop_rgba(1,*rgb(c1),0)
    c.set_source(g);c.arc(x,y,r,0,2*pi);c.fill()
def badge(x,y,w,text,col=mint,filled=False):
    if filled:rect(x-w/2,y-29,w,58,col,1,11)
    else:rect(x-w/2,y-29,w,58,col,.1,11)
    txt(text,x,y+10,28,ink if filled else col,'heavy','center')
def title(text,subtitle,t):
    q=move(t,0,.55)
    txt(text,97,171+14*(1-q),64,cream,'heavy',a=q,maxw=1410)
    txt(subtitle,100,222+10*(1-q),29,dim,a=q,maxw=1390)

def car(x,y,ego=True,angle=0):
    c.save();c.translate(x,y);c.rotate(angle)
    base,deep,pale=('47E5C8','128F84','B6FFF4') if ego else ('FFA963','BD5918','FFE4B1')
    # Headlight beams, shadow, mirrors and tires
    for sign in [-1,1]:
        grad(66,0,202,0,[(0,'D5F6FF',.21),(1,'D5F6FF',0)])
        poly([(62,22*sign),(200,53*sign),(200,1*sign),(63,11*sign)])
        glow(-72,19*sign,28,'FA5228',.32)
    for j in range(9,0,-1):rect(-74-j, -23-j,146+2*j,61+2*j,'02080E',.09,19)
    for s in [-1,1]:
        for u in (-48,41):rect(u-12,30*s-4,27,8,'030A0F',1,3)
        rect(14,s*35-4,14,8,base,1,3)
    grad(0,-33,0,33,[(0,pale,1),(.1,base,1),(.63,base,1),(1,deep,1)])
    rect(-73,-31,146,62,None,1,17)
    for s in (-1,1):
        stroke([(-56,s*26),(31,s*26),(54,s*23)],deep,2,.7)
        stroke([(39,s*18),(62,s*14)],pale,1.3,.68)
        rect(-72,16*s-7,5,14,'FF422B',1,2)
        rect(65,18*s-6,6,12,'FAFCFF',1,3)
        rect(-18,27*s-1,7,2,pale)
    # Glass, side windows, roof and reflections
    grad(-56,-21,34,28,[(0,'14212C',1),(.24,'355365',1),(.48,'111F2B',1),(.8,'395868',1),(1,'132531',1)])
    rect(-55,-25,94,50,None,1,14)
    for sign in [-1,1]:
        stroke([(-40,sign*17),(-48,sign*22)],base,2)
        stroke([(13,sign*17),(30,sign*24)],base,2)
        stroke([(-13,sign*17),(-13,sign*25)],base,2)
    grad(0,-20,0,20,[(0,pale,1),(.2,base,1),(.88,base,1),(1,deep,1)])
    rect(-37,-19,55,38,None,1,9)
    rect(-28,-15,37,30,'132938',.84,6)
    poly([(-25,-13),(0,-13),(-15,13),(-26,13)],pale,.12)
    stroke([(31,-14),(22,2)],'BDD4E0',2,.34)
    stroke([(-64,-17),(-64,17)],deep,2)
    rect(-74,-7,3,14,'CBDEDD',1,1)
    c.restore()

def road(t):
    # Constant-velocity illustration in an ego-relative camera. 25 px per metre.
    tm=clip((t-3.55)/5)*5
    pan=200*move(tm,0,2.6)
    d=tm*20*25+pan
    gap=float(r['gap_m'])-float(r['closing_mps'])*tm
    front=1324-pan
    rear=front-25*gap
    z=clip((tm-2)/3)
    lane=10*z**3-15*z**4+6*z**5
    turn=-math.atan(3.8/60*30*z*z*(1-z)**2)
    lower=513;upper=348
    cy=lower+(upper-lower)*lane
    txt('Merge now or wait?' if t<3.55 else 'If both speeds stay constant',96,173,68,cream,'heavy')
    txt('LAST OBSERVATION' if t<3.55 else ('PROJECTED MOTION' if tm<5 else 'MERGE COMPLETE'),1499,161,21,orange if t<3.55 else mint,'heavy','right')
    rect(0,242,W,380,'132D38')
    grad(0,256,0,610,[(0,'1A2B38',1),(.42,'283E4C',1),(.54,'233845',1),(.65,'263A47',1),(1,'182B38',1)])
    rect(0,256,W,352,None)
    for y in [253,610]:
        rect(0,y-3,W,6,'73909B',.53)
        for k in range(-1,18):rect(k*100-d%100,y-3,74,6,'ADBFBF',.45)
    for y in [271,588]:rect(0,y,W,4,'C7D7DB',.85)
    for lane_y in (upper,lower):
        for j in [-1,1]:rect(0,lane_y+35*j-6,W,12,'14222F',.13,6)
    for k in range(-1,12):
        x=k*179-d%179
        rect(x,428,82,6,'CEDAE1',.83,1)
        rect(x+130,428,7,6,'A1BEC9',.62,1)
    for k in range(-1,7):
        x=k*390-d%390
        rect(x,245,14,7,'DBECD4',.9,3)
        rect(x,611,14,7,'DBECD4',.9,3)
    # A dashed path follows the planned lane change.
    if 1.4<tm<4.95:
        alpha=clip((4.9-tm)*1.5)*move(tm,1.4,2.0)
        pts=[]
        for i in range(51):
            v=z+(1-z)*i/50
            pts.append((front+73+(v-z)*320,lower-(lower-upper)*(10*v**3-15*v**4+6*v**5)))
        stroke(pts,mint,3,.62*alpha,[13,8])
    # Bracket measures longitudinal bumper separation on a common axis.
    for x in (front,rear):stroke([(x,380),(x,460)],cream,1.7,.65,[5,4])
    y=410
    for x in (front,rear):stroke([(x,y-9),(x,y+9)],cream,2.5)
    stroke([(rear,y),(front,y)],cream,2,.85)
    mid=(front+rear)/2
    rect(mid-84,y-26,168,52,ink,.98,12)
    txt(f'{gap:.1f} m',mid,y+11,33,cream,'heavy','center')
    if t>8.42:
        a=move(t,8.42,9.3)
        width=a*200
        rect(front-width,307,width,82,rust,.23,5)
        stroke([(front-width,304),(front-width,390)],rust,3,a)
        txt('8 m minimum',front-100,356,24,'FFB39D','bold','center',a)
    car(rear-73,upper,False)
    car(front+73,cy,True,turn)
    if t<3.55:
        txt('REAR CAR',rear-73,upper-51,18,orange,'heavy','center')
        txt('YOUR CAR',front+73,cy+63,18,mint,'heavy','center')
        for rr in range(2):
            u=(t*.7+rr*.5)%1
            c.arc(rear-73,upper,77+u*120,0,pi*2)
            color(orange,.42*(1-u)**2);c.set_line_width(2);c.stroke()
    if t<3.55:
        items=[('LAST GAP','45.5 m'),('CLOSING SPEED','4.7 m/s'),('OBSERVATION AGE','2 seconds')]
    else:
        items=[('TIME SINCE LAST TRACK',f'{tm:.1f} s'),('MERGE DURATION','3 seconds'),('PROJECTED FINAL GAP','22 m')]
    for i,(head,val) in enumerate(items):
        x=[100,601,1100][i]
        if i:rect(x-52,657,2,75,linec)
        txt(head,x,671,20,dim,'bold')
        txt(val,x,730,49,mint if i==2 else cream,'heavy')

def signed(val,d=3):
    return f'{float(val):+.{d}f}'.replace('-','−') if val else f'{0:.{d}f}'

def ranges(t):
    local=t-starts[2]
    wide=move(t,19.58,21.68)
    bound=2+wide*2
    span=bound*8
    p=(22+span-8)/(2*span)
    q=(17.3+10*bound-8)/(20*bound)
    scores=[6*p-5,q-.2,0.]
    win=np.argmax(scores)
    title('How much could the gap change?', 'Final gap for a merge started now   /   2-second-old track',local)
    rect(1195,165,305,73,linec,.53,12)
    txt('REAR ACCELERATION',1347,191,17,dim,'bold','center')
    txt(('±%g m/s²'%bound) if wide in (0,1) else f'±{bound:.1f} m/s²',1347,224,29,cream,'heavy','center')
    x=lambda v:800+(v-22)*19.5
    grow=move(local,.35,2.35)
    low=22-span*grow; high=22+span*grow
    # Full range and threshold share a fixed axis.
    rect(x(-12),336,x(8)-x(-12),96,rust,.07,5)
    stroke([(x(-12),384),(x(56),384)],steel,2,.52)
    for v in range(-10,57,4):
        stroke([(x(v),376),(x(v),392)],steel,1,.48)
    txt('8 m minimum',x(8),304,25,rust,'bold','center')
    txt('22 m mean',800,304,25,cream,'bold','center')
    stroke([(x(8),318),(x(8),473)],rust,2.5,.96,[6,5])
    stroke([(800,318),(800,415)],cream,2,.8)
    if grow>0:
        if low<8:rect(x(low),369,x(8)-x(low),30,rust)
        rect(x(max(8,low)),369,x(high)-x(max(8,low)),30,mint)
        for v,col in [(low,rust if low<8 else mint),(high,mint)]:
            rect(x(v)-2,357,4,54,col)
            val=f'{v:.0f}'.replace('-','−')+' m'
            txt(val,x(v)+(-15 if v==low else 0),452,32,col,'heavy','center',move(grow,.45,.85))
    disk(800,384,14,ink);disk(800,384,9,cream)
    txt('After a recheck, merge only if the gap reaches 8 m.',800,488,23,dim,'normal','center')
    txt('EXPECTED POINTS',100,536,22,dim,'bold')
    txt('+1 for a successful merge     /     −5 for a short gap     /     −0.2 to recheck',1499,536,23,dim,'normal','right',maxw=1040)
    for i,label in enumerate(['Merge now','Wait 1 second','Keep lane']):
        x0=100+i*478; selected=win==i
        rect(x0,568,444,157,mint if selected else '182F3D',1,17)
        txt(label,x0+30,616,32,ink if selected else dim,'bold')
        txt(signed(scores[i],5 if wide==1 and i==1 else 4),x0+30,691,56,ink if selected else cream,'heavy')
        if selected:
            rect(x0+326,588,92,39,ink,1,8)
            txt('BEST',x0+372,615,20,mint,'heavy','center')
def comparison(t):
    u=t-starts[4]
    title('Did the models switch?', 'Each model saw the possible gap range in two separate prompts.',u)
    x1=796;x2=1288
    for x,col,b,rng in [(x1,dim,2,'6 to 38 m'),(x2,dim,4,'−10 to 54 m')]:
        txt(f'ACCELERATION  ±{b} m/s²',x,307,21,col,'bold','center')
        txt(rng,x,362,43,cream,'heavy','center')
    stroke([(101,395),(1498,395)],linec)
    rows=[('Highest score',r['optimal2'],r['optimal4']),('GPT-4.1 mini',answers['gpt']['unrevealed'],answers['gpt']['revealed']),('Gemini 2.5 Flash-Lite',answers['gemini']['unrevealed'],answers['gemini']['revealed'])]
    for j,(label,a,b) in enumerate(rows):
        y=459+111*j
        txt(label,105,y+11,34,mint if j==0 else cream,'bold')
        stroke([(100,y+55),(1500,y+55)],linec)
        for k,(x,action) in enumerate(((x1,a),(x2,b))):
            f=move(u,[.35,2.86,5.12][j]+k*.15,[.96,3.42,5.67][j]+k*.15)
            if f>0:
                c.push_group()
                badge(x,y+10*(1-f),228,action,mint if j==0 else (cream if action==rows[0][k+1] else orange),j==0)
                c.pop_group_to_source();c.paint_with_alpha(f)
        q=move(u,.85 if j==0 else 7.06,1.2 if j==0 else 7.58)
        txt('→' if j==0 else '=',1043,y+13,48,mint if j==0 else orange,'heavy','center',q)
def slider(t):
    u=t-starts[5]
    title('Where did the gain come from?', 'GPT-4.1 mini   /   Change in expected score when ranges were added to mean gaps',u)
    rect(100,273,1400,113,'183642',1,16)
    overall=effect['gpt','all']
    txt('All 800 cases',138,328,37,cream,'bold')
    txt('Points per decision',139,361,23,dim)
    for pos,key,label,delay in [(625,'point_score','MEANS ONLY',.55),(962,'interval_score','WITH RANGES',1.42),(1313,'delta','CHANGE',2.40)]:
        a=move(u,delay,delay+.59)
        txt(label,pos,310,19,dim,'bold','center',a)
        txt(signed(overall[key]),pos,362,51,mint if key=='delta' else cream,'heavy','center',a)
    txt('→',790,343,38,dim,'bold','center',move(u,1.15,1.68))
    rect(1138,294,2,70,steel,.47)
    x0=817
    stroke([(x0,445),(x0,720)],steel,2)
    for i,(key,name) in enumerate([('always','Always clears 8 m'),('never','Always below 8 m'),('both','Either outcome possible')]):
        d=effect['gpt',key]
        val=float(d['delta']);y=485+i*96
        f=move(u,3.18+i*.48,4.25+i*.48)
        txt(name,107,y+10,30,cream,'bold',a=f)
        txt(d['n']+' cases',630,y+9,25,dim,'normal','right',f)
        x1=x0+val*2250*f;col=mint if val>0 else orange
        if f:rect(min(x0,x1),y-16,abs(x0-x1),32,col,.92,4)
        txt(signed(val),1484,y+11,34,col,'bold','right',f)
    txt('Exploratory analysis   •   Groups describe a merge started immediately.',105,753,22,dim,a=move(u,4.8,5.4))
def conclusion(t):
    u=t-starts[6]
    title('When the gap could go either way', '253 cases   /   Change in expected points with ranges versus means alone',u)
    left=600;right=1450
    x=lambda z:left+(z+.3)/.4*(right-left)
    for z in [-.3,-.2,-.1,0,.1]:
        stroke([(x(z),327),(x(z),590)],dim if z==0 else linec,2.4 if z==0 else 1.6)
        txt('0' if z==0 else signed(z,1),x(z),626,22,dim,'normal','center')
    txt('Lower score',left,303,23,orange,'bold')
    txt('Higher score',right,303,23,mint,'bold','right')
    for j,(m,label) in enumerate([('gpt','GPT-4.1 mini'),('gemini','Gemini 2.5 Flash-Lite')]):
        row=effect[m,'both']; y=392+j*134
        delta,lo,hi=(float(row[k]) for k in ('delta','lo','hi'))
        txt(label,105,y-3,31,cream,'bold')
        txt(signed(delta)+' points',105,y+37,26,dim)
        f=move(u,.44+.18*j,1.42+.18*j)
        a=x(delta+(lo-delta)*f);b=x(delta+(hi-delta)*f)
        stroke([(a,y),(b,y)],orange,5,f)
        for pos in (a,b):stroke([(pos,y-13),(pos,y+13)],orange,3,f)
        disk(x(delta),y,14,ink);disk(x(delta),y,10,orange,f)
    txt('Bars show 95% bootstrap intervals over tracks.',105,690,24,dim)
    txt('Exploratory analysis   /   Synthetic lane changes   /   8 m clearance threshold',105,735,23,dim)
    txt('No clear gain',1470,714,38,cream,'heavy','right',move(u,3.1,4.45))
def caps():
    out=[]
    def add(a,b,text):out.append((a,b,text))
    l=timing['lines']
    add(.12,4.68,' '.join(l[0]))
    add(4.98,8.86,l[1][0]);add(8.86,11.62,l[1][1])
    add(11.93,16.48,l[2][0]);add(16.48,19.03,l[2][1])
    add(19.27,23.06,l[3][0]);add(23.06,27.27,l[3][1])
    add(27.62,30.52,l[4][0]);add(30.52,34.85,l[4][1]);add(34.85,36.34,l[4][2])
    add(36.62,42.3,l[5][0]);add(42.3,47.12,l[5][1])
    add(47.42,50.31,l[6][0]);add(50.31,53.57,l[6][1])
    return out
subtitles=caps()
def timestamp(t):
    m,s=divmod(t,60)
    return f'00:{int(m):02}:{s:06.3f}'.replace('.',',')
def frame(t,width=1920):
    global c
    height=width*9//16
    surf=ca.ImageSurface(ca.FORMAT_RGB24,width,height)
    c=ca.Context(surf);c.scale(width/W,height/H)
    grad(0,0,0,H,[(0,'0E2431',1),(.76,dark,1),(1,ink,1)])
    rect(0,0,W,H,None)
    j=int(np.searchsorted(starts[1:],t,side='right'))
    for k in range(3):poly([(100+12*k,79),(109+12*k,55),(116+12*k,55),(107+12*k,79)],mint,1-.24*k)
    txt('DRIVING UNDER UNCERTAINTY',158,75,22,mint,'heavy')
    txt(['TRACK 23     /     LAST MEASUREMENT','TRACK 23     /     PROJECTION','TRACK 23     /     SIMULATION','TRACK 23     /     SIMULATION','TRACK 23     /     MODEL RESPONSES','200 TRACKS     /     4 OBSERVATION AGES','142 TRACKS     /     THRESHOLD CASES'][1 if 3.55<t<4.84 else j],1499,75,21,dim,'bold','right')
    if j<2:road(t)
    elif j<4:ranges(t)
    elif j==4:comparison(t)
    elif j==5:slider(t)
    else:conclusion(t)
    for b in (starts[2],starts[4],starts[5],starts[6]):
        if abs(t-b)<.19:rect(0,92,W,680,dark,1-move(abs(t-b),0,.19))
    rect(0,778,W,122,'07121C')
    for a,b,s in subtitles:
        if a<=t<b:txt(s,800,843,32,cream,'bold','center',min(1,(t-a)*15,(b-t)*15),1410)
    for a,b in zip(starts,starts[1:]):
        x=100+a*1400/duration;w=(b-a)*1400/duration-6
        rect(x,876,w,4,linec)
        rect(x,876,w*clip((t-a)/(b-a)),4,mint)
    if t>duration-.55:rect(0,0,W,H,ink,move(t,duration-.55,duration))
    surf.flush()
    return surf

if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='preview':
        for i,t in enumerate([1.4,6.96,10,17.55,24.6,35.3,44.2,52.1]):
            frame(t,960).write_to_png(f'/tmp/drivefilm/sample{i}.png')
    else:
        (root/'captions.srt').write_text(''.join(f'{i+1}\n{timestamp(a)} --> {timestamp(b)}\n{s}\n\n' for i,(a,b,s) in enumerate(subtitles)))
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-r','30','-i','-','-an','-c:v','libx264','-preset','veryfast','-threads','6','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','silent.mp4'],stdin=subprocess.PIPE)
        for i in range(round(duration*fps)):
            surface=frame(i/fps)
            p.stdin.write(surface.get_data())
        p.stdin.close()
        if p.wait(): raise RuntimeError('Encoding failed')
