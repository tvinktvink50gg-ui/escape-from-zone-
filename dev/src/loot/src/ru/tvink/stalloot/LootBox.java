package ru.tvink.stalloot;

import com.google.gson.*;
import net.minecraft.core.*;
import net.minecraft.server.level.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.phys.*;
import net.minecraft.world.phys.shapes.*;

/** Ящик, шкаф, вешалка — рисует LootBoxRenderer, частями с анимацией */
public class LootBox extends HorizontalDirectionalBlock implements EntityBlock {
    public final String id, name, cat, sound; public final int slots; public final boolean wall; final VoxelShape[] shape = new VoxelShape[4];
    LootBox(String id, JsonObject j) {
        super(Properties.of().strength(2.5f).noOcclusion().sound(j.get("sound").getAsString().matches("cloth|zip") ? SoundType.WOOL : SoundType.METAL).isRedstoneConductor((a, b, c) -> false).isSuffocating((a, b, c) -> false).isViewBlocking((a, b, c) -> false)); this.id = id; name = j.get("name").getAsString(); cat = j.get("cat").getAsString(); sound = j.get("sound").getAsString(); slots = j.get("slots").getAsInt(); wall = j.get("kind").getAsString().equals("wall");
        JsonArray d = j.getAsJsonArray("dim"); double w = d.get(0).getAsDouble() * 8, h = Math.min(24, d.get(1).getAsDouble() * 16), z = d.get(2).getAsDouble() * 16; double z0 = wall ? 0 : Math.max(0, 8 - z / 2), z1 = wall ? z : Math.min(16, 8 + z / 2), y0 = 0;   // перёд — на юг
        shape[0] = Block.box(8 - w, y0, z0, 8 + w, h, z1); shape[1] = Block.box(16 - z1, y0, 8 - w, 16 - z0, h, 8 + w); shape[2] = Block.box(8 - w, y0, 16 - z1, 8 + w, h, 16 - z0); shape[3] = Block.box(z0, y0, 8 - w, z1, h, 8 + w); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.SOUTH));
    }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
    @Override public BlockState getStateForPlacement(BlockPlaceContext c) { Direction f = c.getClickedFace(); return defaultBlockState().setValue(FACING, wall && f.getAxis().isHorizontal() ? f : c.getHorizontalDirection().getOpposite()); }
    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return shape[s.getValue(FACING).get2DDataValue()]; }
    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return id.equals("coat_rack") ? Shapes.empty() : getShape(s, g, p, c); }
    @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.ENTITYBLOCK_ANIMATED; }
    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new LootBoxBE(p, s); }
    @SuppressWarnings("unchecked") @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level l, BlockState s, BlockEntityType<T> t) { return t != LootMod.BE.get() ? null : (a, b, c, e) -> { if (a.isClientSide) ((LootBoxBE) e).client(); else ((LootBoxBE) e).server(); }; }
    @Override public InteractionResult use(BlockState s, Level l, BlockPos b, Player p, InteractionHand h, BlockHitResult r) { if (!l.isClientSide && l.getBlockEntity(b) instanceof LootBoxBE e) e.open((ServerPlayer) p); return InteractionResult.sidedSuccess(l.isClientSide); }
    @Override public void onRemove(BlockState s, Level l, BlockPos b, BlockState n, boolean m) { if (!s.is(n.getBlock())) { if (l.getBlockEntity(b) instanceof LootBoxBE e) Containers.dropContents(l, b, e); super.onRemove(s, l, b, n, m); } }
}
