package ru.tvink.stalmut;

import java.lang.reflect.Method;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.*;

/** Другие моды: пси-доза stalarts, выстрелы TACZ (мутанты идут на звук). Нет мода — тихо пропускаем */
final class Compat {
    static Method add; static Object psy; static boolean looked;
    @SuppressWarnings({"unchecked", "rawtypes"}) static void psy(ServerPlayer p, float v) { if (!looked) { looked = true; try { Class<?> c = Class.forName("ru.tvink.stalarts.Rad"), k = Class.forName("ru.tvink.stalarts.Rad$Kind"); add = c.getMethod("add", ServerPlayer.class, k, float.class); psy = Enum.valueOf((Class) k, "PSY"); } catch (Throwable e) { StalMut.LOG.info("[мутанты] без stalarts: пси только уроном"); } } if (add != null) try { add.invoke(null, p, psy, v); } catch (ReflectiveOperationException ignored) { } }
    @SuppressWarnings("unchecked") static void init() {
        try { Class<Event> c = (Class<Event>) Class.forName("com.tacz.guns.api.event.common.GunFireEvent"); Method who = c.getMethod("getShooter"), side = c.getMethod("getLogicalSide"); MinecraftForge.EVENT_BUS.addListener(EventPriority.NORMAL, false, c, e -> { try { if (((net.minecraftforge.fml.LogicalSide) side.invoke(e)).isServer() && who.invoke(e) instanceof LivingEntity s) Brain.noise(s); } catch (ReflectiveOperationException ignored) { } }); } catch (Throwable e) { StalMut.LOG.info("[мутанты] нет TACZ: выстрелов не слышат"); }
    }
}
