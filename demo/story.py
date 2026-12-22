"""One more look. Draw the story in narrated time, then render at the delivery tempo."""
import film as f
from film import (ca,rect,stroke,poly,txt,glow,disk,grad,clip,move,car,pi,sin,cos,
                  cream,mint,orange,rust,ink,dim,root,timestamp,subprocess,math,wave)
import sys
from pathlib import Path

tempo=.925
with wave.open('story_voice.wav') as wav:
    length=wav.getnframes()/wav.getframerate()
frames=round(length*30/tempo)
duration=frames/30
gold='FFDA91'
sky='87D9F7'

def window(t,u,v,r=.36):
    return move(t,u,u+r)*(1-move(t,v-r,v))
def layer(alpha,fn,*args):
    if alpha<=0:return
    c.save()
    if alpha<1:c.push_group()
    fn(*args)
    if alpha<1:
        c.pop_group_to_source()
        c.paint_with_alpha(alpha)
    c.restore()
def roundbox(x,y,w,h,r):
    c.new_sub_path()
    for X,Y,a in ((x+w-r,y+r,-pi/2),(x+w-r,y+h-r,0),(x+r,y+h-r,pi/2),(x+r,y+r,pi)):
        c.arc(X,Y,r,a,a+pi/2)
    c.close_path()
def mirror(t):
    # Rear-view mirror at dusk. The observer's lane lies to the left in the reflection.
    rect(0,0,1600,900,'081724')
    glow(830,500,860,'26586A',.64)
    d=1+.045*sin(t*.49)
    c.translate(800,426);c.scale(d,d)
    for k in range(10):
        rect(-580-k, -205-k+12,1160+2*k,412+2*k,'020B13',.13,110)
    rect(-590,-216,1180,432,'546573',1,109)
    rect(-588,-213,1176,428,'0B121A',1,107)
    roundbox(-566,-191,1132,382,89);c.clip()
    grad(0,-191,0,0,[(0,'3C7094',1),(.47,'9BBABC',1),(1,'FFD6A0',1)])
    rect(-600,-210,1200,420,None)
    glow(-240,-72,220,'FFBF6F',.58)
    disk(-240,-72,48,'FFF0BD')
    for j,col in enumerate(['8E8185','565D71','274757','183445']):
        pts=[(-600,0)]
        for i in range(-60,61):
            x=i*10
            h=(1.3+sin(x*.017+j)+.7*cos(x*.034-j*.8)+.22*sin(x*.076))
            pts.append((x,-26+j*7-(19-3*j)*h*(.22+abs(x/420))))
        poly(pts+[(600,0),(600,100),(-600,100)],col)
    rect(-600,-8,1200,235,'203A3D')
    grad(0,-10,0,202,[(0,'81797C',1),(.2,'515564',1),(1,'292F38',1)])
    poly([(-22,-8),(24,-8),(920,216),(-930,216)])
    for s in (-1,1):
        poly([(22*s,-8),(24*s,-8),(851*s,197),(825*s,197)],'F3DFBA')
        for j in range(6):
            u=((j+(.36-t*.76)%1)/6)**3
            x=s*(29+705*u);y=-8+147*u
            rect(x-4*u,y-76*u,9*u,78*u,'182937')
            disk(x,y-68*u,6*u,gold)
    for j in range(6):
        u=((j+(.5-t*.8)%1)/6)**3
        poly([(-13*u,-8+246*u),(13*u,-8+246*u),(8*u,-8+151*u),(-8*u,-8+151*u)],cream,.85)
    # Front view of the orange hatchback reflected behind the driver.
    z=1.05+.022*t if t<10 else 1.13+.06*(t-94)
    c.save();c.translate(155*z,-9+79*z);c.scale(z,z)
    rect(-94,-26,188,34,'0A1520',.55,17)
    for s in (-1,1):
        rect(66*s-13,-34,26,38,'0A101A',1,6)
        rect(89*s-11,-63,22,13,'D06D39',1,6)
    grad(0,-109,0,-8,[(0,'FFD395',1),(.33,'DB602F',1),(.65,'FFAB5D',1),(1,'A33D21',1)])
    poly([(-87,-11),(-87,-52),(-74,-62),(-54,-99),(-40,-105),(40,-105),(54,-99),(74,-62),(87,-52),(87,-11)])
    grad(0,-99,0,-59,[(0,'4D626F',1),(1,'132737',1)])
    poly([(-66,-61),(-50,-96),(50,-96),(66,-61)])
    poly([(-50,-96),(5,-96),(-25,-61),(-65,-61)],cream,.13)
    rect(-84,-22,168,13,'6B382A',1,5)
    rect(-45,-41,90,23,'142334',1,9)
    rect(-19,-31,38,10,cream,1,2)
    for s in (-1,1):
        rect(64*s-16,-50,32,12,'FFF4CA',1,5)
        glow(s*64,-44,54,'FFE3A9',.7)
    c.restore()
    poly([(-558,195),(-241,-206),(-161,-206),(-478,195)],cream,.043)
    poly([(-440,195),(-123,-206),(-97,-206),(-414,195)],cream,.043)

def highway(distance):
    grad(0,165,0,706,[(0,'0E2931',1),(.53,'18433F',1),(1,'09232B',1)])
    rect(0,125,1600,640,None)
    for side in (-1,1):
        c.save();c.translate(0,421);c.scale(1,side)
        for j in range(-1,12):
            x=j*163-distance%163
            for dx,dy,r,col in [(0,312,63,'255046'),(47,295,46,'183B39'),(113,311,55,'285045'),(132,284,26,'163D39')]:
                disk(x+dx,dy+16*sin((dx+j*163-distance%163)*.003),r,col,.69)
        rect(0,199,1600,32,'0B1F28')
        for j in range(15):
            x=j*132-distance%132
            rect(x,211,10,24,'65747B')
            rect(x+3,213,6,7,gold)
        rect(0,213,1600,6,'4E636D')
        rect(0,211,1600,3,'9FAFAA')
        c.restore()
    grad(0,220,0,622,[(0,'25303C',1),(.21,'35424C',1),(.5,'2D3A45',1),(.78,'35424C',1),(1,'25303C',1)])
    rect(0,220,1600,402,None)
    for y in [257,585]:rect(0,y-3,1600,6,'E8D9AF' if y==257 else 'DBDFDF',.9)
    for j in range(-1,10):
        x=j*224-distance%224
        rect(x,418,97,6,'D5DFE3',.84,2)
        for y in [244,596]:rect(x,y,15,3,cream,.62,1)
    for y in [303,374,468,539]:rect(0,y-9,1600,18,'132430',.115)
    grad(0,0,0,245,[(0,ink,1),(.48,ink,1),(1,ink,0)])
    rect(0,0,1600,245,None)
    grad(0,611,0,900,[(0,ink,0),(.49,ink,1),(1,ink,1)])
    rect(0,611,1600,289,None)
    for x,xd in [(0,170),(1600,1430)]:
        grad(x,0,xd,0,[(0,ink,.44),(1,ink,0)])
        rect(min(x,xd),216,170,410,None)

def heading(title,small='',col=cream,a=1):
    if a<=0:return
    if small:txt(small,800,69,29,dim,'bold','center',a)
    txt(title,800,(147 if small else 121)+10*(1-a),60,col,'heavy','center',a,1450)

def label(x,y,text,col,alpha=1):
    w=21*len(text)+34
    rect(x-w/2,y-38,w,48,ink,.93*alpha,15)
    txt(text,x,y,34,col,'heavy','center',alpha,420)
    poly([(x-9,y+11),(x+9,y+11),(x,y+21)],col,alpha)

def blink(x,y,t,a):
    q=a*window(t%.78,0,.41,.073)
    for i in [-69,65]:
        glow(x+i,y-23,39,'FFBC38',q*.94)
        rect(x+i-5,y-28,11,11,'FFEB7F',q,4)

def gapline(x1,x2,y,col,alpha=1):
    for x in (x1,x2):stroke([(x,y-14),(x,y+14)],col,4,alpha)
    stroke([(x1,y),(x2,y)],col,3,alpha)
def measure(x1,x2,gap,a=1,minimum=0):
    col=mint if gap>=8 else rust
    if a:
        rect(x1,302,x2-x1,72,col,.115*a,6)
        gapline(x1+3,x2-3,369,col,a)
        txt('%g m'%gap,(x1+x2)/2,344,46,col,'heavy','center',a)
    if minimum:
        gapline(x2-184,x2,475,gold,minimum)
        for x in (x2-184,x2):
            stroke([(x,380),(x,460)],gold,2,minimum*.83,(5,6))
        txt('8 m minimum',x2-92,533,34,gold,'bold','center',minimum)

def roadpair(u,acc=0,merge=True,pan=None,ghost=0):
    z=clip((u-2)/3) if merge else 0
    progress=10*z**3-15*z**4+6*z**5
    # Track 23, in a camera travelling alongside the green car.
    g=float(f.r['gap_m'])-float(f.r['closing_mps'])*u-acc*(min(2,max(0,u))**2*.5+2*max(0,u-2))
    if pan is None:pan=move(u,0,5)
    x=1310-(1310-800-11.5*(22-8*acc))*pan
    y=503-164*progress
    back=x-23*g
    highway(u*414+1310-x)
    if ghost:layer(ghost,car,x-23*(45.5-4.7*u)-73,339,False)
    car(back-73,339,False)
    car(x+73,y,True,-.38*16*z*z*(1-z)**2)
    return x,back,y

def clockdial(x,y,val,span):
    disk(x,y,38,ink,.94)
    for part,col in [(1,'445361'),(val/span,gold)]:
        c.arc(x,y,32,-pi/2,-pi/2+2*pi*clip(part))
        f.color(col);c.set_line_width(5);c.stroke()
    stroke([(x,y),(x+20*sin(2*pi*val/span),y-20*cos(2*pi*val/span))],cream,4)
    disk(x,y,4,cream)

def loop(t):
    if t<25.48:
        u=min(0,(t-7.55)*.42)+2*clip((t-10.14)/2)+3*clip((t-14.5)/3)
        a,b,y=roadpair(u)
        label(a+73,y-72,'You',mint,window(t,4.23,10.4))
        label(b-73,282,'Behind you',orange,window(t,6.7,10.4))
        heading('A glance in the mirror',a=window(t,4,9.8))
        if 9.8<t<12.7:
            layer(window(t,9.8,12.7),clockdial,607,102,u,2)
            txt('%.1f seconds later'%max(0,u),670,119,48,cream,'bold',a=window(t,9.8,12.7))
        blink(a+73,y,t,window(t,10.63,14.82))
        heading('Both cars keep their speed',a=window(t,12.52,20.76))
        heading('How much room is enough?','OUR SIMULATION',a=window(t,20.54,25.48))
        measure(b,a,22,move(t,17.51,17.97),move(t,22.84,23.52))
    elif t<39.24:
        u=5*(1-move(t,25.48,27.69))+2*clip((t-29.35)/2)+3*clip((t-34.6)/3)
        acc=2 if t>28 else 0
        a,b,y=roadpair(u,acc,ghost=.32*window(t,31.3,37.58))
        heading('Back to that first glance',a=window(t,25.48,29.9))
        if t<27.8:
            for x in (746,806):
                poly([(x,479),(x+43,454),(x+43,504)],cream,window(t,25.48,27.8))
        heading('The orange car speeds up',col=orange,a=window(t,29.74,35.31))
        label(b-73,282,'Faster',orange,window(t,30.4,34.79))
        blink(a+73,y,t,window(t,30.54,34.75))
        heading('Too close in our simulation',col=rust,a=window(t,36.66,39.24))
        measure(b,a,6,move(t,37.6,37.88),move(t,37.33,37.76))
    else:
        u=5-3*move(t,39.24,40.59)+clip(t-42.15)+4.5*clip((t-43.74)/4.5)
        a,b,y=roadpair(u,2,merge=t<40.6,pan=move(u,0,5) if t<40.6 else .31744+.66*move(u,2,6))
        blink(a+73,y,t,window(t,40.56,43.83))
        heading('What would a second look buy you?',a=window(t,39.23,41.98))
        if 41.7<t<43.9:
            layer(window(t,41.7,43.9),clockdial,633,100,clip(t-42.15),1)
            txt('Wait 1 second',700,119,49,gold,'bold',a=window(t,41.7,43.9))
        heading('You stay in your lane',a=window(t,43.8,47.07))
        label(a+73,y-75,'You',mint,window(t,43.8,45.9))

def lost(t):
    # Another possible acceleration on the same track (+1.5 m/s²) leaves
    # 10 m at immediate completion versus 2.3 m after a one-second delay.
    d=move(t,48.24,49.42)
    highway(2170+d*414)
    a=960;g=10-d*7.7;b=a-g*23
    car(a+73,339)
    car(b-73,339,False)
    measure(b,a,10,0,1)
    shade=mint if g>=8 else rust
    rect(b,300,a-b,76,shade,.24,6)
    gapline(b+2,a-2,339,shade,1)
    txt('Enough room' if g>=8 else 'Too close',800,699,44,shade,'heavy','center')
    heading('Start now' if d<.5 else 'Start one second later','ANOTHER POSSIBLE FINISH',mint if d<.5 else rust)

def choices(t):
    u=2+3*move(t,58.86,60.45)
    if t>61.36:u=5-3*move(t,61.36,62.2)+3*move(t,63,64.65)
    a,b,y=roadpair(u,2*move(t,62.3,62.95))
    if t<59.4:
        heading('800 simulated situations','GPT-4.1 mini    +    Gemini 2.5 Flash-Lite',a=window(t,50.12,59.43))
        for start,x,s,co in [(54.77,399,'Change lanes',mint),(56.24,800,'Wait',gold),(57.94,1201,'Stay put',sky)]:
            v=move(t,start-.14,start+.19)*(1-move(t,58.95,59.38))
            rect(x-177,635,354,78,co,v,39)
            txt(s,x,687,37,ink,'heavy','center',v)
        if t<54.8:
            blink(a+73,y,t,1)
            gapline(b+4,a-4,341,sky,window(t,51.87,54.65))
            txt('Last reading  ·  2 seconds ago',800,694,36,sky,'bold','center',window(t,51.57,54.66))
    if t>=59.2:
        heading('Successful lane change    +1 point',col=mint,a=window(t,59.2,61.59))
        heading('Another reading costs 0.2 points',col=gold,a=window(t,61.53,63.41,.22))
        heading('Too close    −5 points',col=rust,a=window(t,63.29,66.13))
        measure(b,a,22,window(t,60.43,61.4,.2))
        measure(b,a,6,move(t,64.65,64.92),move(t,64.45,64.87))

def prediction(t,at,caption1,caption2):
    # All displayed distances correspond to end-of-merge predictions.
    d=move(t,at,at+1.76)
    a=1200
    highway(2280)
    car(a+73,339)
    mean=a-506
    hi=a-874
    lo=a-138
    if d>0:
        rect(mean-368*d,300,736*d,78,gold,.13,9)
        layer(d*.85,car,mean-73+368*d,339,False)
        layer(d*.85,car,mean-73-368*d,339,False)
    layer(1-d*.61,car,mean-73,339,False)
    gapline(mean,a,460,mint,1-d)
    txt('22 m',mean,538,41,mint,'heavy','center')
    for x,s,col in [(hi,'38 m',gold),(lo,'6 m',rust)]:
        txt(s,x,538,41,col,'heavy','center',d)
        stroke([(x,392),(x,482)],col,3,d,(7,5))
    stroke([(mean,392),(mean,482)],mint,3,1,(7,5))
    heading(caption1 if d<.5 else caption2,'PREDICTED GAP AFTER CHANGING LANES')

def example(t):
    prediction(t,73.22,'Average gap','Average and possible range')
    for h,k,s,col in [(71.26,73.52,'GPT chose to change lanes',mint),(76.11,78.67,'GPT chose to wait',gold)]:
        txt(s,800,698,48,col,'heavy','center',window(t,h,k,.25))

def results(t):
    # An example in which even the smallest possible gap is above the minimum.
    # Track 1, age 1, gap 51.7, closing speed 6.6.
    d=move(t,83.37,86.16)
    u=2+2*d
    a=1212;b=a-(51.7-6.6*u)*23
    highway(u*414)
    z=move(t,83.98,86.16)
    car(a+73,503-164*z,True,-.25*4*z*(1-z))
    car(b-73,339,False)
    heading('GPT earned more points overall','WITH THE RANGE INCLUDED',mint,window(t,78,83.53))
    heading('Where did the extra points come from?',a=window(t,83.39,86.3))
    if t>=86.1:
        heading('Enough room in every outcome','430 SITUATIONS',a=move(t,86.1,86.48))
        gapline(b+10,a-10,339,mint,move(t,86.12,86.53))
        rect(250,437,1100,273,ink,.94*move(t,86.85,87.4),34)
        txt('GPT asked for another reading',800,498,36,cream,'bold','center',move(t,87,87.5))
        stats=f.effect['gpt','always']
        for j,(key,s,x,col) in enumerate([('point_waits','Average only',540,cream),('interval_waits','With range',1060,mint)]):
            alpha=move(t,88+.0+j*2.64,88.39+j*2.64)
            txt('{:.0%}'.format(int(stats[key])/int(stats['n'])),x,599,75,col,'heavy','center',alpha)
            txt(s,x,667,35,col,'bold','center',alpha)
        txt('→',800,599,68,dim,'bold','center',move(t,90.47,90.86))

def close(t):
    prediction(t,93.31,'Same view in the mirror','The gap could fall below 8 m')
    txt('No clear score improvement for either model',800,694,41,cream,'bold','center',move(t,95.74,96.3))

def story(t):
    if t<4.55:
        layer(1,mirror,t)
        heading('Would you change lanes?',a=move(t,0,.5))
        if t>=3.91:layer(move(t,3.91,4.55),loop,t)
    elif t<47.22:
        loop(t)
        layer(move(t,46.66,47.22),lost,t)
    elif t<50.58:
        lost(t);layer(move(t,50,50.58),choices,t)
    elif t<66.37:
        choices(t);layer(move(t,65.72,66.37),example,t)
    elif t<78.57:
        example(t);layer(move(t,77.95,78.57),results,t)
    elif t<93.42:
        results(t);layer(move(t,92.76,93.42),close,t)
    elif t<99.38:
        close(t);layer(move(t,98.54,99.38),mirror,t)
    else:layer(1,mirror,t)
    if t>99.17:heading('One more look',col=cream,a=move(t,99.17,100.17))

# Break captions at phrases. Slashes are line breaks within a single cue.
raw="""0.19 Would you change lanes based on what you saw/in your mirror two seconds ago?
4.24 Imagine you’re driving the green car.
6.55 You glance in your mirror and see/that orange car way back there,
9.94 so you look ahead and put on your turn signal.
12.34 Now, if both cars keep going at their current speeds,
15.50 by the time you finish changing lanes,
17.73 you’ll have 22 meters of space behind you.
20.63 That’s plenty of room in our simulation,
22.92 where we set the minimum gap at 8 meters.
25.46 But let’s go back to the moment you checked your mirror.
28.27 What if, just as you looked away,/the other driver stepped on the gas?
32.23 You’d remember seeing exactly the same thing,
34.68 only now, you’d finish changing lanes/with just 6 meters to spare.
39.03 So why not take another look?
40.86 Well, in our simulation, that takes a second.
43.75 You could spot the other car speeding up/and stay in your lane,
46.84 but while you’re waiting, a gap you could have used/might slip away.
50.19 So we gave two language models the numbers/from 800 situations like this.
54.47 They could change lanes, wait for a fresh reading,/or stay put.
59.32 We rewarded successful lane changes,
61.57 charged a little for waiting,
63.18 and gave a big penalty for getting too close.
65.89 In the example you just saw,
67.59 when we told GPT the average gap was 22 meters,
71.42 it chose to move over.
73.15 When we added that the gap could be/as small as 6 meters,
76.35 it decided to wait.
77.87 And across all 800 situations,
80.13 GPT did score higher when we included the range.
83.53 But here’s where most of the gain came from.
86.23 When there was always enough room,
88.00 it went from double-checking nearly three times out of four
91.00 to less than once in four.
92.89 And in the close calls, like the one with the orange car,
95.93 we couldn’t show that either model scored better.
98.81 That’s the puzzle we’re left with.
100.61 How can we teach a driving system to tell/when one more look is worth the wait?
105.81 END"""
cues=[(float(x.split(' ',1)[0]),x.split(' ',1)[1]) for x in raw.splitlines()]
subs=[(t,end,s) for (t,s),(end,_) in zip(cues,cues[1:])]

def frame(t,width=1920):
    global c
    surface=ca.ImageSurface(ca.FORMAT_RGB24,width,width*9//16)
    f.c=c=ca.Context(surface);c.scale(width/1600,width/1600)
    rect(0,0,1600,900,ink)
    story(t)
    for begin,end,s in subs:
        if begin<=t<end:
            lines=s.split('/')
            for j,line in enumerate(lines):
                txt(line,800,820+(j-(len(lines)-1)*.5)*47,38,cream,'bold','center',1,1490)
    rect(0,0,1600,900,ink,move(t,length-1,length))
    surface.flush()
    return surface

if __name__=='__main__':
    if 'preview' in sys.argv:
        from PIL import Image
        import io
        shots=[2,6.8,9,11.5,16,24,27,32.8,36.7,38.4,43,46,47.94,49.9,53.28,58.7,60.91,65.3,72,77.31,81,87.7,91.97,97.56,103]
        grid=Image.new('RGB',(5*416,5*234))
        for i,t in enumerate(shots):
            p=io.BytesIO();frame(t,416).write_to_png(p)
            grid.paste(Image.open(p),(i%5*416,i//5*234))
        grid.save('/tmp/drivefilm/board.png')
    else:
        Path('one-more-look.srt').write_text(''.join(f'{i+1}\n{timestamp(a/tempo)} --> {timestamp(b/tempo)}\n'+s.replace('/',chr(10))+'\n\n' for i,(a,b,s) in enumerate(subs)))
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','1920x1080','-r','30','-i','-','-an','-c:v','libx264','-preset','veryfast','-threads','6','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','story_silent.mp4'],stdin=subprocess.PIPE)
        for i in range(frames):
            surface=frame(i*tempo/30)
            p.stdin.write(surface.get_data())
        p.stdin.close()
        if p.wait():raise RuntimeError('Encoding failed')
