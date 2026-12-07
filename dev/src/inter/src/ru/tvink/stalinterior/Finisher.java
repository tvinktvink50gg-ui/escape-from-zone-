package ru.tvink.stalinterior;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;

import java.util.*;

/**
 * «Набор отделочника». ПКМ по блоку — применить режим, Shift+ПКМ в воздух — сменить режим.
 * 0 Обжить комнату: плинтусы, карнизы, розетки, выключатели у дверей, трубы в углах, следы времени.
 * 1 Состарить стену: пятна, трещины, отклеенные обои вокруг точки.
 * 2 Убрать отделку вокруг точки.
 */
public class Finisher extends Item {
    public static final String[] MODES = {"Обжить комнату", "Состарить стену", "Убрать отделку"};
    public static final String[] KINDS = {"Сырость", "Подтёк сырости", "Трещины", "Копоть", "Плесень", "Отклеенные обои", "Царапины", "Ржавые потёки"};

    public static void defaults(net.minecraft.nbt.CompoundTag t) {
        if (t.getBoolean("init")) return;
        t.putBoolean("init", true);
        for (String k : new String[]{"plinth", "cornice", "outlet", "switch", "pipe", "decal", "sameFloor", "doorways"}) t.putBoolean(k, true);
        t.putFloat("density", 0.07f); t.putInt("kinds", 0xFF);
        t.putFloat("outletChance", 0.06f); t.putFloat("pipeChance", 0.35f); t.putInt("maxCells", 600); t.putInt("radius", 4);
    }
    static net.minecraft.nbt.CompoundTag cfg(ItemStack s) { net.minecraft.nbt.CompoundTag t = s.getOrCreateTag(); defaults(t); return t; }
    /** случайный включённый вид следа или -1 */
    static int kind(net.minecraft.nbt.CompoundTag t, RandomSource r) {
        int m = t.getInt("kinds"); if (m == 0) return -1;
        for (int i = 0; i < 32; i++) { int k = r.nextInt(KINDS.length); if ((m >> k & 1) == 1) return k; }
        return -1;
    }
    static final int MAX_CELLS = 2500, RADIUS = 28, MAX_H = 8;

    public Finisher(Properties p) { super(p); }

    static int mode(ItemStack s) { return s.getOrCreateTag().getInt("mode") % MODES.length; }

    @Override public InteractionResultHolder<ItemStack> use(Level lv, Player pl, InteractionHand h) {
        ItemStack s = pl.getItemInHand(h);
        if (pl.isShiftKeyDown()) {
            if (lv.isClientSide) ru.tvink.stalinterior.client.FinisherScreen.open(h, cfg(s));
            return InteractionResultHolder.success(s);
        }
        return InteractionResultHolder.pass(s);
    }

    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        t.add(Component.literal("Режим: " + MODES[mode(s)]).withStyle(ChatFormatting.GOLD));
        t.add(Component.literal("ПКМ по полу/стене — применить").withStyle(ChatFormatting.GRAY));
        t.add(Component.literal("Shift+ПКМ в воздух — настройки (режим, что ставить)").withStyle(ChatFormatting.GRAY));
    }

    @Override public InteractionResult useOn(UseOnContext c) {
        Level lv = c.getLevel();
        if (c.getPlayer() != null && c.getPlayer().isShiftKeyDown()) return InteractionResult.PASS;
        if (lv.isClientSide) return InteractionResult.SUCCESS;
        ServerLevel sl = (ServerLevel) lv;
        int m = mode(c.getItemInHand());
        BlockPos start = c.getClickedPos().relative(c.getClickedFace());
        net.minecraft.nbt.CompoundTag cfg = cfg(c.getItemInHand());
        int n = switch (m) {
            case 0 -> room(sl, start, cfg);
            case 1 -> age(sl, start, Math.max(1, cfg.getInt("radius")), 0.35f, cfg);
            default -> clear(sl, start, Math.max(1, cfg.getInt("radius")), cfg);
        };
        sl.playSound(null, start, SoundEvents.WOOL_PLACE, SoundSource.BLOCKS, 1f, 0.8f);
        if (c.getPlayer() != null)
            c.getPlayer().displayClientMessage(Component.literal(MODES[m] + ": " + n + " элементов").withStyle(ChatFormatting.GREEN), true);
        return InteractionResult.CONSUME;
    }

    // ------------------------------------------------------------------ helpers
    /** зазор (px) от края клетки до поверхности стены в направлении d; -1 — не стена (декор, воздух) */
    static int wallGap(Level lv, BlockPos cell, Direction d) {
        BlockPos p = cell.relative(d); BlockState s = lv.getBlockState(p);
        if (s.getBlock() == Reg.THIN_WALL.get()) {
            Direction f = s.getValue(MimicBlock.FACING);
            if (f == d.getOpposite()) return 0;
            if (f == d) return 16 - s.getValue(MimicBlock.THICK);
            return -1;
        }
        if (s.isAir() || s.getBlock() instanceof Overlay || lv.getBlockEntity(p) != null) return -1;
        return s.isSolidRender(lv, p) && s.isCollisionShapeFullBlock(lv, p) ? 0 : -1;
    }
    static boolean wall(Level lv, BlockPos cell, Direction d) { return wallGap(lv, cell, d) >= 0; }
    static boolean free(Level lv, BlockPos p) { return lv.getBlockState(p).isAir(); }
    static boolean put(Level lv, BlockPos p, Block b, Direction f, RandomSource r) { return put(lv, p, b, f, r, -1, 0); }
    /** поставить накладку; variant -1 — случайный; gap — сдвиг к тонкой стене (px) */
    static boolean put(Level lv, BlockPos p, Block b, Direction f, RandomSource r, int variant, int gap) {
        if (!free(lv, p)) return false;
        BlockState s = b.defaultBlockState().setValue(HorizontalDirectionalBlock.FACING, f);
        if (b instanceof Overlay o && o.variants > 1) s = s.setValue(Overlay.V, variant >= 0 ? variant : r.nextInt(o.variants));
        if (gap <= 0) { lv.setBlock(p, s, 2); return true; }
        Direction w = f.getOpposite();
        lv.setBlock(p, Reg.OFFSET.get().defaultBlockState(), 2);
        if (lv.getBlockEntity(p) instanceof MimicBE be) be.set(s, w.getStepX() * gap, 0, w.getStepZ() * gap);
        return true;
    }

    /** найти пол под точкой */
    static BlockPos floor(Level lv, BlockPos p) {
        for (int i = 0; i < MAX_H && free(lv, p.below()); i++) p = p.below();
        return p;
    }

    static int ceilingGap(Level lv, BlockPos p) {
        for (int i = 1; i <= MAX_H; i++) if (!free(lv, p.above(i)) && !(lv.getBlockState(p.above(i)).getBlock() instanceof Overlay)) return i;
        return -1;
    }

    // ------------------------------------------------------------------ режимы
    static int room(ServerLevel lv, BlockPos clicked, net.minecraft.nbt.CompoundTag cfg) {
        RandomSource r = lv.random;
        BlockPos start = floor(lv, clicked);
        if (!free(lv, start) || ceilingGap(lv, start) < 0) return 0;
        // заливка пола комнаты
        Set<BlockPos> cells = new HashSet<>(); Deque<BlockPos> q = new ArrayDeque<>(List.of(start));
        net.minecraft.world.level.block.Block floorBlock = lv.getBlockState(start.below()).getBlock();
        int max = Math.max(20, Math.min(MAX_CELLS, cfg.getInt("maxCells")));
        boolean same = cfg.getBoolean("sameFloor"), doorways = cfg.getBoolean("doorways");
        while (!q.isEmpty() && cells.size() < max) {
            BlockPos p = q.poll();
            if (!cells.add(p)) continue;
            for (Direction d : Direction.Plane.HORIZONTAL) {
                BlockPos n = p.relative(d);
                if (cells.contains(n) || Math.abs(n.getX() - start.getX()) > RADIUS || Math.abs(n.getZ() - start.getZ()) > RADIUS) continue;
                if (!free(lv, n) || free(lv, n.below()) || ceilingGap(lv, n) <= 0 || isDoorGap(lv, n)) continue;
                if (same && lv.getBlockState(n.below()).getBlock() != floorBlock) continue;          // другой пол — другое помещение (подъезд, ванная)
                if (doorways && wall(lv, n, d.getClockWise()) && wall(lv, n, d.getCounterClockWise())) continue;   // узкий проём — граница комнаты
                q.add(n);
            }
        }
        int count = 0;
        if (cfg.getBoolean("plinth"))
            for (BlockPos p : cells) {
                if (!free(lv, p)) continue;
                for (Direction f : Direction.Plane.HORIZONTAL) {
                    Direction a = f.getOpposite(), b = f.getClockWise();
                    BlockPos diag = p.relative(a).relative(b);
                    BlockState ds = lv.getBlockState(diag);
                    if (!wall(lv, p, a) && !wall(lv, p, b) && !ds.isAir() && ds.isSolidRender(lv, diag) && lv.getBlockEntity(diag) == null
                            && cells.contains(p.relative(a)) && cells.contains(p.relative(b))) {
                        // внешний угол: плинтусы соседних клеток уже есть, добавим уголок в эту клетку
                        if (put(lv, p, Reg.PLINTH_OUTER.get(), f, r, -1, 0)) count++;
                        break;
                    }
                }
            }
        for (BlockPos p : cells) {
            int gap = ceilingGap(lv, p);
            List<Direction> walls = new ArrayList<>();
            for (Direction d : Direction.Plane.HORIZONTAL) if (wall(lv, p, d)) walls.add(d);
            if (walls.isEmpty()) continue;
            Direction w = walls.get(0), face = w.getOpposite();
            // стена должна быть по всей высоте клетки (а не декор/мебель сбоку)
            int g0 = wallGap(lv, p, w);
            Direction cornerF = null;
            for (Direction f : Direction.Plane.HORIZONTAL)
                if (walls.contains(f.getOpposite()) && walls.contains(f.getClockWise())) { cornerF = f; break; }
            if (cfg.getBoolean("plinth")) {
                if (cornerF != null && wallGap(lv, p, cornerF.getOpposite()) == 0 && wallGap(lv, p, cornerF.getClockWise()) == 0) {
                    if (put(lv, p, Reg.PLINTH_CORNER.get(), cornerF, r, -1, 0)) count++;
                } else if (put(lv, p, Reg.PLINTH.get(), face, r, -1, g0)) count++;
            }
            if (cfg.getBoolean("cornice") && gap >= 3) {
                BlockPos c = p.above(gap - 1); int gc = wallGap(lv, c, w);
                if (gc >= 0 && put(lv, c, Reg.CORNICE.get(), face, r, -1, gc)) count++;
            }
            if (cfg.getBoolean("pipe") && cornerF != null && r.nextFloat() < cfg.getFloat("pipeChance")) {
                for (int y = 1; y < gap - 1; y++) { int gy = wallGap(lv, p.above(y), w); if (gy >= 0 && put(lv, p.above(y), Reg.PIPE.get(), face, r, -1, gy)) count++; }
                continue;
            }
            BlockPos a1 = p.above(1); int g1 = wallGap(lv, a1, w);
            if (gap >= 3 && g1 >= 0) {
                if (nearDoor(lv, p)) { if (cfg.getBoolean("switch") && r.nextFloat() < 0.6f && put(lv, a1, Reg.SWITCH.get(), face, r, -1, g1)) count++; }
                else if (cfg.getBoolean("outlet") && r.nextFloat() < cfg.getFloat("outletChance") && put(lv, a1, Reg.OUTLET.get(), face, r, -1, g1)) count++;
            }
            if (cfg.getBoolean("decal"))
                for (int y = 1; y < gap - 1; y++) {
                    int gy = wallGap(lv, p.above(y), w);
                    if (gy < 0 || r.nextFloat() >= cfg.getFloat("density")) continue;
                    int k = kind(cfg, r);
                    if (k >= 0 && put(lv, p.above(y), Reg.DECAL.get(), face, r, k, gy)) count++;
                }
        }
        return count;
    }

    static boolean isDoorGap(Level lv, BlockPos p) {
        return lv.getBlockState(p).getBlock() instanceof net.minecraft.world.level.block.DoorBlock;
    }

    static boolean nearDoor(Level lv, BlockPos p) {
        for (Direction d : Direction.Plane.HORIZONTAL)
            for (int k = 1; k <= 2; k++) {
                BlockState s = lv.getBlockState(p.relative(d, k));
                if (s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock) return true;
            }
        return false;
    }

    static int age(ServerLevel lv, BlockPos c, int rad, float chance, net.minecraft.nbt.CompoundTag cfg) {
        RandomSource r = lv.random; int n = 0;
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-rad, -rad, -rad), c.offset(rad, rad, rad))) {
            if (!free(lv, p) || r.nextFloat() > chance) continue;
            for (Direction d : Direction.Plane.HORIZONTAL) {
                int g = wallGap(lv, p, d);
                if (g < 0) continue;
                int k = kind(cfg, r);
                if (k >= 0 && put(lv, p.immutable(), Reg.DECAL.get(), d.getOpposite(), r, k, g)) n++;
                break;
            }
        }
        return n;
    }

    /** какие типы убирать: по тем же галочкам, что и при расстановке */
    static boolean removable(Block b, net.minecraft.nbt.CompoundTag cfg) {
        if (b == Reg.PLINTH.get() || b == Reg.PLINTH_CORNER.get() || b == Reg.PLINTH_OUTER.get()) return cfg.getBoolean("plinth");
        if (b == Reg.CORNICE.get()) return cfg.getBoolean("cornice");
        if (b == Reg.OUTLET.get()) return cfg.getBoolean("outlet");
        if (b == Reg.SWITCH.get()) return cfg.getBoolean("switch");
        if (b == Reg.PIPE.get()) return cfg.getBoolean("pipe");
        if (b == Reg.DECAL.get()) return cfg.getBoolean("decal");
        return false;
    }

    static int clear(ServerLevel lv, BlockPos c, int rad, net.minecraft.nbt.CompoundTag cfg) {
        int n = 0;
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-rad, -rad, -rad), c.offset(rad, rad, rad)))
            if (removable(MimicBlock.mimicOf(lv, p).getBlock(), cfg)) { lv.setBlock(p, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 2); n++; }
        return n;
    }
}
