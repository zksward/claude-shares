import json, numpy as np
from PIL import Image
T='/home/user/lab/assets/tex/'
lin=lambda a:np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
P=dict(oak=('dark_wood',.40,.75,(1,1,1)),beam=('dark_wood',.30,.65,(1,1,1)),panel=('dark_paneled_wood',.55,.8,(1,1,1)),stone=('castle_brick_02_white',1,.75,(.66,.58,.46)),dressed=('plastered_wall_04',1,1,(.60,.54,.45)),floor=('old_wood_floor',.42,.8,(1,1,1)),cover=('brown_leather',2.2,0,(1,1,1)))
def grade(rgb,v,s,t):
    a=lin(np.asarray(rgb,'f4')/255)
    g=a.max(-1,keepdims=True)
    return (g+(a-g)*s)*v*np.array(t,'f4')
if __name__=='__main__':
    out={k:grade(Image.open(T+n+'/diff.jpg').convert('RGB').resize((256,256)),v,s,t).reshape(-1,3).mean(0).tolist() for k,(n,v,s,t) in P.items()}
    out['oak_h']=out['oak_x']=out['oak_y']=out.pop('oak')
    out.update(iron=[.035]*3,lead=[.03]*3,giltwork=[.5,.33,.12],gilt=[.5,.33,.12],paper=[.56,.46,.30],pages=[.45,.37,.25],written=[.4,.3,.18])
    json.dump(out,open('work/albedo.json','w'));print(out)
