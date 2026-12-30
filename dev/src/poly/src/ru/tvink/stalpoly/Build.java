package ru.tvink.stalpoly;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.FloatTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.Half;
import net.minecraft.world.phys.AABB;

import java.util.*;

/** Строит полигон в пустом мире. Север — −z. Метка версии хранится блоком под площадкой: другая версия — строим заново. */
final class Build {
    static final int Y = 0, VER = 2;                                        // Y — первый воздушный слой над травой (−64 + 64)
    /** место: x, высота над землёй, z, поворот */
    static final Map<String, double[]> PLACES = new LinkedHashMap<>();
    static {
        PLACES.put("hub", new double[]{.5, 0, .5, 180}); PLACES.put("range", new double[]{.5, 0, -13.5, 180}); PLACES.put("house", new double[]{33.5, 0, -11.5, 180}); PLACES.put("moves", new double[]{-32.5, 0, -11.5, 180});
        PLACES.put("doors", new double[]{35.5, 0, 18.5, 0}); PLACES.put("boxes", new double[]{35.5, 0, 5.5, 0}); PLACES.put("anomaly", new double[]{-32.5, 0, 12.5, 0}); PLACES.put("dark", new double[]{-61.5, 0, .5, 90}); PLACES.put("pit", new double[]{.5, 6, 33.5, 0}); PLACES.put("show", new double[]{80.5, 0, .5, -90});
    }
    private static ServerLevel w;
    private static BlockState b(String id) { return BuiltInRegistries.BLOCK.get(new ResourceLocation(id)).defaultBlockState(); }
    private static final BlockState AIR = Blocks.AIR.defaultBlockState(), CON = Blocks.LIGHT_GRAY_CONCRETE.defaultBlockState(), DARK = Blocks.GRAY_CONCRETE.defaultBlockState(), WHITE = Blocks.WHITE_CONCRETE.defaultBlockState(), YEL = Blocks.YELLOW_CONCRETE.defaultBlockState(), WALL = Blocks.STONE_BRICKS.defaultBlockState(), WOOD = Blocks.SPRUCE_PLANKS.defaultBlockState();
    private static void set(int x, int y, int z, BlockState s) { w.setBlock(new BlockPos(x, Y + y, z), s, 2 | 16); }
    private static void fill(int x0, int y0, int z0, int x1, int y1, int z1, BlockState s) { for (int x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) for (int z = Math.min(z0, z1); z <= Math.max(z0, z1); z++) for (int y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) set(x, y, z, s); }
    private static void room(int x0, int y0, int z0, int x1, int y1, int z1, BlockState s) { fill(x0, y0, z0, x1, y1, z0, s); fill(x0, y0, z1, x1, y1, z1, s); fill(x0, y0, z0, x0, y1, z1, s); fill(x1, y0, z0, x1, y1, z1, s); }
    /** надпись в воздухе; yaw — куда смотрит лицом */
    private static void text(double x, double y, double z, float yaw, float size, String s) { text(x, y, z, yaw, size, Component.literal(s)); }
    private static void text(double x, double y, double z, float yaw, float size, Component s) {
        CompoundTag t = new CompoundTag(); t.putString("id", "minecraft:text_display"); t.putString("text", Component.Serializer.toJson(s)); t.putString("billboard", "fixed"); t.putString("alignment", "center"); t.putInt("background", 0x90000000); t.putInt("line_width", 400); t.putFloat("view_range", 3); CompoundTag q = new CompoundTag(); q.put("left_rotation", f(0, 0, 0, 1)); q.put("right_rotation", f(0, 0, 0, 1)); q.put("translation", f(0, 0, 0)); q.put("scale", f(size, size, size)); t.put("transformation", q);
        Entity e = EntityType.loadEntityRecursive(t, w, a -> a); if (e == null) return; e.moveTo(x, Y + y, z, yaw, 0); e.addTag("poly_text"); w.addFreshEntity(e);
    }
    private static ListTag f(float... v) { ListTag l = new ListTag(); for (float a : v) l.add(FloatTag.valueOf(a)); return l; }
    private static void dummy(double x, double z, float yaw, String suit, String vest) {
        Entity e = Act.npc(w, "raider", "akm", suit, true, 0, "poly_dummy"); if (e == null) return; e.moveTo(x, Y, z, yaw, 0); e.addTag(StalPoly.DUMMY); e.addTag("poly_text"); if (e instanceof Mob m) { m.yBodyRot = m.yHeadRot = yaw; m.setNoAi(true); m.setPersistenceRequired(); }
        if (vest != null) { CompoundTag v = new CompoundTag(); v.putString("id", vest); v.putByte("Count", (byte) 1); e.getPersistentData().put("stalarmor", v); } w.addFreshEntity(e);
    }

    static void make(MinecraftServer srv, boolean force) {
        w = srv.getLevel(StalPoly.RANGE); if (w == null) return; BlockPos mark = new BlockPos(0, Y - 5, 0); BlockState want = List.of(Blocks.OAK_LOG, Blocks.BIRCH_LOG, Blocks.SPRUCE_LOG, Blocks.ACACIA_LOG, Blocks.JUNGLE_LOG).get(VER % 5).defaultBlockState(); if (!force && w.getBlockState(mark) == want) return; long t0 = System.currentTimeMillis();
        for (Entity e : w.getEntities((Entity) null, new AABB(-120, -20, -160, 260, 60, 160), e -> e.getTags().contains("poly_text") || e.getTags().contains(Act.FOE))) e.discard();
        w.setDefaultSpawnPos(new BlockPos(0, Y, 0), 180); w.getServer().overworld();
        // --- площадка и дорожки
        fill(-14, -1, -12, 14, -1, 12, CON); room(-14, -1, -12, 14, -1, 12, DARK); fill(-44, -1, -1, 44, -1, 1, DARK); fill(-1, -1, 12, 1, -1, 34, DARK); fill(44, -1, -1, 80, -1, 1, DARK); fill(-62, -1, -1, -44, -1, 1, DARK);
        for (int x = -42; x <= 42; x += 12) for (int z = -10; z <= 10; z += 20) lamp(x, z);
        text(0, 3.2, -11, 0, 1.6f, "ТИР ↑"); text(11, 2.6, -6, 90, 1.2f, "Дом для штурма, выставка →"); text(11, 2.6, 6, 90, 1.2f, "Двери, шлюзы, ящики →"); text(-11, 2.6, -6, -90, 1.2f, "← Движения"); text(-11, 2.6, 6, -90, 1.2f, "← Аномалии, тёмная комната"); text(0, 3.2, 11, 180, 1.6f, "АРЕНА МУТАНТОВ ↓"); text(0, 1.9, 5.5, 180, .8f, "F7 — меню полигона: оружие, броня, враги, места, погода");
        // --- тир: 100 метров
        fill(-12, -1, -125, 12, -1, -13, CON); fill(-13, 0, -125, -13, 4, -16, WALL); fill(13, 0, -125, 13, 4, -16, WALL); fill(-13, 0, -126, 13, 11, -126, WALL); fill(-12, 0, -125, 12, 6, -125, Blocks.HAY_BLOCK.defaultBlockState()); fill(-10, 0, -16, 10, 0, -16, b("minecraft:smooth_stone_slab"));
        for (int d = 10; d <= 100; d += 10) { int z = -16 - d; fill(-12, -1, z, 12, -1, z, d % 50 == 0 ? YEL : WHITE); if (d % 10 == 0) text(-12.4, 2.4, z + .5, -90, 1.5f, d + " м"); if (d == 10 || d == 25 || d == 50) text(12.4, 2.4, z + .5, 90, 1.5f, d + " м"); }
        String[][] who = {{"stalmil:bandit_1", null, "без брони"}, {"stalmil:loner_3", "stalarmor:kora_black", "лёгкий броник"}, {"stalmil:merc_1", "stalarmor:storm_black", "тяжёлый броник"}, {"stalmil:bastion", null, "экзоскелет"}};
        for (int d : new int[]{10, 25, 50, 100}) for (int i = 0; i < 4; i++) { double x = -7.5 + i * 5, z = -16 - d + .5; if (d == 10 || d == 50) dummy(x + .5, z, 0, who[i][0], who[i][1]); else set((int) Math.floor(x), 1, -16 - d, Blocks.TARGET.defaultBlockState()); if (d == 10) text(x + .5, 2.5, z - .3, 0, .8f, who[i][2]); }
        text(0, 5.4, -124.4, 0, 3, "100 м ниже — жёлтая черта"); text(0, 2.2, -16.6, 0, .7f, "Манекены показывают урон, часть тела и урон в секунду. Не умирают.");
        // --- дом для штурма: два этажа, пять комнат, окна
        int hx = 22, hz = -44; fill(hx - 2, -1, hz - 2, hx + 24, -1, hz + 28, CON); fill(hx, 0, hz, hx + 22, 9, hz + 26, AIR); room(hx, 0, hz, hx + 22, 8, hz + 26, WALL); fill(hx, 4, hz, hx + 22, 4, hz + 26, WOOD); fill(hx, 9, hz, hx + 22, 9, hz + 26, DARK);
        for (int fl = 0; fl < 2; fl++) { int y = fl * 5; int h = fl == 0 ? 3 : 8; fill(hx + 1, y, hz + 9, hx + 21, h, hz + 9, WALL); fill(hx + 1, y, hz + 17, hx + 21, h, hz + 17, WALL); fill(hx + 11, y, hz + 1, hx + 11, h, hz + 25, WALL); for (int[] d : new int[][]{{5, 9}, {16, 9}, {5, 17}, {16, 17}}) fill(hx + d[0], y, hz + d[1], hx + d[0], y + 1, hz + d[1], AIR); for (int z : new int[]{5, 13, 21}) fill(hx + 11, y, hz + z, hx + 11, y + 1, hz + z, AIR); for (int z = 3; z < 25; z += 5) for (int x : new int[]{0, 22}) fill(hx + x, y + 1, hz + z, hx + x, y + 1, hz + z + 1, Blocks.IRON_BARS.defaultBlockState()); fill(hx + 4, y + 1, hz, hx + 5, y + 1, hz, AIR); fill(hx + 16, y + 1, hz, hx + 17, y + 1, hz, AIR); }
        fill(hx + 11, 0, hz + 26, hx + 11, 1, hz + 26, AIR); fill(hx + 3, 0, hz + 26, hx + 3, 1, hz + 26, AIR); fill(hx + 11, 0, hz + 22, hx + 11, 1, hz + 25, AIR);
        for (int i = 0; i < 5; i++) { fill(hx + 13, i, hz + 11 + i, hx + 14, i, hz + 11 + i, b("minecraft:spruce_stairs").setValue(StairBlock.FACING, Direction.SOUTH)); fill(hx + 13, i + 1, hz + 11 + i, hx + 14, 4, hz + 11 + i, AIR); } fill(hx + 13, 4, hz + 11, hx + 14, 4, hz + 14, AIR);
        for (int fl = 0; fl < 2; fl++) for (int[] c : new int[][]{{3, 4}, {8, 6}, {18, 5}, {14, 3}, {4, 13}, {19, 13}, {8, 21}, {18, 22}}) fill(hx + c[0], fl * 5, hz + c[1], hx + c[0] + 1, fl * 5 + (c[0] % 2), hz + c[1], b("minecraft:barrel")); for (int[] c : new int[][]{{5, 5}, {17, 5}, {5, 13}, {17, 13}, {5, 21}, {17, 21}}) { light(hx + c[0], 3, hz + c[1]); light(hx + c[0], 8, hz + c[1]); }
        text(hx + 11.5, 3, hz + 27.2, 0, 1, "ДОМ ДЛЯ ШТУРМА. Меню → Враги → «в дом»");
        // --- движения: присед, ползком, прыжки, выглядывание, лестница
        int mx = -44; fill(mx, -1, -44, mx + 24, -1, -14, CON); for (int i = 0; i < 6; i++) { fill(mx + 2, 0, -18 - i * 2, mx + 2, 2, -18 - i * 2, DARK); fill(mx + 4, 0, -18 - i * 2, mx + 4, 2, -18 - i * 2, DARK); } fill(mx + 2, 1, -28, mx + 4, 2, -18, AIR); for (int z = -28; z <= -18; z++) { set(mx + 2, 0, z, DARK); set(mx + 4, 0, z, DARK); set(mx + 2, 1, z, DARK); set(mx + 4, 1, z, DARK); set(mx + 3, 1, z, b("minecraft:smooth_stone_slab").setValue(BlockStateProperties.SLAB_TYPE, net.minecraft.world.level.block.state.properties.SlabType.TOP)); } text(mx + 3.5, 2.8, -16.8, 0, .9f, "Присесть");
        for (int z = -28; z <= -18; z++) { set(mx + 7, 0, z, DARK); set(mx + 9, 0, z, DARK); fill(mx + 7, 1, z, mx + 9, 1, z, DARK); } text(mx + 8.5, 2.8, -16.8, 0, .9f, "Ползком (C)"); for (int i = 0; i < 6; i++) fill(mx + 12, 0, -18 - i * 3, mx + 13, i % 3, -18 - i * 3, WOOD); text(mx + 13, 4, -16.8, 0, .9f, "Прыжки");
        for (int i = 0; i < 4; i++) { fill(mx + 17, 0, -19 - i * 6, mx + 20, 2, -19 - i * 6, WALL); set(mx + (i % 2 == 0 ? 17 : 20), 0, -20 - i * 6, WALL); set(mx + (i % 2 == 0 ? 17 : 20), 1, -20 - i * 6, WALL); dummy(mx + (i % 2 == 0 ? 22 : 16) + .5, -24.5 - i * 6, 0, "stalmil:bandit_" + (i + 1), null); } text(mx + 19, 3.4, -16.8, 0, .9f, "Выглядывать Q / E"); fill(mx + 2, 0, -38, mx + 6, 5, -34, WALL); for (int y = 0; y < 6; y++) set(mx + 4, y, -33, Blocks.LADDER.defaultBlockState().setValue(LadderBlock.FACING, Direction.SOUTH)); text(mx + 4.5, 6.6, -32.8, 0, .9f, "Лестница и крыша");
        // --- двери, шлюзы, ящики
        fill(16, -1, 8, 58, -1, 46, CON); fill(16, 0, 28, 58, 8, 28, WALL); String[] gates = {"gate_small", "gate_big", "gate_vault"}; int[] gx = {23, 35, 48}; for (int i = 0; i < 3; i++) gate(gates[i], gx[i], 28); text(35.5, 9.6, 27.3, 180, 1.4f, "ШЛЮЗЫ: пульт рядом, Shift+ПКМ по пульту — настройка"); int k = 0; for (var id : BuiltInRegistries.BLOCK.keySet()) if (id.getNamespace().equals("stalloot") && !id.getPath().startsWith("gate")) { int x = 18 + k % 13 * 3, z = 10 + k / 13 * 3; BlockState s = BuiltInRegistries.BLOCK.get(id).defaultBlockState(); if (s.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) s = s.setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.NORTH); set(x, 0, z, s); k++; } text(35.5, 3, 8.2, 180, 1.1f, "ЯЩИКИ ДЛЯ ОБЫСКА");
        for (int i = 0; i < 3; i++) { fill(20 + i * 8, 0, 40, 26 + i * 8, 3, 40, WALL); BlockState d = b(i == 0 ? "minecraft:iron_door" : i == 1 ? "minecraft:spruce_door" : "minecraft:dark_oak_door").setValue(DoorBlock.FACING, Direction.SOUTH); set(23 + i * 8, 0, 40, d); set(23 + i * 8, 1, 40, d.setValue(DoorBlock.HALF, net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER)); } text(31.5, 5, 39.2, 180, 1.1f, "ДВЕРИ: запереть — «Набор слесаря»");
        // --- аномалии
        k = 0; fill(-60, -1, 8, -18, -1, 46, b("minecraft:coarse_dirt")); for (var id : BuiltInRegistries.BLOCK.keySet()) if (id.getNamespace().equals("stalarts") && id.getPath().startsWith("anomaly_")) { int x = -54 + k % 4 * 11, z = 15 + k / 4 * 12; set(x, 0, z, BuiltInRegistries.BLOCK.get(id).defaultBlockState()); text(x + .5, 3.6, z - 3.5, 180, 1.1f, BuiltInRegistries.BLOCK.get(id).getName()); k++; } room(-60, 0, 8, -18, 0, 46, Blocks.OAK_FENCE.defaultBlockState()); fill(-34, 0, 8, -30, 0, 8, AIR);
        // --- тёмная комната
        fill(-86, 0, -8, -63, 6, 9, WALL); fill(-85, 0, -7, -64, 4, 8, AIR); fill(-63, 0, 0, -63, 1, 0, AIR); fill(-66, 0, -3, -66, 4, 4, WALL); text(-62.4, 3, .5, -90, 1, "ТЁМНАЯ КОМНАТА"); for (int i = 0; i < 6; i++) set(-70 - i * 2, 0, -5 + i * 2 % 11, b("minecraft:barrel")); dummy(-82.5, .5, -90, "stalmil:merc_2", null);
        k = 0; for (String l : new String[]{"stalunder:lamp", "stalunder:bra", "stalunder:lamp_blink", "stalunder:lamp_alarm"}) { BlockState s = b(l); if (!s.isAir()) set(-76 + k++ * 3, 4, -6, s); }
        // --- арена мутантов: яма 40×40, смотреть с мостков
        fill(-20, -1, 38, 20, -1, 78, b("minecraft:podzol")); room(-21, 0, 37, 21, 5, 79, WALL); fill(-21, 5, 34, 21, 5, 37, WOOD); fill(-21, 6, 37, 21, 6, 37, Blocks.IRON_BARS.defaultBlockState()); fill(-1, 5, 32, 1, 5, 34, WOOD); for (int i = 0; i < 6; i++) { fill(-1, i, 27 + i, 1, i, 27 + i, b("minecraft:spruce_stairs").setValue(StairBlock.FACING, Direction.SOUTH)); if (i > 0) fill(-1, 0, 27 + i, 1, i - 1, 27 + i, WOOD); } for (int[] c : new int[][]{{-10, 50}, {8, 55}, {-5, 66}, {12, 70}, {-14, 72}}) fill(c[0], 0, c[1], c[0] + 2, 2, c[1] + 1, DARK); text(.5, 9, 37.5, 180, 1.4f, "АРЕНА: меню → Враги, расстояние 25");
        w.setBlock(mark, want, 2); StalPoly.LOG.info("[полигон] построен за {} мс", System.currentTimeMillis() - t0);
    }
    private static void lamp(int x, int z) { fill(x, 0, z, x, 3, z, Blocks.IRON_BARS.defaultBlockState()); set(x, 4, z, Blocks.SEA_LANTERN.defaultBlockState()); }
    private static void light(int x, int y, int z) { set(x, y, z, Blocks.LIGHT.defaultBlockState().setValue(LightBlock.LEVEL, 12)); }
    /** шлюз ставит сам предмет stalloot — его же правилами */
    private static void gate(String id, int x, int z) {
        var it = BuiltInRegistries.ITEM.get(new ResourceLocation("stalloot", id)); if (it == net.minecraft.world.item.Items.AIR) return; var p = net.minecraftforge.common.util.FakePlayerFactory.getMinecraft(w); p.setGameMode(net.minecraft.world.level.GameType.CREATIVE); p.setPos(x + .5, Y, z - 3); p.setShiftKeyDown(true); p.setYRot(0); BlockPos at = new BlockPos(x, Y, z);
        for (String q : new String[]{id, "gate_panel"}) { BlockPos h = q.equals(id) ? at : at.offset(-6, 1, 0); var st = new net.minecraft.world.item.ItemStack(BuiltInRegistries.ITEM.get(new ResourceLocation("stalloot", q))); p.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND, st); if (!st.isEmpty()) st.useOn(new net.minecraft.world.item.context.UseOnContext(p, net.minecraft.world.InteractionHand.MAIN_HAND, new net.minecraft.world.phys.BlockHitResult(h.getCenter().add(0, 0, -.5), Direction.NORTH, h, false))); } p.setShiftKeyDown(false);
    }

    /** все блоки мода в ряд — посмотреть размеры, картинки и хитбоксы рядом с человеком */
    static int show(MinecraftServer srv, String mod) {
        make(srv, false); w = srv.getLevel(StalPoly.RANGE); fill(78, 0, -46, 200, 12, 46, AIR); fill(78, -1, -46, 200, -1, 46, CON); for (Entity e : w.getEntities((Entity) null, new AABB(77, -5, -48, 202, 40, 48), e -> e.getTags().contains("poly_text"))) e.discard(); int n = 0, step = 5, row = 17;
        for (var id : BuiltInRegistries.BLOCK.keySet()) { if (!id.getNamespace().equals(mod)) continue; BlockState s = BuiltInRegistries.BLOCK.get(id).defaultBlockState(); if (s.isAir()) continue; if (n >= row * 23) break; int x = 86 + n / row * step, z = -40 + n % row * step; if (s.hasProperty(BlockStateProperties.HORIZONTAL_FACING)) s = s.setValue(BlockStateProperties.HORIZONTAL_FACING, Direction.WEST); BlockPos p = new BlockPos(x, Y, z); try { w.setBlock(p, s, 3); s.getBlock().setPlacedBy(w, p, s, null, net.minecraft.world.item.ItemStack.EMPTY); } catch (Exception e) { StalPoly.LOG.debug("выставка {}", id, e); } text(x - .9, .25, z + .5, 90, .45f, id.getPath()); n++; }
        dummy(82.5, 2.5, 90, "stalmil:loner_3", null); return n;
    }
}
