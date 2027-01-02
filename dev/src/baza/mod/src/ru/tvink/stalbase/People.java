package ru.tvink.stalbase;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.*;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.*;
import net.minecraft.world.item.*;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.phys.AABB;

/** Жители базы — НПС stalnpc без боевого ИИ: стоят или сидят на своих местах, поворачиваются к тому, кто подошёл. Пропал — появится снова. */
final class People {
    static final String TAG = "stalbase_npc"; static final Map<String, Mob> LIVE = new HashMap<>(); private static Map<Object, int[]> FORCE; private static boolean looked;
    static void clear() { LIVE.clear(); }
    static ItemStack gun(String id) { Item it = BuiltInRegistries.ITEM.get(new ResourceLocation("tacz", "modern_kinetic_gun")); if (it == Items.AIR) return ItemStack.EMPTY; ItemStack s = new ItemStack(it); CompoundTag t = s.getOrCreateTag(); t.putString("GunId", id); t.putString("GunFireMode", "SEMI"); t.putBoolean("HasBulletInBarrel", true); return s; }
    static void tick(ServerLevel w, int t) {
        if (t % 40 == 11) for (Plan.Man m : Plan.MEN) keep(w, m);
        if (t % 2 == 0) for (Plan.Man m : Plan.MEN) { Mob e = LIVE.get(m.id()); if (e != null && !e.isRemoved()) face(w, m, e); }
    }
    private static void keep(ServerLevel w, Plan.Man m) {
        BlockPos p = BlockPos.containing(m.x(), m.y(), m.z()); long c = new ChunkPos(p).toLong(); if (!w.hasChunkAt(p) || !w.areEntitiesLoaded(c) || w.players().stream().noneMatch(p2 -> p2.distanceToSqr(m.x(), m.y(), m.z()) < 9216)) return;
        Mob e = LIVE.get(m.id()); if (e != null && !e.isRemoved()) { if (e.distanceToSqr(m.x(), m.y(), m.z()) > .01) e.moveTo(m.x(), m.y(), m.z(), e.getYRot(), 0); pose(m, e); return; }
        String key = TAG + ":" + m.id(); Mob got = null; for (Mob q : w.getEntitiesOfClass(Mob.class, new AABB(p).inflate(6), q -> q.getTags().contains(key))) { if (got == null && q.getTags().contains("v" + StalBase.VER)) got = q; else q.discard(); }
        if (got == null) { got = make(w, m); if (got == null) return; w.addFreshEntity(got); } LIVE.put(m.id(), got); pose(m, got);
    }
    private static Mob make(ServerLevel w, Plan.Man m) {
        EntityType<?> t = BuiltInRegistries.ENTITY_TYPE.getOptional(new ResourceLocation("stalnpc", "npc")).orElse(null); if (t == null || !(t.create(w) instanceof Mob e)) return null; CompoundTag n = new CompoundTag(); e.saveWithoutId(n);
        n.putString("NpcSkin", "loner"); n.putByte("NpcMode", (byte) 0); n.putBoolean("NpcStationary", true); n.putString("NpcFaction", "База"); n.putString("NpcSquad", ""); n.putString("CustomName", Component.Serializer.toJson(Component.literal(m.name()))); e.load(n); e.setCustomNameVisible(false);
        e.setNoAi(true); e.setInvulnerable(true); e.setSilent(true); e.setPersistenceRequired(); e.addTag(TAG); e.addTag(TAG + ":" + m.id()); e.addTag("v" + StalBase.VER); e.setLeftHanded(false); e.moveTo(m.x(), m.y(), m.z(), m.yaw(), 0); e.yBodyRot = e.yHeadRot = m.yaw();
        if (!m.suit().isEmpty() && BuiltInRegistries.ITEM.get(new ResourceLocation(m.suit())) instanceof Equipable q) e.setItemSlot(q.getEquipmentSlot(), new ItemStack(BuiltInRegistries.ITEM.get(new ResourceLocation(m.suit())))); if (!m.gun().isEmpty()) e.setItemSlot(EquipmentSlot.MAINHAND, gun(m.gun())); return e;
    }
    /** сидящим — поза stalnpc (ai.Anim.FORCE: состояние 6) */
    @SuppressWarnings("unchecked") private static void pose(Plan.Man m, Mob e) {
        if (!m.sits()) return; if (!looked) { looked = true; try { var f = Class.forName("ru.tvink.stalnpc.ai.Anim").getDeclaredField("FORCE"); f.setAccessible(true); FORCE = (Map<Object, int[]>) f.get(null); } catch (Throwable x) { StalBase.LOG.warn("[база] позы НПС недоступны: {}", x.toString()); } } if (FORCE != null) FORCE.putIfAbsent(e, new int[]{6, 0, 0});
    }
    private static void face(ServerLevel w, Plan.Man m, Mob e) {
        ServerPlayer near = null; double d = 49; for (ServerPlayer p : w.players()) { double q = p.distanceToSqr(e); if (q < d && !p.isSpectator() && Math.abs(p.getY() - e.getY()) < 4) { d = q; near = p; } }
        float body = m.yaw(), head = m.yaw(), pitch = 0; if (near != null) { double dx = near.getX() - e.getX(), dz = near.getZ() - e.getZ(); float a = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90, k = Mth.wrapDegrees(a - m.yaw()); head = m.yaw() + Mth.clamp(k, m.sits() ? -70 : -150, m.sits() ? 70 : 150); if (!m.sits()) body = m.yaw() + Mth.clamp(k, -95, 95) * .8f; pitch = Mth.clamp((float) -(Mth.atan2(near.getEyeY() - e.getEyeY(), Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG), -35, 35); }
        e.setYRot(Mth.rotLerp(.22f, e.getYRot(), body)); e.yBodyRot = e.getYRot(); e.setYHeadRot(Mth.rotLerp(.3f, e.getYHeadRot(), head)); e.setXRot(Mth.lerp(.3f, e.getXRot(), pitch));
    }
    static CompoundTag info(Plan.Man m, Entity e) { CompoundTag n = new CompoundTag(); n.putInt("e", e.getId()); n.putString("id", m.id()); n.putString("name", m.name()); n.putString("role", m.role()); return n; }
    static Plan.Man of(Entity e) { if (!e.getTags().contains(TAG)) return null; for (String s : e.getTags()) if (s.startsWith(TAG + ":")) return Plan.man(s.substring(TAG.length() + 1)); return null; }
}
