import zipfile,re,os
U='/mnt/user-data/uploads/1.20.1-neoforge/minecraft/mods/'; D='/home/claude/cli/game/mods/'
def slim(j,keep):
    p=D+j
    if os.path.lexists(p): os.remove(p)
    a=zipfile.ZipFile(U+j); b=zipfile.ZipFile(p,'w',zipfile.ZIP_STORED); n=0
    for i in a.infolist():
        m=re.search(r'(?:gltf/suits|textures/suit|meshes)/(.+?)(?:_l[12])?\.(?:glb|png|bin)$',i.filename)
        if m and not re.fullmatch(keep,m[1]): n+=1; continue
        b.writestr(i,a.read(i))
    b.close(); print(j,n,os.path.getsize(p)>>20)
slim('stalmil-1.0.0.jar','zm_(loner_4|merc_1|duty_1|bandit_2|loner_1)'); slim('stalzone-1.20.1-1.0.0.jar','body_.*|army|taktik|brodyaga|vest_.*')
