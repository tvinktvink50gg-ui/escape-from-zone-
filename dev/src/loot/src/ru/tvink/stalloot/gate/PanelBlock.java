package ru.tvink.stalloot.gate;

import net.minecraft.core.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;

/** Пульт на стене: нажал — шлюз поехал */
public class PanelBlock extends HorizontalDirectionalBlock implements EntityBlock {
    PanelBlock() { super(Properties.of().strength(-1, 3600000).noLootTable().noOcclusion().noCollission().sound(SoundType.METAL)); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.SOUTH)); }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
    @Override public BlockState getStateForPlacement(BlockPlaceContext c) { return defaultBlockState().setValue(FACING, c.getClickedFace().getAxis().isHorizontal() ? c.getClickedFace() : c.getHorizontalDirection().getOpposite()); }
    @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return GateBlock.turn(-.16, .22, -.5, .16, .9, -.3, s.getValue(FACING)); }
    @Override public RenderShape getRenderShape(BlockState s) { return RenderShape.ENTITYBLOCK_ANIMATED; }
    @Override public BlockEntity newBlockEntity(BlockPos p, BlockState s) { return new PanelBE(p, s); }
    @Override public void setPlacedBy(Level l, BlockPos p, BlockState s, LivingEntity e, ItemStack t) { if (!l.isClientSide && l.getBlockEntity(p) instanceof PanelBE b) { GateBE g = Press.near(l, p, null, 24); if (g != null) { b.link(g); if (e instanceof Player q) q.displayClientMessage(net.minecraft.network.chat.Component.literal("Пульт привязан: «" + g.name + "». Shift+ПКМ — настройки"), true); } else if (e instanceof Player q) q.displayClientMessage(net.minecraft.network.chat.Component.literal("§eШлюза рядом нет. Shift+ПКМ по пульту — выбрать"), true); } }
    @Override public InteractionResult use(BlockState s, Level l, BlockPos b, Player p, InteractionHand h, BlockHitResult r) { if (!l.isClientSide && l.getBlockEntity(b) instanceof PanelBE e) { if (p.isShiftKeyDown() && p.isCreative() && p.hasPermissions(2)) Press.edit((ServerPlayer) p, e.gate(), e); else Press.use((ServerPlayer) p, e); } return InteractionResult.sidedSuccess(l.isClientSide); }
}
