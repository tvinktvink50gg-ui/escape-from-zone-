import sys; X0=int(sys.argv[1]); x,z,y=float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); X,Z=float(sys.argv[5]),float(sys.argv[6]); st=float(sys.argv[7]); w=sys.argv[8]
import math
d=math.hypot(X-x,Z-z); n=int(d/st); yaw=math.degrees(math.atan2(-(X-x),Z-z))
print(f'cmd execute in minecraft:overworld run tp @s {X0+x} {y} {z} {yaw:.0f} 12\nwait 160')
for i in range(n+1): print(f'cmd execute in minecraft:overworld run tp @s {X0+x+(X-x)*i/n:.2f} {y} {z+(Z-z)*i/n:.2f} {yaw:.0f} 12\nwait {w}')
print('shot flyend')
