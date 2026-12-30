# x.py: клавиши и мышь в тестовой игре: key ctrl+z | down alt | up alt | click 1|3|2 | wheel +1 | hold 3 1.5 | move x y
import sys,time,subprocess
from Xlib import display,X,XK
from Xlib.ext import xtest
d=display.Display(':9'); N={'ctrl':'Control_L','alt':'Alt_L','shift':'Shift_L','esc':'Escape','del':'Delete','up_':'Up','down_':'Down','left':'Left','right':'Right','pgup':'Prior','pgdn':'Next','home':'Home','space':'space'}
def kc(n): return d.keysym_to_keycode(XK.string_to_keysym(N.get(n,n)))
def k(n,p): xtest.fake_input(d,X.KeyPress if p else X.KeyRelease,kc(n)); d.sync(); time.sleep(.06)
def b(n,p): xtest.fake_input(d,X.ButtonPress if p else X.ButtonRelease,n); d.sync(); time.sleep(.07)
for l in sys.argv[1:]:
    a=l.split()
    if a[0]=='key':
        q=a[1].split('+'); [k(z,1) for z in q]; [k(z,0) for z in q[::-1]]
    elif a[0]=='down': k(a[1],1)
    elif a[0]=='up': k(a[1],0)
    elif a[0]=='click': b(int(a[1]),1); b(int(a[1]),0)
    elif a[0]=='hold': b(int(a[1]),1); time.sleep(float(a[2])); b(int(a[1]),0)
    elif a[0]=='wheel': n=int(a[1]); [ (b(4 if n>0 else 5,1),b(4 if n>0 else 5,0)) for _ in range(abs(n))]
    elif a[0]=='move': xtest.fake_input(d,X.MotionNotify,x=int(a[1]),y=int(a[2])); d.sync()
    elif a[0]=='wait': time.sleep(float(a[1]))
    time.sleep(.12)
