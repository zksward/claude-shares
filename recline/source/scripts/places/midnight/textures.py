"""Step 4: the texture stack. a_*.png colour, n_*.png = normal x, normal y, roughness, metal."""
import numpy as np, os, sys, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont
from albedo import grade, lin
T='/home/user/lab/assets/tex/'; MD='/home/user/lab/assets/models/'; O='work/tex/'; os.makedirs(O,exist_ok=True)
AS,NS=2048,1024
enc=lambda a:(np.clip(np.where(a<=.0031308,a*12.92,1.055*np.clip(a,0,None)**(1/2.4)-.055),0,1)*255+.5).astype('u1')
op=lambda p,s,m='RGB':Image.open(p).convert(m).resize((s,s),Image.LANCZOS)
def put(i,col,nor,rough,metal):
    Image.fromarray(col).save(f'{O}a_{i:02d}.png',compress_level=1)
    Image.fromarray(np.dstack([nor[...,0],nor[...,1],rough,metal]).astype('u1'),'RGBA').save(f'{O}n_{i:02d}.png',compress_level=1)
# (texture, saturation, roughness shift)
for i,(n,s,r) in enumerate([('dark_wood',.72,.10),('dark_paneled_wood',.8,.2),('castle_brick_02_white',.55,.1),('plastered_wall_04',1,.2),('old_wood_floor',.8,-.04),('brown_leather',0,-.12)]):
    c=enc(grade(op(T+n+'/diff.jpg',AS),2.2 if n=='brown_leather' else 1,s,(1,1,1)))
    no=np.asarray(op(T+n+'/nor.jpg',NS)); ro=np.clip(np.asarray(op(T+n+'/rough.jpg',NS,'L')).astype('f4')+r*255,10,255)
    put(i,c,no,ro,np.zeros((NS,NS)))
S='brass_candleholders_02'
for i,(d,f) in enumerate([('wooden_lantern_01',None),('lantern_chandelier_01',None),('wooden_candlestick',None),('brass_candleholders',S),('marble_bust_01',None),('large_castle_door',None)],6):
    f=f or d; b=f'{MD}{d}/textures/{f}_'
    c=np.asarray(op(b+'diff_2k.jpg',AS)); no=np.asarray(op(b+'nor_gl_2k.jpg',NS))
    if os.path.exists(b+'arm_2k.jpg'): a=np.asarray(op(b+'arm_2k.jpg',NS)); ro,me=a[...,1],a[...,2]
    else: ro=np.asarray(op(b+'rough_2k.jpg',NS,'L')); me=ro*0
    put(i,c,no,ro,me)
# 12: spines. Grey leather that takes each book's own colour, with raised bands, gilt rules and titles
def font(pkg,name,size):
    t=f'/tmp/{name}.ttf'
    if not os.path.exists(t):
        f=TTFont(f'/home/user/lab/web/node_modules/@fontsource/{pkg}/files/{name}.woff2'); f.flavor=None; f.save(t)
    return ImageFont.truetype(t,size)
F=lambda s:font('im-fell-english-sc','im-fell-english-sc-latin-400-normal',s)
titles='''Persuasion;Emma;Dracula;Jane Eyre;Moby Dick;Middlemarch;Villette;Frankenstein;Sonnets;The Odyssey;Night Flowers;Potions & Poisons;Of Moths;Star Atlas;Herbal;On Dragons;Moon Tides;Evelina;The Moonstone;Walden;Ghost Stories;Lamia;Faust;Bleak House;Wild Swans;The Tempest;Ivanhoe;Undine;Cranford;Hyperion;Phantasmagoria;Little Dorrit'''.split(';')
r=random.Random(9); CW,CH=AS//8,AS//4
lea=grade(op(T+'brown_leather/diff.jpg',AS),1,0,(1,1,1))[...,0]; lea=(lea/lea.mean())**.55
gilt=Image.new('L',(AS,AS),0); g=ImageDraw.Draw(gilt); hgt=np.zeros((AS,AS),'f4'); lab=Image.new('L',(AS,AS),0); ld=ImageDraw.Draw(lab)
wear=np.asarray(Image.fromarray((np.random.default_rng(1).random((256,256))*255).astype('u1')).resize((AS,AS),Image.BICUBIC).filter(ImageFilter.GaussianBlur(2))).astype('f4')/255
for k,t in enumerate(titles):
    x0,y0=(k%8)*CW,(k//8)*CH; nb=r.choice([0,3,4,5,5]); ys=[int(CH*(.12+.76*j/(nb-1))) for j in range(nb)] if nb else []
    for y in ys:
        for dy in range(-9,10): hgt[y0+y+dy,x0:x0+CW]+=math.cos(dy/9*math.pi/2)*5
        if r.random()<.8:
            for o in (-17,17): g.rectangle([x0,y0+y+o-1,x0+CW,y0+y+o+1],fill=230)
    for y in (12,20,CH-14,CH-22): 
        if r.random()<.8: g.rectangle([x0,y0+y-1,x0+CW,y0+y+1],fill=235)
    top,bot=(ys[1],ys[2]) if nb>=4 else (int(CH*.2),int(CH*.5)); mid=(top+bot)//2
    if r.random()<.55: ld.rectangle([x0+12,y0+top+22,x0+CW-12,y0+bot-22],fill=255)
    words=t.split(' '); lines=[]
    for w in words:
        if lines and len(lines[-1]+w)<8: lines[-1]+=' '+w
        else: lines.append(w)
    fs=min(64,int((bot-top-44)/max(1,len(lines))*.95)); f=F(fs)
    while max(f.getlength(l) for l in lines)>CW*.74 and fs>14: fs-=2; f=F(fs)
    for j,l in enumerate(lines): g.text((x0+CW/2,y0+mid+(j-(len(lines)-1)/2)*fs),l,font=f,fill=255,anchor='mm')
    for a,b in zip(ys,ys[1:]):  # a small flower between the bands
        if (a,b)==(top,bot) or r.random()<.25: continue
        cx,cy=x0+CW/2,y0+(a+b)/2; R=min(26,(b-a)*.24)
        for q in range(8):
            an=q*math.pi/4; d=R*(1 if q%2==0 else .62); g.ellipse([cx+d*math.cos(an)-R*.2,cy+d*math.sin(an)-R*.2,cx+d*math.cos(an)+R*.2,cy+d*math.sin(an)+R*.2],fill=235)
        g.ellipse([cx-R*.28,cy-R*.28,cx+R*.28,cy+R*.28],outline=235,width=3)
gm=np.asarray(gilt).astype('f4')/255*np.clip(wear*2.6-.45,.12,1); lb=np.asarray(lab)/255.
u=(np.arange(AS)%CW/CW-.5)*2; v=(np.arange(AS)%CH/CH-.5)*2; edge=np.clip(1.15-.5*np.maximum(np.abs(u)[None]**6,np.abs(v)[:,None]**24),0,1)
base=lea*.30*edge*(.75+.5*wear)*(1-.62*lb)+.02*np.clip(hgt,0,5)
put_c=np.dstack([base]*3); put_c=put_c*(1-gm[...,None])+gm[...,None]*np.array([.80,.52,.20])
hgt+=lea*1.2+gm*-1; hs=np.asarray(Image.fromarray(hgt).resize((NS,NS),Image.BOX)); gy,gx=np.gradient(hs)
nr=np.dstack([128-gx*60,128+gy*60]).clip(0,255); gs=np.asarray(Image.fromarray(gm.astype('f4')).resize((NS,NS),Image.BOX))
put(12,enc(put_c),nr,115*(1-gs)+75*gs,gs*255)
sys.path.insert(0,'/home/user/zksward/claude-shares/recline/source/scripts/places')
# 13: an open book's two pages, set in type
im=Image.new('RGB',(AS,AS),(196,176,136)); d=ImageDraw.Draw(im); f=font('im-fell-english','im-fell-english-latin-400-normal',40)
txt=open('/home/user/lab/library/page.txt').read().split(); wi=0
for side in (0,1):
    x0=130+side*980; y=190
    if side==0: d.text((x0+400,120),'Loomings',font=F(64),fill=(60,40,26),anchor='mm')
    while y<AS-150:
        line=''
        while f.getlength(line+' '+txt[wi%len(txt)])<800: line+=(' ' if line else '')+txt[wi%len(txt)]; wi+=1
        ws=line.split(' '); gap=(800-sum(f.getlength(w) for w in ws))/max(1,len(ws)-1); x=x0
        for w in ws: d.text((x,y),w,font=f,fill=(52,36,24)); x+=f.getlength(w)+gap
        y+=50
a=np.asarray(im.filter(ImageFilter.GaussianBlur(.6))).astype('f4'); a*=(.95+.08*np.asarray(Image.fromarray((wear*255).astype('u1')).filter(ImageFilter.GaussianBlur(14))).astype('f4')/255)[...,None]; a*=1-.45*np.exp(-((np.arange(AS)-AS/2)/60.)**2)[None,:,None]
put(13,a.clip(0,255).astype('u1'),np.full((NS,NS,2),128),np.full((NS,NS),215),np.zeros((NS,NS)))
