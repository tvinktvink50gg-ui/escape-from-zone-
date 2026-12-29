import sys; from Xlib import X, display; from Xlib.ext import xtest; import time
d=display.Display(':9'); x,y=int(sys.argv[1]),int(sys.argv[2]); xtest.fake_input(d,X.MotionNotify,x=x,y=y); d.sync(); time.sleep(.3); xtest.fake_input(d,X.ButtonPress,1); d.sync(); time.sleep(.15); xtest.fake_input(d,X.ButtonRelease,1); d.sync()
