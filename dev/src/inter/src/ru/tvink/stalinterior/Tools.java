package ru.tvink.stalinterior;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

import java.util.List;

/** Инструменты: «Стенорез» (делает стены тоньше) и «Сдвигатель» (двигает декор по пикселю). */
public final class Tools {
    private Tools() {}
    static void msg(Player p, String s) { if (p != null) p.displayClientMessage(Component.literal(s).withStyle(ChatFormatting.GOLD), true); }

    /** Стенорез: ПКМ по блоку — сделать тонким (панель прижимается к дальней от тебя стороне),
     *  Shift+ПКМ по тонкой стене — вернуть полный блок, Shift+ПКМ в воздух — сменить толщину. */
    public static class WallCutter extends Item {
        static final int[] T = {2, 3, 4, 6, 8, 12};
        public WallCutter(Properties p) { super(p); }
        static int thick(ItemStack s) { var t = s.getOrCreateTag(); return t.contains("thick") ? t.getInt("thick") : T[t.getInt("t") % T.length]; }
        static int shape(ItemStack s) { return s.getOrCreateTag().getInt("shape") % 3; }
        public static final String[] SHAPES = {"Панель", "Угол (Г)", "Столбик в углу"};

        @Override public InteractionResultHolder<ItemStack> use(Level lv, Player pl, InteractionHand h) {
            ItemStack s = pl.getItemInHand(h);
            if (pl.isShiftKeyDown()) {
                if (lv.isClientSide) ru.tvink.stalinterior.client.CutterScreen.open(h, s.getOrCreateTag());
                return InteractionResultHolder.success(s);
            }
            return InteractionResultHolder.pass(s);
        }

        @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
            t.add(Component.literal("Форма: " + SHAPES[shape(s)] + ", толщина " + thick(s) + " px из 16").withStyle(ChatFormatting.GOLD));
            t.add(Component.literal("Угол/столбик ставится в сторону, ближе к которой ты кликнул").withStyle(ChatFormatting.GRAY));
            t.add(Component.literal("ПКМ по стене — сделать тоньше").withStyle(ChatFormatting.GRAY));
            t.add(Component.literal("Shift+ПКМ по тонкой — вернуть полный блок").withStyle(ChatFormatting.GRAY));
            t.add(Component.literal("Shift+ПКМ в воздух — форма и толщина").withStyle(ChatFormatting.GRAY));
        }

        @Override public InteractionResult useOn(UseOnContext c) {
            Level lv = c.getLevel(); BlockPos p = c.getClickedPos(); BlockState st = lv.getBlockState(p);
            Player pl = c.getPlayer();
            if (lv.isClientSide) return InteractionResult.SUCCESS;
            boolean isThin = st.getBlock() == Reg.THIN_WALL.get();
            if (pl != null && pl.isShiftKeyDown()) {
                if (isThin) { lv.setBlock(p, MimicBlock.mimicOf(lv, p), 3); msg(pl, "Стена восстановлена"); }
                return InteractionResult.CONSUME;
            }
            int t = thick(c.getItemInHand());
            Direction far = c.getClickedFace().getOpposite();
            BlockState src = isThin ? MimicBlock.mimicOf(lv, p) : st;
            if (!isThin && (!st.isSolidRender(lv, p) || lv.getBlockEntity(p) != null)) { msg(pl, "Это не полный блок стены"); return InteractionResult.FAIL; }
            int shape = shape(c.getItemInHand());
            boolean ccw = false;
            if (shape > 0 && far.getAxis().isHorizontal()) {
                // вторая сторона — та, к краю которой ближе точка клика
                net.minecraft.world.phys.Vec3 hit = c.getClickLocation().subtract(p.getX(), p.getY(), p.getZ());
                Direction cw = far.getClockWise();
                double along = cw.getAxis() == Direction.Axis.X ? hit.x : hit.z;
                boolean towardCw = cw.getAxisDirection() == Direction.AxisDirection.POSITIVE ? along > 0.5 : along < 0.5;
                ccw = !towardCw;
            } else if (shape > 0) shape = 0;
            BlockState thinSt = Reg.THIN_WALL.get().defaultBlockState().setValue(MimicBlock.FACING, far).setValue(MimicBlock.THICK, Math.max(1, Math.min(15, t)))
                    .setValue(MimicBlock.SHAPE, shape).setValue(MimicBlock.CCW, ccw);
            // с LittleTiles стена становится маленькими блоками — в свободной части клетки можно строить
            if (LtCompat.make(lv, p, src, MimicBlock.thinShape(thinSt))) {
                lv.playSound(null, p, SoundEvents.STONE_BREAK, SoundSource.BLOCKS, 0.7f, 1.3f);
                return InteractionResult.CONSUME;
            }
            lv.setBlock(p, thinSt, 3);
            if (lv.getBlockEntity(p) instanceof MimicBE be) be.set(src, 0, 0, 0);
            lv.playSound(null, p, SoundEvents.STONE_BREAK, SoundSource.BLOCKS, 0.7f, 1.3f);
            return InteractionResult.CONSUME;
        }
    }

    /** Сдвигатель: ПКМ — толкнуть декор от себя, Shift+ПКМ — к себе, Shift+ПКМ в воздух — шаг. */
    public static class Mover extends Item {
        static final int[] STEP = {1, 2, 4, 8};
        public Mover(Properties p) { super(p); }
        static int step(ItemStack s) { return STEP[s.getOrCreateTag().getInt("s") % STEP.length]; }

        @Override public InteractionResultHolder<ItemStack> use(Level lv, Player pl, InteractionHand h) {
            ItemStack s = pl.getItemInHand(h);
            if (pl.isShiftKeyDown()) {
                int i = (s.getOrCreateTag().getInt("s") + 1) % STEP.length; s.getOrCreateTag().putInt("s", i);
                if (!lv.isClientSide) msg(pl, "Шаг сдвига: " + STEP[i] + " px");
                return InteractionResultHolder.success(s);
            }
            return InteractionResultHolder.pass(s);
        }

        @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
            t.add(Component.literal("Шаг: " + step(s) + " px").withStyle(ChatFormatting.GOLD));
            t.add(Component.literal("ПКМ — толкнуть от себя, Shift+ПКМ — к себе").withStyle(ChatFormatting.GRAY));
            t.add(Component.literal("Shift+ПКМ в воздух — сменить шаг").withStyle(ChatFormatting.GRAY));
        }

        @Override public InteractionResult useOn(UseOnContext c) {
            Level lv = c.getLevel(); BlockPos p = c.getClickedPos(); Player pl = c.getPlayer();
            if (lv.isClientSide) return InteractionResult.SUCCESS;
            Direction d = c.getClickedFace().getOpposite();
            if (pl != null && pl.isShiftKeyDown()) d = d.getOpposite();
            int k = step(c.getItemInHand());
            final Direction dd = d;
            int[] res = new int[3];
            if (!edit(lv, p, pl, (b, i) -> {
                b.ox = clamp(b.ox + dd.getStepX() * k); b.oy = clamp(b.oy + dd.getStepY() * k); b.oz = clamp(b.oz + dd.getStepZ() * k);
                if (i == 0) { res[0] = b.ox; res[1] = b.oy; res[2] = b.oz; }
            })) return InteractionResult.FAIL;
            msg(pl, res[0] == 0 && res[1] == 0 && res[2] == 0 ? "Декор на месте" : "Сдвиг: " + res[0] + ", " + res[1] + ", " + res[2] + " px");
            lv.playSound(null, p, SoundEvents.WOOD_HIT, SoundSource.BLOCKS, 0.6f, 1.4f);
            return InteractionResult.CONSUME;
        }
        static int clamp(int v) { return Math.max(-15, Math.min(15, v)); }
    }

    /** Растяжитель: меняет высоту декора (двери 3 → 2.5 блока и т.п.), растягивая вокруг пола. */
    public static class Stretcher extends Item {
        public static final float[] SY = {5f / 6f, 0.8f, 1.25f, 0.9f, 0.75f, 1.1f};
        public static final String[] NAMES = {"3 → 2.5 блока (83%)", "2.5 → 2 блока (80%)", "2 → 2.5 блока (125%)", "90%", "75%", "110%"};
        public Stretcher(Properties p) { super(p); }
        static int idx(ItemStack s) { return s.getOrCreateTag().getInt("i") % SY.length; }

        @Override public InteractionResultHolder<ItemStack> use(Level lv, Player pl, InteractionHand h) {
            ItemStack s = pl.getItemInHand(h);
            if (pl.isShiftKeyDown()) {
                int i = (idx(s) + 1) % SY.length; s.getOrCreateTag().putInt("i", i);
                if (!lv.isClientSide) msg(pl, "Высота: " + NAMES[i]);
                return InteractionResultHolder.success(s);
            }
            return InteractionResultHolder.pass(s);
        }

        @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
            t.add(Component.literal("Высота: " + NAMES[idx(s)]).withStyle(ChatFormatting.GOLD));
            t.add(Component.literal("ПКМ по декору/двери — применить").withStyle(ChatFormatting.GRAY));
            t.add(Component.literal("Shift+ПКМ по блоку — вернуть исходный размер").withStyle(ChatFormatting.GRAY));
            t.add(Component.literal("Shift+ПКМ в воздух — сменить высоту").withStyle(ChatFormatting.GRAY));
            t.add(Component.literal("Растягивает от пола, двери продолжают открываться").withStyle(ChatFormatting.GRAY));
        }

        @Override public InteractionResult useOn(UseOnContext c) {
            Level lv = c.getLevel(); BlockPos p = c.getClickedPos(); Player pl = c.getPlayer();
            if (lv.isClientSide) return InteractionResult.SUCCESS;
            float v = pl != null && pl.isShiftKeyDown() ? 1f : SY[idx(c.getItemInHand())];
            if (!edit(lv, p, pl, (b, i) -> {
                b.sy = v;
                // у двухблочных (двери) опора — низ нижней половины
                if (b.mimic.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.DOUBLE_BLOCK_HALF))
                    b.py = b.mimic.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.DOUBLE_BLOCK_HALF)
                            == net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER ? -16 : 0;
                else b.py = MimicBE.AUTO;
            })) return InteractionResult.FAIL;
            msg(pl, v == 1f ? "Исходный размер" : "Высота: " + NAMES[idx(c.getItemInHand())]);
            lv.playSound(null, p, SoundEvents.WOOD_HIT, SoundSource.BLOCKS, 0.6f, 0.9f);
            return InteractionResult.CONSUME;
        }
    }

    interface Edit { void apply(MimicBE b, int i); }

    /** обернуть блок (и вторую половину двери) в сдвигаемый декор, применить правку, развернуть если всё по нулям */
    static boolean edit(Level lv, BlockPos p, Player pl, Edit e) {
        BlockState st = lv.getBlockState(p);
        if (st.isAir() || st.getBlock() == Reg.THIN_WALL.get()) return false;
        BlockState src = MimicBlock.mimicOf(lv, p);
        java.util.List<BlockPos> ps = new java.util.ArrayList<>(); ps.add(p);
        BlockPos q = MimicBlock.partner(lv, p, src); if (q != null) ps.add(q);
        for (BlockPos x : ps)
            if (lv.getBlockState(x).getBlock() != Reg.OFFSET.get() && lv.getBlockEntity(x) != null) { msg(pl, "Этот блок нельзя менять (у него есть содержимое)"); return false; }
        for (int i = 0; i < ps.size(); i++) {
            BlockPos x = ps.get(i);
            BlockState xs = lv.getBlockState(x);
            if (xs.getBlock() != Reg.OFFSET.get()) {
                lv.setBlock(x, Reg.OFFSET.get().defaultBlockState(), 18);
                if (lv.getBlockEntity(x) instanceof MimicBE b) b.set(xs, 0, 0, 0, 1f, MimicBE.AUTO);
            }
            if (lv.getBlockEntity(x) instanceof MimicBE b) {
                e.apply(b, i);
                if (b.trivial()) lv.setBlock(x, b.mimic, 18);
                else b.set(b.mimic, b.ox, b.oy, b.oz, b.sy, b.py);
            }
        }
        return true;
    }
}
