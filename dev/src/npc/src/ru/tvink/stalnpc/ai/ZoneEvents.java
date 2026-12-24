package ru.tvink.stalnpc.ai;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingChangeTargetEvent;
import net.minecraftforge.event.entity.player.ItemTooltipEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionResult;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

/**
 * Команды зон патруля (/stalnpc zone …), показ зоны частицами и «поводок» при выборе цели:
 * НПС не берёт в цель того, кто дальше границы своей территории + AiConfig.engage (если тот сам не стреляет в него).
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class ZoneEvents {
    private ZoneEvents() {}

    // ============================================================================================ поводок
    /** пушки, которой в сборке нет, у НПС быть не должно */
    @SubscribeEvent
    public static void armed(net.minecraftforge.event.entity.living.LivingEquipmentChangeEvent e) { if (e.getEntity() instanceof NpcEntity n && !n.level().isClientSide && e.getSlot().getType() == net.minecraft.world.entity.EquipmentSlot.Type.HAND) ZoneGuns.check(n); }

    @SubscribeEvent
    public static void target(LivingChangeTargetEvent e) {
        if (!(e.getEntity() instanceof NpcEntity n) || n.level().isClientSide) return;
        LivingEntity t = e.getNewTarget();
        if (t == null) return;
        AiConfig.ensure();
        if (n.getLastHurtByMob() == t && n.tickCount - n.getLastHurtByMobTimestamp() < 200) return; // в нас стреляют — отвечать
        Zone z = Sense.zone(n);
        if (z != null && z.distXZ(t.position()) > z.limit() + AiConfig.engage) e.setCanceled(true);
    }

    // ============================================================================================ Настройщик НПС
    // ПКМ (в воздух или по земле) — меню «Зоны патруля»; Shift+ПКМ по блоку — точка маршрута выбранного отряда.
    @SubscribeEvent
    public static void useItem(PlayerInteractEvent.RightClickItem e) {
        if (!ZoneNet.isTool(e.getItemStack())) return;
        e.setCanceled(true); e.setCancellationResult(InteractionResult.SUCCESS);
        if (e.getEntity() instanceof ServerPlayer p) openMenu(p, "");
    }

    @SubscribeEvent
    public static void useBlock(PlayerInteractEvent.RightClickBlock e) {
        if (!ZoneNet.isTool(e.getItemStack())) return;
        e.setCanceled(true); e.setCancellationResult(InteractionResult.SUCCESS);
        if (!(e.getEntity() instanceof ServerPlayer p)) return;
        if (!p.isShiftKeyDown()) { openMenu(p, ""); return; }
        if (!ru.tvink.stalnpc.NpcAccess.canEdit(p)) { p.displayClientMessage(Component.literal("§cЗоны патруля правят только в творческом режиме или операторы"), true); return; }
        String sq = ZoneNet.selected(p);
        if (sq.isEmpty()) { openMenu(p, "§eСначала выберите отряд слева — потом Shift+ПКМ по земле ставит его точки маршрута"); return; }
        BlockPos at = e.getFace() == Direction.UP || e.getFace() == null ? e.getPos().above() : e.getPos().relative(e.getFace());
        BlockPos g = CoverFinder.groundAny(p.serverLevel(), at.getX(), at.getY(), at.getZ());
        p.displayClientMessage(Component.literal(ZoneOps.point(p.serverLevel(), sq, g != null ? g : at)), true);
    }

    private static void openMenu(ServerPlayer p, String status) {
        if (!ru.tvink.stalnpc.NpcAccess.canEdit(p)) { p.displayClientMessage(Component.literal("§cЗоны патруля правят только в творческом режиме или операторы"), true); return; }
        ZoneNet.sendList(p, true, status);
    }

    @SubscribeEvent
    public static void tooltip(ItemTooltipEvent e) {
        if (!ZoneNet.isTool(e.getItemStack())) return;
        e.getToolTip().add(Component.literal("§7ПКМ в воздух/по земле — §fзоны патруля отрядов"));
        e.getToolTip().add(Component.literal("§7Shift+ПКМ по земле — §fточка маршрута выбранного отряда"));
        String sq = e.getItemStack().getTag() == null ? "" : e.getItemStack().getTag().getString(ZoneNet.SEL);
        if (!sq.isEmpty()) e.getToolTip().add(Component.literal("§7Отряд: §a" + sq));
    }

    // ============================================================================================ команды
    private static final SuggestionProvider<CommandSourceStack> SQUADS = (c, b) -> {
        TreeSet<String> s = new TreeSet<>(ZoneData.get(c.getSource().getServer()).squads.keySet());
        for (NpcEntity n : c.getSource().getLevel().getEntitiesOfClass(NpcEntity.class, new AABB(BlockPos.containing(c.getSource().getPosition())).inflate(96)))
            if (n.getSquad() != null && !n.getSquad().isEmpty()) s.add(n.getSquad());
        return SharedSuggestionProvider.suggest(s, b);
    };

    @SubscribeEvent
    public static void commands(RegisterCommandsEvent e) {
        CommandDispatcher<CommandSourceStack> d = e.getDispatcher();
        d.register(Commands.literal("stalnpc").requires(s -> s.hasPermission(2)).then(TestBench.command()));
        d.register(Commands.literal("stalnpc").requires(s -> s.hasPermission(2)).then(Commands.literal("rank").executes(c -> rank(c, null))
                .then(Commands.argument("type", StringArgumentType.greedyString()).suggests((c, b) -> net.minecraft.commands.SharedSuggestionProvider.suggest(java.util.Arrays.stream(Rank.values()).map(r -> r.title), b))
                        .executes(c -> rank(c, StringArgumentType.getString(c, "type"))))));
        d.register(Commands.literal("stalnpc").requires(s -> s.hasPermission(2)).then(   // тот же допуск, что у корня в NpcCommands
                Commands.literal("zone").requires(s -> s.hasPermission(2))
                .then(Commands.literal("set").then(Commands.argument("radius", IntegerArgumentType.integer(4, 256))
                        .then(Commands.argument("squad", StringArgumentType.greedyString()).suggests(SQUADS).executes(ZoneEvents::set))))
                .then(Commands.literal("radius").then(Commands.argument("radius", IntegerArgumentType.integer(4, 256))
                        .then(Commands.argument("squad", StringArgumentType.greedyString()).suggests(SQUADS).executes(ZoneEvents::radius))))
                .then(Commands.literal("point").then(Commands.argument("squad", StringArgumentType.greedyString()).suggests(SQUADS).executes(ZoneEvents::point)))
                .then(Commands.literal("undo").then(Commands.argument("squad", StringArgumentType.greedyString()).suggests(SQUADS).executes(ZoneEvents::undo)))
                .then(Commands.literal("camp").then(Commands.argument("squad", StringArgumentType.greedyString()).suggests(SQUADS)
                        .executes(c -> { ok(c, ZoneOps.camp(c.getSource().getLevel(), sq(c), here(c), false)); return 1; })))
                .then(Commands.literal("clear").then(Commands.argument("squad", StringArgumentType.greedyString()).suggests(SQUADS).executes(ZoneEvents::clear)))
                .then(Commands.literal("show").then(Commands.argument("squad", StringArgumentType.greedyString()).suggests(SQUADS).executes(ZoneEvents::show)))
                .then(Commands.literal("list").executes(ZoneEvents::list))
                .then(Commands.literal("persona").executes(c -> persona(c, null))
                        .then(Commands.argument("type", StringArgumentType.greedyString())
                                .suggests((c, b) -> SharedSuggestionProvider.suggest(java.util.Arrays.stream(Persona.values()).filter(p -> p != Persona.NEUTRAL).map(p -> p.title), b))
                                .executes(c -> persona(c, StringArgumentType.getString(c, "type")))))
                .then(Commands.literal("home").executes(c -> home(c, 6))
                        .then(Commands.argument("radius", IntegerArgumentType.integer(1, 64)).executes(c -> home(c, IntegerArgumentType.getInteger(c, "radius")))))));
    }

    private static String dim(CommandContext<CommandSourceStack> c) { return c.getSource().getLevel().dimension().location().toString(); }
    private static BlockPos here(CommandContext<CommandSourceStack> c) { return BlockPos.containing(c.getSource().getPosition()); }
    private static void ok(CommandContext<CommandSourceStack> c, String m) { c.getSource().sendSuccess(() -> Component.literal(m), false); }
    private static String sq(CommandContext<CommandSourceStack> c) { return StringArgumentType.getString(c, "squad").trim(); }
    private static int members(CommandContext<CommandSourceStack> c, String squad, Zone z) {
        return ZoneData.members(c.getSource().getLevel(), squad, Vec3.atCenterOf(z.center), z.radius + 64).size();
    }

    private static int set(CommandContext<CommandSourceStack> c) {
        ZoneData d = ZoneData.get(c.getSource().getServer());
        String s = sq(c); int r = IntegerArgumentType.getInteger(c, "radius");
        Zone old = d.squads.get(s);
        Zone z = new Zone(dim(c), here(c), r, false);
        if (old != null && old.dim.equals(z.dim)) z.points.addAll(old.points);
        d.squads.put(s, z); d.setDirty();
        ok(c, "§aЗона отряда «" + s + "»: центр " + z.center.toShortString() + ", радиус " + r + ", точек маршрута " + z.points.size()
                + ". Рядом НПС этого отряда: " + members(c, s, z) + ".");
        startShow(c, z);
        return 1;
    }

    private static int radius(CommandContext<CommandSourceStack> c) {
        ZoneData d = ZoneData.get(c.getSource().getServer());
        Zone z = d.squads.get(sq(c));
        if (z == null) { c.getSource().sendFailure(Component.literal("У отряда «" + sq(c) + "» нет зоны: /stalnpc zone set <радиус> <отряд>")); return 0; }
        z.radius = IntegerArgumentType.getInteger(c, "radius"); d.setDirty();
        ok(c, "§aРадиус зоны «" + sq(c) + "» = " + z.radius); startShow(c, z);
        return 1;
    }

    private static int point(CommandContext<CommandSourceStack> c) {
        ZoneData d = ZoneData.get(c.getSource().getServer());
        String s = sq(c); BlockPos p = here(c);
        Zone z = d.squads.get(s);
        if (z == null || !z.dim.equals(dim(c))) { z = new Zone(dim(c), p, 16, false); d.squads.put(s, z); }
        z.points.add(p);
        String grow = "";
        if (z.points.size() > 1) {                                   // центр — середина маршрута, радиус — чтобы влезли все точки
            long x = 0, y = 0, zz = 0;
            for (BlockPos q : z.points) { x += q.getX(); y += q.getY(); zz += q.getZ(); }
            int n = z.points.size();
            z.center = new BlockPos((int) (x / n), (int) (y / n), (int) (zz / n));
            double need = 0;
            for (BlockPos q : z.points) need = Math.max(need, z.distXZ(q));
            if (need + 6 > z.radius) { z.radius = (int) Math.ceil(need + 6); grow = ", радиус увеличен до " + z.radius; }
        }
        d.setDirty();
        ok(c, "§aТочка маршрута №" + z.points.size() + " отряда «" + s + "»: " + p.toShortString() + grow);
        startShow(c, z);
        return 1;
    }

    private static int undo(CommandContext<CommandSourceStack> c) {
        ZoneData d = ZoneData.get(c.getSource().getServer());
        Zone z = d.squads.get(sq(c));
        if (z == null || z.points.isEmpty()) { c.getSource().sendFailure(Component.literal("Точек маршрута у «" + sq(c) + "» нет")); return 0; }
        z.points.remove(z.points.size() - 1); d.setDirty();
        ok(c, "§eУбрана последняя точка, осталось " + z.points.size());
        startShow(c, z);
        return 1;
    }

    private static int clear(CommandContext<CommandSourceStack> c) {
        ZoneData d = ZoneData.get(c.getSource().getServer());
        if (d.squads.remove(sq(c)) == null) { c.getSource().sendFailure(Component.literal("У отряда «" + sq(c) + "» нет зоны")); return 0; }
        d.setDirty();
        ok(c, "§eЗона отряда «" + sq(c) + "» удалена — отряд держится дома командира (радиус " + Math.round(AiConfig.leash) + ")");
        return 1;
    }

    private static int show(CommandContext<CommandSourceStack> c) {
        Zone z = ZoneData.get(c.getSource().getServer()).squads.get(sq(c));
        if (z == null) { c.getSource().sendFailure(Component.literal("У отряда «" + sq(c) + "» нет зоны")); return 0; }
        ok(c, "Зона «" + sq(c) + "»: центр " + z.center.toShortString() + ", радиус " + z.radius + ", точек " + z.points.size() + ", НПС рядом " + members(c, sq(c), z));
        startShow(c, z);
        return 1;
    }

    private static int list(CommandContext<CommandSourceStack> c) {
        Map<String, Zone> m = ZoneData.get(c.getSource().getServer()).squads;
        if (m.isEmpty()) { ok(c, "Зон патруля нет. Создать: /stalnpc zone set <радиус> <отряд>"); return 0; }
        for (var e : m.entrySet()) {
            Zone z = e.getValue();
            ok(c, "• «" + e.getKey() + "» " + z.dim.replace("minecraft:", "") + " " + z.center.toShortString() + " r=" + z.radius + " точек=" + z.points.size());
        }
        return m.size();
    }

    /** НПС, на которого смотрит игрок (до 16 блоков) */
    private static NpcEntity looked(CommandContext<CommandSourceStack> c) {
        if (!(c.getSource().getEntity() instanceof ServerPlayer p)) return null;
        Vec3 eye = p.getEyePosition(), end = eye.add(p.getViewVector(1f).scale(16));
        var hit = net.minecraft.world.entity.projectile.ProjectileUtil.getEntityHitResult(p.level(), p, eye, end,
                p.getBoundingBox().expandTowards(p.getViewVector(1f).scale(16)).inflate(1), e -> e instanceof NpcEntity);
        return hit != null && hit.getEntity() instanceof NpcEntity n ? n : null;
    }

    private static int persona(CommandContext<CommandSourceStack> c, String type) {
        NpcEntity n = looked(c);
        if (n == null) { c.getSource().sendFailure(Component.literal("Посмотрите на НПС (до 16 блоков)")); return 0; }
        if (type == null) { ok(c, n.getName().getString() + ": характер — §e" + Persona.of(n).title); return 1; }
        Persona p = Persona.byTitle(type);
        if (p == null) { c.getSource().sendFailure(Component.literal("Нет такого характера: " + type)); return 0; }
        Persona.set(n, p);
        Brain b = Brain.of(n); if (b != null) b.bb.persona = p;
        ok(c, "§a" + n.getName().getString() + " теперь — " + p.title);
        return 1;
    }

    private static int rank(CommandContext<CommandSourceStack> c, String type) {
        NpcEntity n = looked(c);
        if (n == null) { c.getSource().sendFailure(Component.literal("Посмотрите на НПС (до 16 блоков)")); return 0; }
        if (type == null) { ok(c, n.getName().getString() + ": выучка — §e" + Rank.of(n).title + "§r, характер — §e" + Persona.of(n).title); return 1; }
        Rank r = Rank.byTitle(type);
        if (r == null) { c.getSource().sendFailure(Component.literal("Нет такой выучки: " + type)); return 0; }
        Rank.set(n, r);
        Brain b = Brain.of(n); if (b != null) b.bb.rank = r;
        ok(c, "§a" + n.getName().getString() + " теперь — " + r.title);
        return 1;
    }

    private static int home(CommandContext<CommandSourceStack> c, int r) {
        int n = 0;
        for (NpcEntity e : c.getSource().getLevel().getEntitiesOfClass(NpcEntity.class, new AABB(BlockPos.containing(c.getSource().getPosition())).inflate(r))) {
            ZoneData.setHome(e, e.blockPosition()); n++;
        }
        ok(c, "§aДом (центр поводка, радиус " + Math.round(AiConfig.leash) + ") запомнен на текущем месте у " + n + " НПС");
        return n;
    }

    // ============================================================================================ показ частицами
    private static final class Show { ServerPlayer p; Zone z; int left; }
    private static final List<Show> SHOWS = new ArrayList<>();

    private static void startShow(CommandContext<CommandSourceStack> c, Zone z) {
        if (!(c.getSource().getEntity() instanceof ServerPlayer p)) return;
        SHOWS.removeIf(s -> s.p == p);
        Show s = new Show(); s.p = p; s.z = z; s.left = 300; SHOWS.add(s);
    }

    @SubscribeEvent
    public static void tick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        if (e.getServer().getTickCount() % 10 == 0) for (ServerPlayer p : e.getServer().getPlayerList().getPlayers()) held(p);
        if (e.getServer().getTickCount() % 100 == 0) { AiConfig.ensure(); if (AiConfig.debug) debug(e.getServer()); }
        if (SHOWS.isEmpty()) return;
        for (Iterator<Show> it = SHOWS.iterator(); it.hasNext(); ) {
            Show s = it.next();
            s.left -= 1;
            if (s.left <= 0 || s.p.isRemoved() || !s.z.sameDim(s.p.level())) { it.remove(); continue; }
            if (s.left % 10 != 0) continue;
            ServerLevel lv = s.p.serverLevel();
            Zone z = s.z;
            int n = Math.max(16, (int) (z.radius * Math.PI));                 // точка каждые ~2 блока
            for (int i = 0; i < n; i++) {
                double a = i * Math.PI * 2 / n;
                dot(lv, s.p, ParticleTypes.HAPPY_VILLAGER, z.center.getX() + 0.5 + Math.cos(a) * z.radius, z.center.getY(), z.center.getZ() + 0.5 + Math.sin(a) * z.radius);
            }
            dot(lv, s.p, ParticleTypes.FLAME, z.center.getX() + 0.5, z.center.getY(), z.center.getZ() + 0.5);
            for (int i = 0; i < z.points.size(); i++) {                      // маршрут: столбики на точках и пунктир между ними
                BlockPos a = z.points.get(i), b = z.points.get((i + 1) % z.points.size());
                for (int k = 0; k < 4; k++) lv.sendParticles(s.p, ParticleTypes.END_ROD, true, a.getX() + 0.5, a.getY() + 0.3 + k * 0.6, a.getZ() + 0.5, 1, 0, 0, 0, 0);
                if (z.points.size() < 2) break;
                Vec3 va = Vec3.atBottomCenterOf(a), vb = Vec3.atBottomCenterOf(b);
                int m = (int) (va.distanceTo(vb) / 1.5);
                for (int k = 1; k < m; k++) {
                    Vec3 q = va.lerp(vb, k / (double) m);
                    lv.sendParticles(s.p, ParticleTypes.ELECTRIC_SPARK, true, q.x, q.y + 0.4, q.z, 1, 0, 0, 0, 0);
                }
            }
        }
    }

    /** Настройщик в руке — видны зоны поблизости; выбранная — целиком, с маршрутом и метками над её НПС */
    private static void held(ServerPlayer p) {
        if (ZoneNet.heldTool(p).isEmpty() || !ru.tvink.stalnpc.NpcAccess.canEdit(p)) return;
        ServerLevel lv = p.serverLevel();
        String sel = ZoneNet.selected(p);
        for (var en : ZoneData.get(p.server).squads.entrySet()) {
            Zone z = en.getValue();
            if (!z.sameDim(lv) || z.distXZ(p.position()) > z.radius + 96) continue;
            boolean mine = en.getKey().equals(sel);
            int n = Math.max(16, (int) (z.radius * Math.PI / (mine ? 1 : 2)));
            for (int i = 0; i < n; i++) {
                double a = i * Math.PI * 2 / n;
                dot(lv, p, mine ? ParticleTypes.HAPPY_VILLAGER : ParticleTypes.WAX_OFF, z.center.getX() + 0.5 + Math.cos(a) * z.radius, z.center.getY(), z.center.getZ() + 0.5 + Math.sin(a) * z.radius);
            }
            if (!mine) continue;
            dot(lv, p, ParticleTypes.FLAME, z.center.getX() + 0.5, z.center.getY(), z.center.getZ() + 0.5);
            route(lv, p, z);
            if (z.camp != null) for (int k = 0; k < 5; k++)
                lv.sendParticles(p, ParticleTypes.SOUL_FIRE_FLAME, true, z.camp.getX() + 0.5, z.camp.getY() + 0.2 + k * 0.5, z.camp.getZ() + 0.5, 1, 0, 0, 0, 0);
            for (NpcEntity m : ZoneData.members(lv, sel, Vec3.atCenterOf(z.center), z.radius + 64))
                lv.sendParticles(p, ParticleTypes.END_ROD, true, m.getX(), m.getY() + m.getBbHeight() + 0.5, m.getZ(), 1, 0, 0, 0, 0);
        }
    }

    /** debug=true в config/stalnpc-ai.properties: раз в 5 с — что делает каждый НПС возле игроков */
    private static void debug(net.minecraft.server.MinecraftServer srv) {
        java.util.Set<NpcEntity> seen = new java.util.HashSet<>();
        for (ServerPlayer p : srv.getPlayerList().getPlayers())
            for (NpcEntity n : p.serverLevel().getEntitiesOfClass(NpcEntity.class, p.getBoundingBox().inflate(96))) {
                if (!seen.add(n)) continue;
                StringBuilder g = new StringBuilder();
                try {
                    net.minecraft.world.entity.ai.goal.GoalSelector gs = net.minecraftforge.fml.util.ObfuscationReflectionHelper
                            .getPrivateValue(net.minecraft.world.entity.Mob.class, n, "f_21345_");
                    if (gs != null) {
                        gs.getRunningGoals().forEach(w -> g.append(w.getGoal().getClass().getSimpleName()).append(' '));
                        g.append("| всего: ");
                        gs.getAvailableGoals().forEach(w -> g.append(w.getPriority()).append(':').append(w.getGoal().getClass().getSimpleName()).append(' '));
                    }
                } catch (Exception ex) { g.append(ex); }
                LivingEntity t = n.getTarget();
                Log.info(String.format("[НПС] %s#" + n.getId() + " (%s) отряд='%s' стоит=%s noAi=%s цель=%s путь=%s скорость=%.2f цели: %s", n.getName().getString(), Persona.of(n).title, n.getSquad(),
                        ru.tvink.stalnpc.NpcAccess.stationary(n), n.isNoAi(), t == null ? "-" : t.getName().getString(),
                        n.getNavigation().isDone() ? "нет" : String.valueOf(n.getNavigation().getTargetPos()), n.getSpeed(), g));
            }
    }

    private static void route(ServerLevel lv, ServerPlayer p, Zone z) {
        for (int i = 0; i < z.points.size(); i++) {
            BlockPos a = z.points.get(i), b = z.points.get((i + 1) % z.points.size());
            for (int k = 0; k < 4; k++) lv.sendParticles(p, ParticleTypes.END_ROD, true, a.getX() + 0.5, a.getY() + 0.3 + k * 0.6, a.getZ() + 0.5, 1, 0, 0, 0, 0);
            if (z.points.size() < 2) break;
            Vec3 va = Vec3.atBottomCenterOf(a), vb = Vec3.atBottomCenterOf(b);
            int m = (int) (va.distanceTo(vb) / 1.5);
            for (int k = 1; k < m; k++) {
                Vec3 q = va.lerp(vb, k / (double) m);
                lv.sendParticles(p, ParticleTypes.ELECTRIC_SPARK, true, q.x, q.y + 0.4, q.z, 1, 0, 0, 0, 0);
            }
        }
    }

    private static void dot(ServerLevel lv, ServerPlayer p, ParticleOptions t, double x, int y, double z) {
        BlockPos g = CoverFinder.groundAny(lv, (int) Math.floor(x), y, (int) Math.floor(z));
        double yy = g != null ? g.getY() + 0.2 : y + 0.2;
        lv.sendParticles(p, t, true, x, yy, z, 1, 0, 0, 0, 0);
    }
}
