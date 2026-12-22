package ru.tvink.stalnpc.ai;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingFallEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.lang.reflect.Method;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Что выдаёт игрока (настройка punish): перезарядка и лечение слышны рядом — НПС понимают, что он сейчас не стреляет,
 * и давят именно в этот момент (bb.weakUntil). Дверь и прыжок с высоты тоже слышно. Ещё здесь: держит ли игрок угол
 * под прицелом (holdsAngle) — опытный НПС туда не высунется.
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class Tells {
    private Tells() {}

    // ---- TACZ через отражение: мод собирается без него ----
    private static Boolean ok;
    private static Method from, state, type, reloading, aiming, aim;
    static boolean reloading(LivingEntity e) {
        if (!init()) return false;
        try { return (boolean) reloading.invoke(type.invoke(state.invoke(from.invoke(null, e)))); } catch (Exception x) { return false; }
    }
    static boolean aiming(LivingEntity e) {
        if (!init()) return false;
        try { return (boolean) aiming.invoke(from.invoke(null, e)); } catch (Exception x) { return false; }
    }
    /**
     * Вскинуть оружие / опустить. Без этого TACZ считает, что НПС стреляет от бедра, и добавляет большой разброс STAND/MOVE
     * поверх нашего: на 30 м мимо шло больше половины пуль, а снайперы почти не попадали.
     */
    static void setAim(NpcEntity n, boolean on) {
        if (!init()) return;
        try { Object o = from.invoke(null, n); if ((boolean) aiming.invoke(o) != on) aim.invoke(o, on); } catch (Exception ignored) {}
    }
    private static boolean init() {
        if (ok != null) return ok;
        ok = false;
        try {
            if (!ModList.get().isLoaded("tacz")) return false;
            Class<?> op = Class.forName("com.tacz.guns.api.entity.IGunOperator");
            from = op.getMethod("fromLivingEntity", LivingEntity.class);
            state = op.getMethod("getSynReloadState"); aiming = op.getMethod("getSynIsAiming"); aim = op.getMethod("aim", boolean.class);
            type = state.getReturnType().getMethod("getStateType"); reloading = type.getReturnType().getMethod("isReloading");
            ok = true;
        } catch (Exception x) { Log.info("[ИИ] перезарядку игрока не видно: " + x); }
        return ok;
    }

    // ---- баллистика пушки: скорость (блок/тик) и падение пули ----
    private static final Map<String, float[]> BALL = new HashMap<>();
    /** {скорость блок/тик, падение блок/тик²} из данных TACZ; нет данных — null */
    static float[] ballistics(net.minecraft.world.item.ItemStack gun) {
        String id = gun.getTag() == null ? "" : gun.getTag().getString("GunId");
        if (id.isEmpty()) return null;
        if (BALL.containsKey(id)) return BALL.get(id);
        float[] r = null;
        try {
            Object o = Class.forName("com.tacz.guns.api.TimelessAPI").getMethod("getCommonGunIndex", net.minecraft.resources.ResourceLocation.class)
                    .invoke(null, new net.minecraft.resources.ResourceLocation(id));
            Object idx = ((java.util.Optional<?>) o).orElse(null);
            if (idx != null) {
                Object bd = idx.getClass().getMethod("getBulletData").invoke(idx);
                double k = 1;
                try { k = ((Number) ((net.minecraftforge.common.ForgeConfigSpec.ConfigValue<?>) Class.forName("com.tacz.guns.config.common.AmmoConfig")
                        .getField("GLOBAL_BULLET_SPEED_MODIFIER").get(null)).get()).doubleValue(); } catch (Exception ignored) {}
                r = new float[] { (float) Math.max(1, (float) bd.getClass().getMethod("getSpeed").invoke(bd) * k / 20), (float) bd.getClass().getMethod("getGravity").invoke(bd) };
                Log.info(String.format("[ИИ] баллистика %s: %.1f блок/тик, падение %.3f", id, r[0], r[1]));
            }
        } catch (Exception x) { Log.info("[ИИ] баллистика " + id + ": " + x); }
        BALL.put(id, r);
        return r;
    }

    private static final Map<UUID, Integer> WAS = new HashMap<>();   // 0 — ничего, 1 — перезаряжается, 2 — лечится/ест

    /** раз в 5 тиков из Hearing.tick */
    static void check(ServerPlayer p) {
        if (!AiConfig.punish || p.isCreative() || p.isSpectator()) return;
        boolean use = p.isUsingItem() && p.getTicksUsingItem() > 4 && switch (p.getUseItem().getUseAnimation()) { case BLOCK, BOW, SPEAR, CROSSBOW, SPYGLASS -> false; default -> true; };
        int k = reloading(p) ? 1 : use ? 2 : 0;
        Integer was = WAS.put(p.getUUID(), k);
        if (k == 0) return;
        boolean first = was == null || was != k;
        if (first) Hearing.noise(p, p.position(), AiConfig.hearReload, false);
        long now = p.level().getGameTime();
        boolean said = false;
        for (Brain b : Brain.all()) {
            if (b.bb.target != p || b.npc.level() != p.level() || !b.npc.isAlive()) continue;
            if (!(b.bb.sees && b.bb.dist < 40) && b.bb.dist > AiConfig.hearReload) continue;   // видит или слышит
            b.bb.weakUntil = now + 12;
            if (!first) continue;
            if (b.npc.getRandom().nextFloat() > b.bb.rank.smart) continue;                     // дикий не сообразит
            b.bb.thinkNow = true;
            if (!said) { said = true; b.shout(k == 1 ? "he_reloads" : "he_heals"); }
            // рядом, цел и не снайпер — рывок; в отряде рвётся половина, остальные прижимают огнём
            if (!b.inOpen() && b.bb.dist < 16 && !b.wounded() && !b.sniper() && !b.bb.lowHp && b.mobile() && (b.bb.squadSize < 2 || b.bb.squadIdx % 2 == 0)) {
                b.bb.assaultUntil = Math.max(b.bb.assaultUntil, now + 70);
                TestBench.note(b.npc, "давит на перезарядке/лечении");
            }
        }
    }

    /** игрок смотрит прямо туда (в 6°) — выходить на этот угол глупо */
    static boolean holdsAngle(LivingEntity t, Vec3 at) {
        if (!(t instanceof Player)) return false;
        Vec3 d = at.subtract(t.getEyePosition());
        return d.lengthSqr() > 9 && t.getLookAngle().dot(d.normalize()) > 0.9945;
    }

    @SubscribeEvent
    public static void door(PlayerInteractEvent.RightClickBlock e) {
        if (!(e.getEntity() instanceof ServerPlayer p) || p.isCreative() || p.isSpectator() || p.isCrouching()) return;
        AiConfig.ensure();
        var b = e.getLevel().getBlockState(e.getPos()).getBlock();
        if (AiConfig.hearing && (b instanceof DoorBlock || b instanceof TrapDoorBlock || b instanceof FenceGateBlock)) Hearing.noise(p, p.position(), AiConfig.hearReload, false);
    }

    @SubscribeEvent
    public static void land(LivingFallEvent e) {
        if (!(e.getEntity() instanceof ServerPlayer p) || p.isCreative() || p.isSpectator() || e.getDistance() < 1.6f) return;
        AiConfig.ensure();
        if (AiConfig.hearing) Hearing.noise(p, p.position(), Math.min(24, 8 + e.getDistance() * 2), false);
    }
}
