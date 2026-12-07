package ru.tvink.stalbubble;

import net.minecraft.core.BlockPos;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Гравитационный пузырь: невидимый блок-носитель; видимость даёт рендер преломления. */
public class BubbleBlock extends BaseEntityBlock {
    static final VoxelShape PICK = box(4, 4, 4, 12, 12, 12);
    public BubbleBlock(Properties p) { super(p); }
    @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.INVISIBLE; }
    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) {
        // выделяется только тем, кто держит пузырь или в творческом — иначе сквозь него можно бить и ходить
        return c instanceof net.minecraft.world.phys.shapes.EntityCollisionContext ec && ec.getEntity() instanceof Player pl && pl.isCreative() ? PICK : Shapes.empty();
    }
    @Override public VoxelShape getCollisionShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return Shapes.empty(); }
    @Override public boolean propagatesSkylightDown(BlockState s, BlockGetter g, BlockPos p) { return true; }
    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new BubbleBE(p, s); }

    @Override public InteractionResult use(BlockState s, Level lv, BlockPos p, Player pl, InteractionHand h, BlockHitResult hit) {
        if (!(pl.isCreative() || pl.hasPermissions(2))) return InteractionResult.PASS;
        if (lv.isClientSide && lv.getBlockEntity(p) instanceof BubbleBE be) ru.tvink.stalbubble.client.BubbleClient.openScreen(be);
        return InteractionResult.sidedSuccess(lv.isClientSide);
    }

    @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level lv, BlockState s, BlockEntityType<T> t) {
        return lv.isClientSide ? null : createTickerHelper(t, StalBubble.BE.get(), BubbleBE::serverTick);
    }
}
