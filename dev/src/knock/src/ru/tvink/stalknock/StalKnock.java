package ru.tvink.stalknock;

import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.event.common.GunFireEvent;
import com.tacz.guns.api.event.common.GunShootEvent;
import com.tacz.guns.api.item.IGun;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import team.creative.playerrevive.PlayerRevive;
import team.creative.playerrevive.server.PlayerReviveServer;

import java.util.Map;
import java.util.WeakHashMap;

/**
 * Нокаут: раненый (мод PlayerRevive) может стрелять лёжа, но только из пистолета.
 * Пока не стреляет — враги его не трогают; выстрелил — на 5 секунд снова цель, и добить его могут.
 */
@Mod("stalknock")
public final class StalKnock {
    static final Map<Player, Long> SHOT = new WeakHashMap<>();                    // когда раненый стрелял

    public StalKnock() {
        var bus = MinecraftForge.EVENT_BUS;
        bus.addListener(EventPriority.HIGHEST, false, GunShootEvent.class, StalKnock::shoot);
        bus.addListener(EventPriority.NORMAL, false, GunFireEvent.class, e -> { if (e.getLogicalSide().isServer() && e.getShooter() instanceof Player p && down(p)) SHOT.put(p, p.level().getGameTime()); });
        bus.addListener(EventPriority.LOWEST, true, LivingHurtEvent.class, StalKnock::hurt);
        bus.addListener(EventPriority.NORMAL, false, TickEvent.PlayerTickEvent.class, e -> { if (e.phase == TickEvent.Phase.END && !e.player.level().isClientSide && e.player.tickCount % 5 == 0 && down(e.player)) e.player.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.MOVEMENT_SLOWDOWN, 12, 1, true, false, false)); });
        bus.addListener(EventPriority.NORMAL, false, TickEvent.ServerTickEvent.class, e -> { if (e.phase == TickEvent.Phase.START && e.getServer().getTickCount() % 40 == 1) rules(); });
        if (FMLEnvironment.dist.isClient()) KnockClient.init();
    }

    public static boolean down(Player p) { return p != null && p.isAlive() && PlayerReviveServer.isBleeding(p); }
    public static boolean pistol(ItemStack s) {
        IGun g = IGun.getIGunOrNull(s);
        return g != null && TimelessAPI.getCommonGunIndex(g.getGunId(s)).map(i -> "pistol".equals(i.getType())).orElse(false);
    }
    /** раненый недавно стрелял — он снова враг */
    public static boolean armed(Player p) { Long t = SHOT.get(p); return t != null && p.level().getGameTime() - t < 100; }

    static void shoot(GunShootEvent e) { if (e.getShooter() instanceof Player p && down(p) && !pistol(p.getMainHandItem())) e.setCanceled(true); }

    /** PlayerRevive отменяет урон мобов по раненому; стреляющего — ранить можно */
    static void hurt(LivingHurtEvent e) {
        if (!e.isCanceled() || !(e.getEntity() instanceof Player p) || !down(p) || !armed(p) || !(e.getSource().getEntity() instanceof LivingEntity a) || a instanceof Player) return;
        if (PlayerReviveServer.getBleeding(p).downedTime() > 60) e.setCanceled(false);
    }

    private static ForgeConfigSpec.BooleanValue can; private static boolean looked;
    /** правила чужих модов, которые мешали: размытие экрана, запрет стрелять, «сдаться» на кнопке стрельбы */
    static void rules() {
        PlayerRevive.CONFIG.bleeding.hasShaderEffect = false; PlayerRevive.CONFIG.bleeding.giveUpSeconds = 1_000_000;
        if (!PlayerRevive.CONFIG.bleeding.bleedingEffects.isEmpty()) PlayerRevive.CONFIG.bleeding.bleedingEffects = java.util.List.of();       // его замедление сыплет цветными квадратами в лицо — своё без частиц
        if (!looked) {
            looked = true;
            try { Object g = Class.forName("dev.baechka.playerrevive_compat.config.ModConfig").getField("GENERAL").get(null); can = (ForgeConfigSpec.BooleanValue) g.getClass().getField("canShootWhenDowned").get(g); } catch (Throwable ignored) {}
        }
        try { if (can != null && !can.get()) can.set(true); } catch (IllegalStateException ignored) {}         // настройки ещё не загружены
    }
}
