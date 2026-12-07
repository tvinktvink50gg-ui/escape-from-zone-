package ru.tvink.stalinterior;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.*;

/** Точная установка декора: Shift+ПКМ с блоком в руке — декор встаёт туда, куда смотрит прицел (с точностью до пикселя). */
@Mod.EventBusSubscriber(modid = "stalinterior")
public final class Place {
    private Place() {}
    static final Set<String> DECOR = Set.of("sbm", "zcraft_decorations", "doomsday_decoration", "stalkercubedreborn", "stalinterior", "tarkovdayz", "minecraft");
    static boolean busy;

    static boolean eligible(ItemStack s) {
        if (s.isEmpty()) return false;
        var it = s.getItem();
        if (it instanceof Tools.Mover || it instanceof Tools.Stretcher || it instanceof Tools.WallCutter || it instanceof Finisher) return false;
        String ns = BuiltInRegistries.ITEM.getKey(it).getNamespace();
        return it instanceof BlockItem || (DECOR.contains(ns) && !ns.equals("minecraft"));
    }

    @SubscribeEvent(priority = EventPriority.LOW)
    public static void onClick(PlayerInteractEvent.RightClickBlock e) {
        Player pl = e.getEntity();
        if (busy || e.isCanceled() || !pl.isShiftKeyDown() || !eligible(e.getItemStack())) return;
        e.setCanceled(true);
        e.setCancellationResult(InteractionResult.sidedSuccess(e.getLevel().isClientSide));
        if (e.getLevel().isClientSide) return;
        Level lv = e.getLevel();
        BlockPos c = e.getPos(); Direction face = e.getFace() == null ? Direction.UP : e.getFace();
        Vec3 hit = e.getHitVec().getLocation();
        BlockPos a = c.relative(face);
        // запомнить окрестность
        Map<BlockPos, BlockState> before = new HashMap<>();
        for (BlockPos p : BlockPos.betweenClosed(a.offset(-2, -2, -2), a.offset(2, 3, 2))) before.put(p.immutable(), lv.getBlockState(p));
        ItemStack st = e.getItemStack();
        int cnt = st.getCount();
        ItemStack back = st.copyWithCount(1);
        busy = true;
        try { st.useOn(new UseOnContext(pl, e.getHand(), e.getHitVec())); }
        finally { busy = false; }
        if (pl.getAbilities().instabuild) st.setCount(cnt);
        List<BlockPos> placed = new ArrayList<>();
        for (var en : before.entrySet()) {
            BlockState now = lv.getBlockState(en.getKey());
            if (now.getBlock() != en.getValue().getBlock() && !now.isAir()) placed.add(en.getKey());
        }
        if (placed.isEmpty()) return;
        placed.sort(Comparator.comparingInt(BlockPos::getY));
        BlockPos base = placed.get(0);
        int[] o = new int[3];
        for (Direction.Axis ax : Direction.Axis.values()) {
            if (ax == face.getAxis()) continue;
            double v = (ax.choose(hit.x, hit.y, hit.z) - (ax.choose(base.getX(), base.getY(), base.getZ()) + 0.5)) * 16;
            int px = (int) Math.round(v);
            if (Math.abs(px) > 8) px = 0;
            o[ax.ordinal()] = px;
        }
        DecorEntity de = Reg.DECOR.get().create(lv);
        if (de == null) return;
        for (BlockPos p : placed) {
            BlockState s = lv.getBlockState(p);
            if (s.getBlock() instanceof MimicBlock || s.getBlock() instanceof Overlay || lv.getBlockEntity(p) != null) continue;
            if (s.isSolidRender(lv, p) && s.isCollisionShapeFullBlock(lv, p)) continue;   // обычные полные блоки ставятся как всегда
            de.rel.add(p.subtract(base)); de.st.add(s);
        }
        if (de.st.isEmpty()) return;
        for (int i = 0; i < de.rel.size(); i++) lv.setBlock(base.offset(de.rel.get(i)), net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 18);
        de.item = back;
        de.setPos(base.getX() + o[0] / 16.0, base.getY() + o[1] / 16.0, base.getZ() + o[2] / 16.0);
        de.sync();
        lv.addFreshEntity(de);
        if (pl instanceof net.minecraft.server.level.ServerPlayer sp) Adjust.start(sp, de, true);
    }
}
