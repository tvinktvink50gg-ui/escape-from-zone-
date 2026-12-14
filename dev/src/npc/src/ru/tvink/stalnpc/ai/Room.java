package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * «Замкнутое пространство»: комната, бункер, коридор, сарай. Из точки пускаем 16 горизонтальных лучей на 8 блоков
 * и луч вверх на 5. Есть потолок и стены почти со всех сторон (≥ 11 из 16) — помещение; без потолка — только если
 * стены почти сплошные (≥ 14 из 16), как загон или дворик. Дёшево (17 лучей), считается не чаще раза в секунду.
 */
public final class Room {
    private Room() {}

    public static boolean enclosed(Level lv, Vec3 feet, Entity who) {
        Vec3 eye = feet.add(0, 1.5, 0);
        boolean roof = hit(lv, eye, eye.add(0, 5, 0), who);
        int walls = 0;
        for (int i = 0; i < 16; i++) {
            double a = i * Math.PI / 8;
            if (hit(lv, eye, eye.add(Math.cos(a) * 8, 0, Math.sin(a) * 8), who)) walls++;
        }
        return roof ? walls >= 11 : walls >= 14;
    }

    private static boolean hit(Level lv, Vec3 a, Vec3 b, Entity who) {
        return lv.clip(new ClipContext(a, b, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, who)).getType() != HitResult.Type.MISS;
    }
}
