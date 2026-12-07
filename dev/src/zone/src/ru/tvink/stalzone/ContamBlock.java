package ru.tvink.stalzone;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.EntityCollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.loading.FMLEnvironment;

/**
 * Невидимый очаг заражения. Не мешает строить: его заменяет любой поставленный блок, через него
 * проходят, он не останавливает воду и не виден. Видно его (рамка и значок) только с предметом очага в руке.
 */
public class ContamBlock extends Block {
    public static final IntegerProperty LEVEL = IntegerProperty.create("level", 1, 3);
    public final Contam type;

    public ContamBlock(Contam type) {
        super(BlockBehaviour.Properties.of().mapColor(MapColor.NONE).replaceable().noCollission().noOcclusion()
                .noLootTable().strength(0f).sound(SoundType.WOOL).pushReaction(PushReaction.DESTROY));
        this.type = type;
        registerDefaultState(stateDefinition.any().setValue(LEVEL, 1));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(LEVEL); }

    @Override
    public RenderShape getRenderShape(BlockState s) { return RenderShape.INVISIBLE; }

    static boolean holding(CollisionContext ctx) {
        if (ctx instanceof EntityCollisionContext e && e.getEntity() instanceof Player p)
            return StalZone.isContamItem(p.getMainHandItem()) || StalZone.isContamItem(p.getOffhandItem());
        return false;
    }

    @Override
    public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext ctx) {
        return holding(ctx) ? Shapes.block() : Shapes.empty();
    }

    @Override
    public VoxelShape getCollisionShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext ctx) { return Shapes.empty(); }

    @Override
    public boolean propagatesSkylightDown(BlockState s, BlockGetter l, BlockPos p) { return true; }

    @Override
    public float getShadeBrightness(BlockState s, BlockGetter l, BlockPos p) { return 1.0f; }

    @Override
    public boolean isPathfindable(BlockState s, BlockGetter l, BlockPos p, PathComputationType t) { return true; }

    @Override
    public InteractionResult use(BlockState s, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
        ItemStack held = player.getItemInHand(hand);
        if (!(held.getItem() instanceof ContamItem ci)) return InteractionResult.PASS;
        Contam want = ci.type();
        int lvl = s.getValue(LEVEL);
        BlockState ns;
        if (want == type) { lvl = lvl % 3 + 1; ns = s.setValue(LEVEL, lvl); }
        else ns = StalZone.CONTAM.get(want).get().defaultBlockState().setValue(LEVEL, lvl);
        if (!level.isClientSide) {
            level.setBlock(pos, ns, 3);
            player.displayClientMessage(Component.literal("Очаг: " + want.title + ", уровень " + lvl
                    + " (радиус " + Contam.RADIUS[lvl] + ")"), true);
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    public void animateTick(BlockState s, Level level, BlockPos pos, RandomSource r) {
        if (FMLEnvironment.dist == Dist.CLIENT) ClientFx.marker(s, level, pos, r, type);
    }
}
