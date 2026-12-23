package ru.tvink.stalloot.gate;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.sounds.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.*;

/** Главный блок хранит всё, остальные — только, где он. Смещения относительные: копии карты для рейдов работают сами */
public class GateBE extends BlockEntity {
    public int dx, dy; public Gates.Kind kind = Gates.Kind.BIG; public String name = "Шлюз", key = ""; public int auto = 0; public boolean siren = true;
    public float t, t0; public int dir; public int idle; boolean fresh = true; BlockPos powered; public Object client;                                       // client — световая сетка GateRenderer
    public GateBE(BlockPos p, BlockState s) { super(Gates.GATE_BE.get(), p, s); }
    public Direction face() { return getBlockState().getValue(HorizontalDirectionalBlock.FACING); }
    public BlockPos corePos() { return Gates.at(worldPosition, face(), -dx, -dy); }
    public GateBE core() { return dx == 0 && dy == 0 ? this : level != null && level.isLoaded(corePos()) && level.getBlockEntity(corePos()) instanceof GateBE e && e.dx == 0 && e.dy == 0 ? e : null; }
    public boolean isCore() { return dx == 0 && dy == 0; } public boolean open() { return dir > 0 || dir == 0 && t > 0; } public boolean moving() { return dir != 0; }
    public Vec3 mid() { return Vec3.atBottomCenterOf(worldPosition).add(0, kind.h / 2.0, 0); }

    public void go(int d) { if (!isCore() || d == dir || dir == 0 && (d > 0 ? t >= kind.time : t <= 0)) return; if (siren) play("gate_buzz", .9f, 1); if (d > 0 && t >= 50 || d < 0 && t <= kind.time && t > 60) run(); dir = d; idle = 0; sync(); }
    public void toggle() { go(open() ? -1 : 1); }
    void power(boolean on, BlockPos p) { if (on && powered == null) { powered = p; go(1); } else if (!on && p.equals(powered)) { powered = null; go(-1); } }
    void play(String s, float v, float pitch) { Vec3 m = mid(); level.playSound(null, m.x, m.y, m.z, Gates.snd(s), SoundSource.BLOCKS, v * 1.6f, pitch); }
    void run() { play(kind == Gates.Kind.VAULT ? "gate_swing" : kind == Gates.Kind.SMALL ? "gate_move_small" : "gate_move", 1, 1); }
    boolean cross(float a) { return t0 < a && t >= a || t0 >= a && t < a; }

    void tick() {
        if (!isCore()) return; if (level.isClientSide) { ru.tvink.stalloot.client.GateRenderer.tick(this); if (dir != 0) { t0 = t; t = Math.max(0, Math.min(kind.time, t + dir)); } else t0 = t; return; }
        if (fresh) { fresh = false; leafs(t > 42); } t0 = t; if (dir == 0) { if (t > 0 && auto > 0 && ++idle > auto * 20 && powered == null && !blocked(9)) go(-1); return; }
        t = Math.max(0, Math.min(kind.time, t + dir)); boolean v = kind == Gates.Kind.VAULT; if (siren && level.getGameTime() % 24 == 0 && t > 10 && t < kind.time - 24) play("gate_buzz", .55f, 1);
        if (cross(v ? 32 : 26)) play("gate_bolt", 1, 1); if (dir > 0 && cross(v ? 46 : 40)) play("gate_steam", .9f, 1); if (cross(42)) leafs(dir > 0); if (dir > 0 && cross(50)) run(); if (dir < 0 && t0 == kind.time) run(); if (dir > 0 && cross(kind.time - 8) || dir < 0 && cross(v ? 58 : 52)) play("gate_stop", 1, dir > 0 ? 1 : .92f);
        if (dir < 0 && t > 52 && blocked(v ? 9 : kind.leaf(t))) { go(1); return; } if (t <= 0 || t >= kind.time) { dir = 0; idle = 0; sync(); } setChanged();
    }
    /** стоит ли кто-нибудь на пути створки */
    boolean blocked(double half) {
        Direction f = face(), r = f.getCounterClockWise(); Vec3 c = Vec3.atBottomCenterOf(worldPosition); double w = kind.w / 2.0, z = kind == Gates.Kind.VAULT ? 1.2 : .5; AABB b = new AABB(c, c).inflate(r.getAxis() == Direction.Axis.X ? w : z, 0, r.getAxis() == Direction.Axis.X ? z : w).expandTowards(0, kind.h, 0);
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, b, x -> !x.isSpectator() && !(x instanceof ArmorStand))) { double q = Math.abs((e.getX() - c.x) * r.getStepX() + (e.getZ() - c.z) * r.getStepZ()); if (half > 8 || q + e.getBbWidth() / 2 > half - .08) return true; } return false;
    }
    /** закрытый проём не пропускает свет */
    void leafs(boolean open) { Direction f = face(); for (int x = -kind.w / 2; x <= kind.w / 2; x++) for (int y = 0; y < kind.h; y++) { BlockPos p = Gates.at(worldPosition, f, x, y); BlockState s = level.getBlockState(p); if (s.getBlock() instanceof GateBlock && !kind.solid(x, y) && s.getValue(GateBlock.OPEN) != open) level.setBlock(p, s.setValue(GateBlock.OPEN, open), 2 | 16); } }

    public void sync() { setChanged(); if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 2); }
    @Override protected void saveAdditional(CompoundTag n) { super.saveAdditional(n); n.putInt("gx", dx); n.putInt("gy", dy); if (!isCore()) return; n.putString("kind", kind.id); n.putString("name", name); n.putString("key", key); n.putInt("auto", auto); n.putBoolean("siren", siren); n.putFloat("t", t); n.putInt("dir", dir); }
    @Override public void load(CompoundTag n) { super.load(n); dx = n.getInt("gx"); dy = n.getInt("gy"); if (!isCore()) return; kind = Gates.Kind.of(n.getString("kind")); if (n.contains("name")) name = n.getString("name"); key = n.getString("key"); auto = n.getInt("auto"); siren = !n.contains("siren") || n.getBoolean("siren"); float q = n.getFloat("t"); if (level == null || !level.isClientSide || Math.abs(q - t) > 6 || n.getInt("dir") == 0) t = t0 = q; dir = n.getInt("dir"); }
    @Override public CompoundTag getUpdateTag() { return saveWithoutMetadata(); } @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
    @Override public AABB getRenderBoundingBox() { return isCore() ? new AABB(worldPosition).inflate(kind.w + 1, 0, kind.w + 1).expandTowards(0, kind.h + 1, 0) : new AABB(worldPosition); }
}
