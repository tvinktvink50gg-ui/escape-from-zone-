package ru.tvink.stalraid;

import com.mojang.brigadier.arguments.*;
import com.mojang.logging.LogUtils;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.*;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.*;
import net.minecraftforge.event.entity.living.*;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.level.*;
import net.minecraftforge.event.server.*;
import net.minecraftforge.eventbus.api.*;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.*;
import org.slf4j.Logger;

@Mod(StalRaid.ID)
public class StalRaid {
    public static final String ID = "stalraid"; public static final Logger LOG = LogUtils.getLogger();
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, ID); static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, ID); static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, ID);
    public static final RegistryObject<Item> TABLET = ITEMS.register("tablet", Tablet::new);
    public static final RegistryObject<Block> BOARD = BLOCKS.register("board", Board::new); public static final RegistryObject<Item> BOARD_ITEM = ITEMS.register("board", () -> new BlockItem(BOARD.get(), new Item.Properties()));
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("tab", () -> CreativeModeTab.builder().title(Component.literal("Рейды Зоны")).icon(() -> new ItemStack(TABLET.get())).displayItems((p, o) -> { o.accept(TABLET.get()); o.accept(BOARD_ITEM.get()); }).build());

    public StalRaid() {
        IEventBus b = FMLJavaModLoadingContext.get().getModEventBus(); ITEMS.register(b); BLOCKS.register(b); TABS.register(b); Net.init(); Sfx.REG.register(b); Stats.init(); MinecraftForge.EVENT_BUS.register(this);
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalraid.client.ClientInit.init(b));
    }
    public static void say(Player p, String s) { p.displayClientMessage(Component.literal("§8[§6Рейд§8]§f " + s), false); }
    public static boolean editor(Player p) { return p.hasPermissions(2) && p.isCreative(); }

    // ------------------------------------------------------------------ события
    @SubscribeEvent public void start(ServerAboutToStartEvent e) { Raids.ALL.clear(); Raids.LOST.clear(); Party.OF.clear(); Party.INV.clear(); Worlds.sync(e.getServer()); }
    /** с базы пешком не уйти, если так выбрано в редакторе */
    @SubscribeEvent public void tick(TickEvent.ServerTickEvent e) { if (e.phase != TickEvent.Phase.END) return; var s = e.getServer(); Raids.tick(s); RaidData d; if (s.getTickCount() % 20 != 0 || !(d = RaidData.get(s)).locked || !d.hasBase || d.bx1 <= d.bx0) return;
        for (ServerPlayer p : s.getPlayerList().getPlayers()) if (p.level() == s.overworld() && p.isAlive() && !p.isCreative() && !p.isSpectator() && !d.inBase(p.getX(), p.getZ())) { Raids.toBase(p); say(p, "С базы уходят только в рейд: открой карту рейдов"); } }
    @SubscribeEvent public void login(PlayerEvent.PlayerLoggedInEvent e) {
        if (!(e.getEntity() instanceof ServerPlayer p)) return; RaidData d = RaidData.get(p.server); var n = p.getPersistentData(); if (!n.getBoolean("stalraid_seen")) { n.putBoolean("stalraid_seen", true); if (d.hasBase && !p.isCreative()) Raids.toBase(p, "new"); } Raids.login(p); if (editor(p)) Actions.sendEdit(p);
    }
    @SubscribeEvent public void logout(PlayerEvent.PlayerLoggedOutEvent e) { Party.quit(e.getEntity().getUUID()); }
    @SubscribeEvent public void clone(PlayerEvent.Clone e) { for (String k : new String[]{"stalraid_seen", "stalraid_dead"}) if (e.getOriginal().getPersistentData().contains(k)) e.getEntity().getPersistentData().putBoolean(k, true); if (e.getOriginal().getPersistentData().contains("stalraid_stat")) e.getEntity().getPersistentData().put("stalraid_stat", e.getOriginal().getPersistentData().getCompound("stalraid_stat")); }
    @SubscribeEvent public void respawn(PlayerEvent.PlayerRespawnEvent e) { if (e.getEntity() instanceof ServerPlayer p && !e.isEndConquered() && (p.getPersistentData().getBoolean("stalraid_dead") || p.getRespawnPosition() == null && RaidData.get(p.server).hasBase)) { p.getPersistentData().remove("stalraid_dead"); Raids.toBase(p, "dead"); } if (e.getEntity() instanceof ServerPlayer p && Raids.LAST.containsKey(p.getUUID())) { net.minecraft.nbt.CompoundTag n = new net.minecraft.nbt.CompoundTag(); n.put("stat", Raids.LAST.remove(p.getUUID())); Net.to(p, "stat", n); } }
    @SubscribeEvent(priority = EventPriority.LOW) public void death(LivingDeathEvent e) { if (e.getEntity() instanceof ServerPlayer p) Raids.died(p, e.getSource()); Stats.killed(e); }
    @SubscribeEvent(priority = EventPriority.LOWEST) public void damage(LivingDamageEvent e) { Stats.damage(e); }
    @SubscribeEvent(priority = EventPriority.HIGH) public void drops(LivingDropsEvent e) { Foes.drops(e); }
    /** база — мирная; в ПвЕ игроки не ранят друг друга; в ПвП не ранят своих */
    @SubscribeEvent(priority = EventPriority.HIGH) public void attack(LivingAttackEvent e) {
        if (!(e.getEntity() instanceof ServerPlayer p)) return; Level w = p.level(); if (w == p.server.overworld() && RaidData.get(p.server).inBase(p.getX(), p.getZ()) && !e.getSource().is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) { e.setCanceled(true); return; }
        if (!(e.getSource().getEntity() instanceof ServerPlayer o) || o == p) return; if (w.dimension() == Worlds.PVE) { e.setCanceled(true); return; } if (w.dimension() == Worlds.PVP) { Raids.Runner r = Raids.runner(p.getUUID()); if (r != null && r.squad.contains(o.getUUID())) e.setCanceled(true); }
    }
    /** в рейде и на базе мир не ломают (кроме творческого режима) */
    static boolean guard(Player p) { return p != null && !p.isCreative() && (Worlds.isRaid(p.level()) || p instanceof ServerPlayer s && s.level() == s.server.overworld() && RaidData.get(s.server).inBase(s.getX(), s.getZ())); }
    @SubscribeEvent public void broke(BlockEvent.BreakEvent e) { if (guard(e.getPlayer())) e.setCanceled(true); }
    @SubscribeEvent public void placed(BlockEvent.EntityPlaceEvent e) { if (e.getEntity() instanceof Player p && guard(p)) e.setCanceled(true); }
    @SubscribeEvent public void chunk(ChunkEvent.Load e) { if (e.getLevel() instanceof net.minecraft.server.level.ServerLevel w && Worlds.isRaid(w)) Worlds.touched(e.getChunk().getPos().x, e.getChunk().getPos().z); }
    @SubscribeEvent public void boom(ExplosionEvent.Detonate e) { if (Worlds.isRaid(e.getLevel())) e.getAffectedBlocks().clear(); }

    @SubscribeEvent public void commands(RegisterCommandsEvent e) {
        e.getDispatcher().register(Commands.literal("raid").executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); open(p); return 1; })
            .then(Commands.literal("map").executes(c -> { open(c.getSource().getPlayerOrException()); return 1; }))
            .then(Commands.literal("edit").requires(s -> s.hasPermission(2)).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); Actions.sendEdit(p); Net.to(p, "e_open", new net.minecraft.nbt.CompoundTag()); return 1; }))
            .then(Commands.literal("base").requires(s -> s.hasPermission(2)).executes(c -> { Raids.toBase(c.getSource().getPlayerOrException()); return 1; }))
            .then(Commands.literal("time").requires(s -> s.hasPermission(2)).then(Commands.argument("мин", IntegerArgumentType.integer(0, 180)).executes(c -> { Raids.Session s = Raids.of(c.getSource().getPlayerOrException().getUUID()); if (s == null) return 0; s.end = c.getSource().getServer().getTickCount() + IntegerArgumentType.getInteger(c, "мин") * 1200 + 20; s.warned = 99; return 1; })))
            .then(Commands.literal("spawn").requires(s -> s.hasPermission(2)).then(Commands.argument("what", com.mojang.brigadier.arguments.StringArgumentType.greedyString()).suggests((c, b) -> { for (String[] q : Foes.WHAT) b.suggest(q[0]); return b.buildFuture(); }).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); String q = com.mojang.brigadier.arguments.StringArgumentType.getString(c, "what"); if (Foes.title(q) == null) return 0; Raids.Session s = Raids.of(p.getUUID()); if (s == null) { s = new Raids.Session(); s.loc = new RaidData.Loc(); } net.minecraft.world.phys.Vec3 v = p.getLookAngle().multiply(1, 0, 1).normalize().scale(12).add(p.position()); Foes.spawn(p.serverLevel(), s, q, BlockPos.containing(v), Foes.count(q), 3, java.util.List.of()); return 1; })))
            .then(Commands.literal("go").requires(s -> s.hasPermission(2)).then(Commands.argument("ид", com.mojang.brigadier.arguments.StringArgumentType.word()).suggests((c, b) -> { RaidData.get(c.getSource().getServer()).locs.keySet().forEach(b::suggest); return b.buildFuture(); }).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); String no = Raids.enter(p.server, java.util.List.of(p), com.mojang.brigadier.arguments.StringArgumentType.getString(c, "ид"), false); if (no != null) say(p, "§c" + no); return no == null ? 1 : 0; })))
            .then(Commands.literal("blowout").requires(s -> s.hasPermission(2)).executes(c -> { Raids.Session s = Raids.of(c.getSource().getPlayerOrException().getUUID()); if (s == null) return 0; s.blowAt = c.getSource().getServer().getTickCount() + 1; s.blowT = -1; return 1; }))
            .then(Commands.literal("heli").requires(s -> s.hasPermission(2)).executes(c -> { Raids.Session s = Raids.of(c.getSource().getPlayerOrException().getUUID()); if (s == null) return 0; s.heliAt = c.getSource().getServer().getTickCount() + 1; return 1; }))
            .then(Commands.literal("foes").requires(s -> s.hasPermission(2)).executes(c -> { int n = Foes.auto(c.getSource().getServer()); c.getSource().sendSuccess(() -> Component.literal("Врагов расставлено точек: " + n), true); return n; }))
            .then(Commands.literal("setup").requires(s -> s.hasPermission(2)).executes(c -> { int n = Actions.setup(c.getSource().getServer()); c.getSource().sendSuccess(() -> Component.literal("Готово: заполнено локаций — " + n), true); return n; }))
            .then(Commands.literal("list").requires(s -> s.hasPermission(2)).executes(c -> { var srv = c.getSource().getServer(); for (RaidData.Loc l : RaidData.get(srv).locs.values()) { String t = l.name + " [" + l.id + "] высадок " + l.spawns.size() + ", выходов " + l.exits.size() + (l.problem() != null ? " — " + l.problem() : "") + (Worlds.ready(l) ? "" : " — карта скопируется при первом входе"); c.getSource().sendSuccess(() -> Component.literal(t), false); } return 1; })));
    }
    public static void open(ServerPlayer p) { Net.to(p, "map", Actions.lobby(p)); Net.to(p, "open", new net.minecraft.nbt.CompoundTag()); }

    // ------------------------------------------------------------------ предметы
    /** Планшет рейдов: в руке видно все точки, ПКМ по блоку — поставить, ПКМ в воздух — редактор */
    static class Tablet extends Item {
        Tablet() { super(new Properties().stacksTo(1)); }
        @Override public InteractionResult useOn(UseOnContext c) { if (c.getLevel().isClientSide && c.getPlayer() != null) DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalraid.client.Tool.use(c.getClickedPos(), c.getClickedFace(), c.getPlayer())); return InteractionResult.sidedSuccess(c.getLevel().isClientSide); }
        @Override public InteractionResultHolder<ItemStack> use(Level l, Player p, InteractionHand h) { if (l.isClientSide) DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ru.tvink.stalraid.client.Tool.open()); return InteractionResultHolder.sidedSuccess(p.getItemInHand(h), l.isClientSide); }
        @Override public boolean canAttackBlock(BlockState s, Level l, BlockPos b, Player p) { return false; }
        @Override public void appendHoverText(ItemStack s, Level l, java.util.List<Component> t, TooltipFlag f) { for (String q : new String[]{"ПКМ по блоку — поставить точку", "ПКМ в воздух — открыть редактор", "Shift + колесо — сменить инструмент", "ЛКМ — убрать точку, на которую смотришь"}) t.add(Component.literal(q).withStyle(ChatFormatting.GRAY)); }
    }
    /** Карта на стене: открывает выбор рейда */
    /** доска шире и выше блока (модель board/board.py); нажатие по всей доске ловит client/Boards */
    public static class Board extends HorizontalDirectionalBlock {
        static final VoxelShape N = Block.box(0, 1, 14, 16, 15, 16), S = Block.box(0, 1, 0, 16, 15, 2), W = Block.box(14, 1, 0, 16, 15, 16), E = Block.box(0, 1, 0, 2, 15, 16);
        Board() { super(Properties.copy(Blocks.OAK_PLANKS).noOcclusion().strength(2).lightLevel(q -> 11)); registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH)); }
        @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(FACING); }
        @Override public BlockState getStateForPlacement(BlockPlaceContext c) { Direction d = c.getClickedFace(); return defaultBlockState().setValue(FACING, d.getAxis().isHorizontal() ? d : c.getHorizontalDirection().getOpposite()); }
        @Override public VoxelShape getShape(BlockState s, BlockGetter g, BlockPos p, CollisionContext c) { return switch (s.getValue(FACING)) { case SOUTH -> S; case WEST -> W; case EAST -> E; default -> N; }; }
        @Override public InteractionResult use(BlockState s, Level l, BlockPos b, Player p, InteractionHand h, BlockHitResult r) { if (p instanceof ServerPlayer q) open(q); return InteractionResult.sidedSuccess(l.isClientSide); }
    }
}
