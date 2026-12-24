package ru.tvink.staldecor;

import com.google.gson.*;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.*;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.simple.SimpleChannel;
import net.minecraftforge.registries.*;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.*;

@Mod(StalDecor.ID)
public final class StalDecor {
    public static final String ID = "staldecor";
    /** вещь из каталога decor.json */
    public record Thing(String id, String ru, String cat, int light, boolean soft) {}
    public static final Map<String, Thing> ALL = new LinkedHashMap<>(); public static final Map<String, RegistryObject<Item>> ITEMS = new LinkedHashMap<>(); static final Map<UUID, int[]> TURN = new HashMap<>();
    static final DeferredRegister<net.minecraft.world.level.block.Block> B = DeferredRegister.create(ForgeRegistries.BLOCKS, ID); static final DeferredRegister<Item> I = DeferredRegister.create(ForgeRegistries.ITEMS, ID); static final DeferredRegister<BlockEntityType<?>> E = DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, ID); static final DeferredRegister<CreativeModeTab> T = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, ID);
    public static final RegistryObject<DecorBlock> BLOCK = B.register("decor", () -> new DecorBlock(BlockBehaviour.Properties.of().strength(-1, 3600000).noLootTable().noOcclusion().dynamicShape().sound(SoundType.METAL).lightLevel(s -> s.getValue(DecorBlock.LIGHT)).isValidSpawn((s, l, p, t) -> false).isRedstoneConductor((s, l, p) -> false).isSuffocating((s, l, p) -> false).isViewBlocking((s, l, p) -> false).forceSolidOn()));
    @SuppressWarnings("ConstantConditions") public static final RegistryObject<BlockEntityType<DecorBE>> BE = E.register("decor", () -> BlockEntityType.Builder.of(DecorBE::new, BLOCK.get()).build(null));
    public static final SimpleChannel NET = NetworkRegistry.newSimpleChannel(new ResourceLocation(ID, "net"), () -> "1", v -> true, v -> true);
    public static RegistryObject<Item> MOVER;
    /** как повернуть следующую вещь: шаги по 5°, высота в 1/16, точное место */
    public record Turn(int yaw, int oy, boolean fine) {}

    public StalDecor() {
        try (var r = new InputStreamReader(Objects.requireNonNull(StalDecor.class.getResourceAsStream("/assets/staldecor/decor.json")), StandardCharsets.UTF_8)) { for (JsonElement e : JsonParser.parseReader(r).getAsJsonArray()) { JsonObject o = e.getAsJsonObject(); Thing t = new Thing(o.get("id").getAsString(), o.get("ru").getAsString(), o.get("cat").getAsString(), o.has("light") ? o.get("light").getAsInt() : 0, o.has("soft")); ALL.put(t.id, t); } } catch (Exception e) { throw new RuntimeException(e); }
        Map<String, List<String>> cat = new LinkedHashMap<>(); for (Thing t : ALL.values()) { ITEMS.put(t.id, I.register(t.id, () -> new DecorItem(t))); cat.computeIfAbsent(t.cat, k -> new ArrayList<>()).add(t.id); } int n = 0;
        for (var c : cat.entrySet()) { String icon = c.getValue().get(0); T.register("tab" + n++, () -> CreativeModeTab.builder().title(Component.literal("Декорации: " + c.getKey())).icon(() -> new ItemStack(ITEMS.get(icon).get())).displayItems((p, o) -> { o.accept(MOVER.get()); c.getValue().forEach(i -> o.accept(ITEMS.get(i).get())); }).build()); }
        MOVER = I.register("mover", Mover::new); List<RegistryObject<Item>> tl = new ArrayList<>(); try (var r = new InputStreamReader(Objects.requireNonNull(StalDecor.class.getResourceAsStream("/assets/staldecor/tiles.json")), StandardCharsets.UTF_8)) { for (JsonElement e : JsonParser.parseReader(r).getAsJsonArray()) { JsonObject o = e.getAsJsonObject(); String i = o.get("id").getAsString(), ru = o.get("ru").getAsString(), k = o.get("kind").getAsString(), s = o.get("snd").getAsString(); var b = B.register(i, () -> Tiles.make(k, s)); tl.add(I.register(i, () -> new BlockItem(b.get(), new Item.Properties()) { @Override public Component getName(ItemStack q) { return Component.literal(ru); } })); } } catch (Exception e) { throw new RuntimeException(e); }
        T.register("tiles", () -> CreativeModeTab.builder().title(Component.literal("Декорации: Блоки")).icon(() -> new ItemStack(tl.get(0).get())).displayItems((p, o) -> { o.accept(MOVER.get()); tl.forEach(i -> o.accept(i.get())); }).build());
        var bus = FMLJavaModLoadingContext.get().getModEventBus(); B.register(bus); I.register(bus); E.register(bus); T.register(bus);
        NET.registerMessage(0, Turn.class, (m, b) -> b.writeByte(m.yaw).writeByte(m.oy).writeBoolean(m.fine), b -> new Turn(b.readUnsignedByte(), b.readByte(), b.readBoolean()), (m, c) -> { var x = c.get(); x.enqueueWork(() -> { ServerPlayer p = x.getSender(); if (p != null) TURN.put(p.getUUID(), new int[]{m.yaw % 72, Math.max(-15, Math.min(15, m.oy)), m.fine ? 1 : 0}); }); x.setPacketHandled(true); });
        NET.registerMessage(1, Fine.Put.class, Fine.Put::write, Fine.Put::read, (m, c) -> { var x = c.get(); x.enqueueWork(() -> { if (x.getSender() != null) m.run(x.getSender()); }); x.setPacketHandled(true); });
        NET.registerMessage(2, Fine.Take.class, Fine.Take::write, Fine.Take::read, (m, c) -> { var x = c.get(); x.enqueueWork(() -> { if (x.getSender() != null) m.run(x.getSender()); }); x.setPacketHandled(true); }); Fine.GRABS.add(DecorItem::take);
        MinecraftForge.EVENT_BUS.addListener(StalDecor::commands); DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> ru.tvink.staldecor.client.DecorClient::init);
    }
    private static void commands(RegisterCommandsEvent e) {
        var id = Commands.argument("id", StringArgumentType.word()).suggests((c, b) -> SharedSuggestionProvider.suggest(ALL.keySet(), b));
        e.getDispatcher().register(Commands.literal("decor").requires(s -> s.hasPermission(2))
            .then(Commands.literal("place").then(id.then(Commands.argument("pos", BlockPosArgument.blockPos()).executes(c -> place(c, 0)).then(Commands.argument("yaw", IntegerArgumentType.integer(0, 359)).executes(c -> place(c, IntegerArgumentType.getInteger(c, "yaw")))))))
            .then(Commands.literal("clear").then(Commands.argument("radius", IntegerArgumentType.integer(1, 128)).executes(c -> { int r = IntegerArgumentType.getInteger(c, "radius"), n = 0; var l = c.getSource().getLevel(); BlockPos o = BlockPos.containing(c.getSource().getPosition()); for (DecorBE d : near(l, o, r)) { l.removeBlock(d.getBlockPos(), false); n++; } int k = n; c.getSource().sendSuccess(() -> Component.literal("Убрано вещей: " + k), true); return n; }))));
    }
    /** главные клетки вещей рядом */
    static List<DecorBE> near(net.minecraft.server.level.ServerLevel l, BlockPos o, int r) { List<DecorBE> out = new ArrayList<>(); for (int x = o.getX() - r >> 4; x <= o.getX() + r >> 4; x++) for (int z = o.getZ() - r >> 4; z <= o.getZ() + r >> 4; z++) for (var b : l.getChunk(x, z).getBlockEntities().values()) if (b instanceof DecorBE d && d.isMain() && d.getBlockPos().closerThan(o, r)) out.add(d); return out; }
    private static int place(com.mojang.brigadier.context.CommandContext<net.minecraft.commands.CommandSourceStack> c, int yaw) { String i = StringArgumentType.getString(c, "id"); if (!ALL.containsKey(i)) { c.getSource().sendFailure(Component.literal("Нет такой вещи: " + i)); return 0; } return DecorBlock.place(c.getSource().getLevel(), BlockPosArgument.getBlockPos(c, "pos"), new Geo.Key(i, yaw / 5, 0, 0, 0)) ? 1 : 0; }
}
