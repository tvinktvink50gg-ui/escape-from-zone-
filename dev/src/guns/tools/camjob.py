"""Задание для stalcam — проверить пушки в самой игре: python3 camjob.py <ид>[,<ид>…] <номер> → /mnt/user-data/outputs/<номер>_cam.json
Для каждой пушки: в руки, кадр от первого лица, прицел (ПКМ), перезарядка (6 кадров), окно модификации — бок, другой бок, вдоль ствола.
Файл кладётся в <игра>/stalcam/in, снимки — screenshots/c<номер>_<ид>_*.png."""
import json, sys
ids, n = sys.argv[1].split(','), sys.argv[2]
J = [{"cmd": "gui", "hide": True}, {"cmd": "view", "mode": 0}, {"cmd": "slot", "n": 0}, {"cmd": "wait", "ticks": 40}]
for g in ids:
    p = f'c{n}_{g}'
    J += [{"cmd": "screen"}, {"cmd": "run", "text": 'item replace entity @s hotbar.0 with tacz:modern_kinetic_gun{GunId:"zone:%s",HasBulletInBarrel:1b,GunCurrentAmmoCount:5}' % g},
          {"cmd": "wait", "ticks": 40}, {"cmd": "shot", "name": f'{p}_fp'},
          {"cmd": "key", "name": "key.tacz.aim.desc", "hold": 60}, {"cmd": "wait", "ticks": 30}, {"cmd": "shot", "name": f'{p}_ads'}, {"cmd": "wait", "ticks": 40},
          {"cmd": "keyevent", "name": "key.tacz.reload.desc"}, {"cmd": "burst", "name": f'{p}_rl', "n": 6, "every": 8}, {"cmd": "wait", "ticks": 60},
          {"cmd": "keyevent", "name": "key.tacz.refit.desc"}, {"cmd": "wait", "ticks": 15}]
    for k, code in (('a', 49), ('b', 50), ('c', 51)):
        J += [{"cmd": "screenkey", "code": code}, {"cmd": "wait", "ticks": 3}, {"cmd": "shot", "name": f'{p}_{k}'}]
J += [{"cmd": "screen"}, {"cmd": "gui", "hide": False}]
out = f'/mnt/user-data/outputs/{n}_cam.json'; json.dump(J, open(out, 'w')); print(out)
