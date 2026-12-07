package ru.tvink.stalbubble;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.simple.SimpleChannel;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.function.Supplier;

@Mod("stalbubble")
public class StalBubble {
    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, "stalbubble");
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalbubble");
    static final DeferredRegister<BlockEntityType<?>> BES = DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, "stalbubble");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalbubble");

    public static final RegistryObject<Block> BUBBLE = BLOCKS.register("gravi_bubble", () -> new BubbleBlock(BlockBehaviour.Properties.of()
            .mapColor(MapColor.NONE).noCollission().noOcclusion().strength(-1f, 3600000f).noLootTable()));
    public static final RegistryObject<Item> BUBBLE_ITEM = ITEMS.register("gravi_bubble", () -> new BlockItem(BUBBLE.get(), new Item.Properties()));
    @SuppressWarnings("DataFlowIssue")
    public static final RegistryObject<BlockEntityType<BubbleBE>> BE = BES.register("gravi_bubble",
            () -> BlockEntityType.Builder.of(BubbleBE::new, BUBBLE.get()).build(null));
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("main", () -> CreativeModeTab.builder(CreativeModeTab.Row.TOP, 0)
            .title(Component.literal("Аномалии: пузырь")).icon(() -> new ItemStack(BUBBLE_ITEM.get()))
            .displayItems((p, o) -> o.accept(BUBBLE_ITEM.get())).build());

    public static final SimpleChannel NET = NetworkRegistry.newSimpleChannel(new ResourceLocation("stalbubble", "net"), () -> "1", "1"::equals, "1"::equals);

    public StalBubble() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        BLOCKS.register(bus); ITEMS.register(bus); BES.register(bus); TABS.register(bus);
        NET.registerMessage(0, SetTarget.class, SetTarget::enc, SetTarget::dec, SetTarget::handle);
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalbubble.client.BubbleClient.init(bus));
    }

    /** Клиент → сервер: куда телепортирует пузырь. has=false — сбросить. */
    public record SetTarget(BlockPos pos, boolean has, BlockPos to) {
        static void enc(SetTarget m, FriendlyByteBuf b) { b.writeBlockPos(m.pos); b.writeBoolean(m.has); b.writeBlockPos(m.to); }
        static SetTarget dec(FriendlyByteBuf b) { return new SetTarget(b.readBlockPos(), b.readBoolean(), b.readBlockPos()); }
        static void handle(SetTarget m, Supplier<NetworkEvent.Context> c) {
            c.get().enqueueWork(() -> {
                ServerPlayer p = c.get().getSender();
                if (p == null || !(p.isCreative() || p.hasPermissions(2))) return;
                if (p.distanceToSqr(m.pos.getX() + 0.5, m.pos.getY() + 0.5, m.pos.getZ() + 0.5) > 64 * 64) return;
                if (p.level().getBlockEntity(m.pos) instanceof BubbleBE be) {
                    be.setTarget(m.has ? m.to : null);
                    p.displayClientMessage(Component.literal(m.has ? "Пузырь ведёт в " + m.to.toShortString() : "Цель пузыря сброшена"), true);
                }
            });
            c.get().setPacketHandled(true);
        }
    }
}
