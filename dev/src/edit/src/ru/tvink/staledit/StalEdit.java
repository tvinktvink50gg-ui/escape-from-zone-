package ru.tvink.staledit;

import com.mojang.logging.LogUtils;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.ai.attributes.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.common.*;
import net.minecraftforge.event.*;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.*;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.registries.*;
import org.slf4j.Logger;

/** Редактор карты: полёт сквозь стены, дома переносятся целиком, земля, стройка и ключи — из одного места */
@Mod(StalEdit.ID)
public final class StalEdit {
    public static final String ID = "staledit"; public static final Logger LOG = LogUtils.getLogger();
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, ID);
    public static final RegistryObject<Item> HOUSE = ITEMS.register("house", Tool::new), LAND = ITEMS.register("land", Tool::new);
    static final class Tool extends Item { Tool() { super(new Properties().stacksTo(1)); } @Override public boolean canAttackBlock(net.minecraft.world.level.block.state.BlockState s, net.minecraft.world.level.Level l, BlockPos b, Player p) { return false; } }
    static final Map<UUID, Session> ON = new HashMap<>(); static final UUID REACH = UUID.fromString("6f3b2f5e-51a4-4a39-9d0c-3d1d5b7a9e10");
    /** клиент: этот игрок сейчас в редакторе */ public static boolean self;

    public StalEdit() { IEventBus b = FMLJavaModLoadingContext.get().getModEventBus(); ITEMS.register(b); Net.init(); MinecraftForge.EVENT_BUS.register(this); b.addListener((net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent e) -> Deco.hook()); if (FMLEnvironment.dist.isClient()) ru.tvink.staledit.client.ClientInit.init(b); }
    /** сквозь стены: спрашивает PlayerMixin */
    public static boolean ghost(Player p) { return p.level().isClientSide ? self && p.isLocalPlayer() : ON.containsKey(p.getUUID()); }

    // ------------------------------------------------------------------ кто вошёл и что у него было
    static final class Book extends SavedData {
        final Map<UUID, CompoundTag> was = new HashMap<>(); final ListTag log = new ListTag();
        static Book get(MinecraftServer s) { return s.overworld().getDataStorage().computeIfAbsent(Book::read, Book::new, "staledit"); }
        static Book read(CompoundTag t) { Book b = new Book(); for (Tag q : t.getList("p", 10)) b.was.put(((CompoundTag) q).getUUID("u"), (CompoundTag) q); b.log.addAll(t.getList("log", 10)); return b; }
        @Override public CompoundTag save(CompoundTag t) { ListTag l = new ListTag(); l.addAll(was.values()); t.put("p", l); t.put("log", log); return t; }
        /** что и где правили — чтобы новая версия карты не затёрла правки вслепую */
        void note(String what, BlockPos a, BlockPos b) { CompoundTag c = new CompoundTag(); c.putLong("t", System.currentTimeMillis()); c.putString("n", what); c.putIntArray("b", new int[]{a.getX(), a.getY(), a.getZ(), b.getX(), b.getY(), b.getZ()}); log.add(c); while (log.size() > 4000) log.remove(0); setDirty(); }
    }
    static final String[] TOOLS = {ID + ":house", ID + ":land", "staldecor:mover", "stalloot:locks", "stalloot:placer", "stalraid:tablet"};
    static ItemStack tool(String id) { Item i = BuiltInRegistries.ITEM.get(new ResourceLocation(id)); return i == Items.AIR ? ItemStack.EMPTY : new ItemStack(i); }

    static boolean may(ServerPlayer p) { return p.hasPermissions(2) || p.server.isSingleplayerOwner(p.getGameProfile()); }
    static void enter(ServerPlayer p) {
        if (ON.containsKey(p.getUUID())) return; if (!may(p)) { say(p, "§cРедактор — только для админа"); return; } if (!p.hasPermissions(2)) { say(p, "§cВ этом мире выключены команды: Esc → Открыть для сети → Команды: вкл."); return; } if (Raid.raid(p.level())) { say(p, "§cЭто копия карты для рейда. Правь в основном мире"); return; }
        CompoundTag t = new CompoundTag(); t.putUUID("u", p.getUUID()); t.putInt("gm", p.gameMode.getGameModeForPlayer().getId()); t.putInt("sel", p.getInventory().selected); t.putDouble("x", p.getX()); t.putDouble("y", p.getY()); t.putDouble("z", p.getZ()); t.putFloat("a", p.getYRot()); t.putFloat("b", p.getXRot()); t.putString("d", p.level().dimension().location().toString()); ListTag l = new ListTag(); for (int i = 0; i < 9; i++) l.add(p.getInventory().items.get(i).save(new CompoundTag())); t.put("i", l);
        Book.get(p.server).was.put(p.getUUID(), t); Book.get(p.server).setDirty(); ON.put(p.getUUID(), new Session()); p.setGameMode(GameType.CREATIVE); for (int i = 0; i < 9; i++) p.getInventory().items.set(i, i < TOOLS.length ? tool(TOOLS[i]) : ItemStack.EMPTY);
        reach(p, true); p.getAbilities().flying = true; p.onUpdateAbilities(); p.inventoryMenu.broadcastChanges(); CompoundTag n = new CompoundTag(); n.putBoolean("on", true); Net.to(p, "mode", n); LOG.info("[редактор] {} вошёл", p.getGameProfile().getName());
    }
    static void reach(ServerPlayer p, boolean on) { for (Attribute a : new Attribute[]{ForgeMod.BLOCK_REACH.get(), ForgeMod.ENTITY_REACH.get()}) { AttributeInstance i = p.getAttribute(a); if (i == null) continue; i.removeModifier(REACH); if (on) i.addTransientModifier(new AttributeModifier(REACH, "staledit", 90, AttributeModifier.Operation.ADDITION)); } }
    static void exit(ServerPlayer p, boolean back) {
        Session s = ON.remove(p.getUUID()); Book b = Book.get(p.server); CompoundTag t = b.was.remove(p.getUUID()); b.setDirty(); if (s != null && s.stroke != null) Rec.push(s, s.stroke); if (t == null) return; reach(p, false); ListTag l = t.getList("i", 10); for (int i = 0; i < 9 && i < l.size(); i++) p.getInventory().items.set(i, ItemStack.of(l.getCompound(i)));
        GameType g = GameType.byId(t.getInt("gm")); p.fallDistance = 0; ServerLevel w = p.server.getLevel(net.minecraft.resources.ResourceKey.create(net.minecraft.core.registries.Registries.DIMENSION, new ResourceLocation(t.getString("d")))); if (w == null) w = p.server.overworld();
        if (back) p.teleportTo(w, t.getDouble("x"), t.getDouble("y"), t.getDouble("z"), t.getFloat("a"), t.getFloat("b")); else { double y = stand(p.serverLevel(), p); p.teleportTo(p.serverLevel(), p.getX(), y, p.getZ(), p.getYRot(), p.getXRot()); }
        p.setGameMode(g); if (g == GameType.CREATIVE) { p.getAbilities().flying = false; p.onUpdateAbilities(); } p.setDeltaMovement(0, 0, 0); p.inventoryMenu.broadcastFullState(); CompoundTag n = new CompoundTag(); n.putInt("sel", t.getInt("sel")); Net.to(p, "mode", n);
    }
    /** твёрдый пол под ногами: сперва вниз, из стены — вверх */
    static double stand(ServerLevel w, ServerPlayer p) {
        BlockPos.MutableBlockPos q = p.blockPosition().mutable(); int y = q.getY(); boolean free = free(w, q); if (free) { for (; y > w.getMinBuildHeight(); y--) if (!free(w, q.setY(y - 1))) return y; return w.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, q.getX(), q.getZ()); }
        for (; y < w.getMaxBuildHeight(); y++) if (free(w, q.setY(y)) && free(w, q.setY(y + 1)) && !free(w, q.setY(y - 1))) return y; return p.getY();
    }
    private static boolean free(ServerLevel w, BlockPos p) { return w.getBlockState(p).getCollisionShape(w, p).isEmpty(); }
    static void say(ServerPlayer p, String s) { if (!s.isEmpty()) p.displayClientMessage(Component.literal(s), true); }

    @SubscribeEvent public void out(PlayerEvent.PlayerLoggedOutEvent e) { if (e.getEntity() instanceof ServerPlayer p && ON.containsKey(p.getUUID())) exit(p, true); }
    @SubscribeEvent public void in(PlayerEvent.PlayerLoggedInEvent e) { if (e.getEntity() instanceof ServerPlayer p && Book.get(p.server).was.containsKey(p.getUUID())) exit(p, true); }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public void die(LivingDeathEvent e) { if (e.getEntity() instanceof ServerPlayer p && ON.containsKey(p.getUUID())) { e.setCanceled(true); p.setHealth(p.getMaxHealth()); } }
    @SubscribeEvent public void mode(PlayerEvent.PlayerChangeGameModeEvent e) { if (e.getEntity() instanceof ServerPlayer p && ON.containsKey(p.getUUID()) && e.getNewGameMode() != GameType.CREATIVE) { e.setCanceled(true); say(p, "§eСначала выйди из редактора: F6"); } }
    @SubscribeEvent public void dim(PlayerEvent.PlayerChangedDimensionEvent e) { if (e.getEntity() instanceof ServerPlayer p && ON.containsKey(p.getUUID())) { Session s = ON.get(p.getUUID()); s.sel = null; s.hold = null; Act.sel(p, s); if (Raid.raid(p.level())) exit(p, false); } }
    @SubscribeEvent public void tick(TickEvent.ServerTickEvent e) { if (e.phase == TickEvent.Phase.END) { Rec.cur = null; for (var x : ON.entrySet()) { ServerPlayer p = e.getServer().getPlayerList().getPlayer(x.getKey()); if (p != null && !p.getAbilities().flying) { p.getAbilities().flying = true; p.onUpdateAbilities(); } } } }
    @SubscribeEvent public void stop(net.minecraftforge.event.server.ServerStoppedEvent e) { ON.clear(); Rec.cur = null; }
    @SubscribeEvent public void cmd(RegisterCommandsEvent e) { e.getDispatcher().register(net.minecraft.commands.Commands.literal("editor").requires(c -> c.hasPermission(2)).executes(c -> { ServerPlayer p = c.getSource().getPlayerOrException(); if (ON.containsKey(p.getUUID())) exit(p, false); else enter(p); return 1; })); }
}
