# облегчённая копия пака для лаборатории: картинки вдвое меньше (памяти там мало)
import cv2,glob,sys,os,shutil
shutil.rmtree('/tmp/zlab',ignore_errors=True); shutil.copytree(sys.argv[1],'/tmp/zlab')
for f in glob.glob('/tmp/zlab/assets/zone/textures/gun/uv/*.png')+glob.glob('/tmp/zlab/assets/zone/textures/attachment/uv/*.png'):
    im=cv2.imread(f,-1); k=4 if im.shape[1]>=4096 else 2
    cv2.imwrite(f,cv2.resize(im,(im.shape[1]//k,im.shape[0]//k),interpolation=cv2.INTER_AREA))
