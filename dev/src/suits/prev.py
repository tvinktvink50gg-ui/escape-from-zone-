from PIL import Image
import json
meta=json.load(open('out/meta.json'))
def front(sk):
    S=2; F=Image.new('RGBA',(16*S,32*S),(0,0,0,0))
    def cp(sx,sy,w,h,dx,dy): F.paste(sk.crop((sx*S,sy*S,(sx+w)*S,(sy+h)*S)),(dx*S,dy*S))
    cp(8,8,8,8,4,0); cp(20,20,8,12,4,8); cp(44,20,4,12,0,8); cp(36,52,4,12,12,8); cp(4,20,4,12,4,20); cp(20,52,4,12,8,20)
    return F
def backv(sk):
    S=2; F=Image.new('RGBA',(16*S,32*S),(0,0,0,0))
    def cp(sx,sy,w,h,dx,dy): F.paste(sk.crop((sx*S,sy*S,(sx+w)*S,(sy+h)*S)),(dx*S,dy*S))
    cp(24,8,8,8,4,0); cp(32,20,8,12,4,8); cp(52,20,4,12,12,8); cp(44,52,4,12,0,8); cp(12,20,4,12,8,20); cp(28,52,4,12,4,20)
    return F
n=len(meta); cols=14
W=Image.new('RGBA',(cols*80,((n*2+cols-1)//cols)*140),(60,60,60,255))
k=0
for m in meta:
    sk=Image.open('out/skins/%s.png'%m['id'])
    for v in (front(sk),backv(sk)):
        W.alpha_composite(v.resize((64,128),Image.NEAREST),((k%cols)*80+8,(k//cols)*140+6)); k+=1
W.save('/tmp/suits_prev.png')
