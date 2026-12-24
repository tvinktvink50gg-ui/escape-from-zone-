package ru.tvink.stalnpc.ai;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.ForgeRegistries;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;
import ru.tvink.stalnpc.NpcSettings;
import ru.tvink.stalnpc.Relations;
import ru.tvink.stalnpc.TaczBridge;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * Испытательный стенд ИИ (для разработчика): строит полигоны, выставляет отряды и пишет в журнал, что они делают.
 *
 *   /stalnpc test duel <пушкаА> <числоА> <пушкаБ> <числоБ> [сек]   — отряд против отряда на поле с укрытиями
 *   /stalnpc test breach <пушка> <число> [сек]                      — штурм дома: один засел внутри, остальные заходят
 *   /stalnpc test player <пушка> <число> [дист] [сек]               — враждебный отряд против игрока (игроку — стойкость)
 *   /stalnpc test arena <open|house|clear>                          — только построить
 *   /stalnpc test report | stop                                     — сводка / сводка и убрать испытуемых
 *
 * В журнал (logs/latest.log) идут строки [ТЕСТ]: «тупит» (знает про врага, но 2+ с стоит, не стреляет и ничего не делает),
 * застревания, огонь по своим, частые метания между действиями, итоговая таблица по каждому НПС.
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class TestBench {
    private TestBench() {}

    /** подписи над испытуемыми: что делает, ● видит врага, здоровье */
    static boolean labels;
    static final class Stat {
        String name, team, gun;
        int id;
        long spawnT, firstTargetT = -1, firstShotT = -1, deathT = -1, lastShotT = -1000, lastSwitchT = -1000;
        double moved; Vec3 lastPos; int campTicks, nightTicks;
        long woundAt = -1; int wounds; double woundDelay; String sniperPush = "";
        int shots, hits, ffHits, reloads, heals, grenades, stuck, switches, fastSwitches, nearMiss, blocked, idleTicks, idleStreak, combatTicks;
        float dmgDealt, dmgTaken;
        String action = "-", rank = "";
        double minDist = 999; int seeTicks, openTicks, climbs; boolean onTop;
        long firstHitT = -1, kill20T = -1; float dealt20; long contactT = -1;
        final Map<String, Integer> quiet = new TreeMap<>();
        final Map<String, Integer> notes = new TreeMap<>();
        final Map<String, Integer> actions = new TreeMap<>();
    }

    static boolean active;
    static long startT, endT;
    static String scenario = "";
    static BlockPos center;
    static final Map<Integer, Stat> S = new LinkedHashMap<>();

    private static Stat st(LivingEntity e) { return active && e != null ? S.get(e.getId()) : null; }
    private static long now(Entity e) { return e.level().getGameTime(); }

    // ---------------------------------------------------------------------------------------- события от ИИ
    static void action(NpcEntity n, String a) {
        Stat s = st(n); if (s == null) return;
        long t = now(n);
        s.actions.merge(a, 1, Integer::sum);
        s.switches++;
        if (t - s.lastSwitchT < 15) s.fastSwitches++;
        s.lastSwitchT = t; s.action = a;
        if (s.woundAt >= 0 && (a.equals("в укрытие") || a.equals("лечится") || a.equals("отход перекатами") || a.equals("бой из укрытия") || a.equals("паника"))) {
            double d = (t - s.woundAt) / 20.0;
            s.wounds++; s.woundDelay += d; s.woundAt = -1;
            log("%s ранен → %s через %.2f с", tag(n), a, d);
        }
        Brain bn = Brain.of(n);
        if (bn != null && bn.inOpen() && !bn.bb.fleeing && (a.equals("наступление") || a.equals("штурм помещения") || a.equals("обход"))) { s.notes.merge("ПУШИТ НА ВИДУ", 1, Integer::sum); log("ПУШИТ НА ВИДУ: %s → %s", tag(n), a); }
        if (s.gun.contains("svd") || s.gun.contains("awp") || s.gun.contains("m700") || s.gun.contains("kar98")) {
            if (a.equals("наступление") || a.equals("штурм помещения") || a.equals("обход")) { s.sniperPush += a + " "; log("СНАЙПЕР ЛЕЗЕТ: %s → %s", tag(n), a); }
        }
    }
    static void shot(NpcEntity n) { Stat s = st(n); if (s == null) return; s.shots++; s.lastShotT = now(n); if (s.firstShotT < 0) s.firstShotT = now(n); }
    static void reload(NpcEntity n) { Stat s = st(n); if (s != null) s.reloads++; }
    static void heal(NpcEntity n) { Stat s = st(n); if (s != null) { s.heals++; log("%s лечит (хп %d)", tag(n), (int) n.getHealth()); } }
    static void grenade(NpcEntity n) { Stat s = st(n); if (s != null) s.grenades++; }
    static void nearMiss(NpcEntity n) { Stat s = st(n); if (s != null) s.nearMiss++; }
    static void blocked(NpcEntity n) { Stat s = st(n); if (s != null) s.blocked++; }
    static void note(NpcEntity n, String what) { Stat s = st(n); if (s != null) s.notes.merge(what, 1, Integer::sum); }
    static void wound(NpcEntity n, String what) { Stat s = st(n); if (s != null) { s.notes.merge("ранен: " + what, 1, Integer::sum); log("%s ранение: %s", tag(n), what); } }
    static void stuck(NpcEntity n) {
        Stat s = st(n); if (s == null) return;
        s.stuck++;
        Brain b = Brain.of(n);
        log("%s застрял у %s (действие %s)", tag(n), n.blockPosition().toShortString(), b != null && b.current != null ? b.current.name : "-");
    }

    @SubscribeEvent
    public static void hurt(LivingHurtEvent e) {
        if (!active || e.getEntity().level().isClientSide) return;
        LivingEntity v = e.getEntity();
        Entity a = e.getSource().getEntity();
        Stat sv = st(v);
        if (sv != null) {
            sv.dmgTaken += e.getAmount();
            float left = v.getHealth() - e.getAmount();
            if (sv.woundAt < 0 && left > 0 && left / v.getMaxHealth() * 100f < ru.tvink.stalnpc.AiConfig.healHp) sv.woundAt = now(v);
        }
        if (a instanceof LivingEntity al) {
            Stat sa = st(al);
            if (sa != null) {
                boolean friend = (v instanceof NpcEntity vn && al instanceof NpcEntity an && (an.isFriend(vn) || NpcAccess.squad(an).equalsIgnoreCase(NpcAccess.squad(vn))));
                if (friend) { sa.ffHits++; log("ОГОНЬ ПО СВОИМ: %s попал в %s (%s, %.1f)", tag(al), tag(v), e.getSource().getMsgId(), e.getAmount()); }
                else { sa.hits++; sa.dmgDealt += e.getAmount(); if (sa.firstHitT < 0) sa.firstHitT = now(al); sa.dealt20 += e.getAmount(); if (sa.kill20T < 0 && sa.dealt20 >= 20) sa.kill20T = now(al); }
            }
        }
    }

    @SubscribeEvent
    public static void death(LivingDeathEvent e) {
        if (!active) return;
        Stat s = st(e.getEntity());
        if (s == null || s.deathT >= 0) return;                                  // событие смерти приходит дважды (другие моды)
        s.deathT = now(e.getEntity());
        Entity k = e.getSource().getEntity();
        log("%s убит (%s) на %.1f с", tag(e.getEntity()), k == null ? "?" : tag(k), (s.deathT - startT) / 20.0);
    }

    @SubscribeEvent
    public static void tick(TickEvent.ServerTickEvent e) {
        if (!active || e.phase != TickEvent.Phase.END) return;
        MinecraftServer srv = e.getServer();
        ServerLevel lv = srv.overworld();
        long t = lv.getGameTime();
        int[] alive = new int[2];
        for (Stat s : S.values()) {
            Entity en = lv.getEntity(s.id);
            if (!(en instanceof NpcEntity n) || !n.isAlive()) continue;
            alive[s.team.endsWith("б") ? 1 : 0]++;
            if (labels && t % 3 == 0) {
                Brain lb = Brain.of(n);
                String l = s.name + " " + (n.getTarget() != null && lb != null ? (lb.current == null ? "?" : lb.current.name) + (lb.bb.sees ? " ●" : " ○") : "патруль") + " " + (int) n.getHealth();
                if (!l.equals(n.getName().getString())) n.setCustomName(net.minecraft.network.chat.Component.literal(l));
            }
            if (s.lastPos != null) s.moved += n.position().distanceTo(s.lastPos);
            s.lastPos = n.position();
            if (scenario.equals("patrol")) {
                long dt = lv.getDayTime() % 24000;
                if (dt >= 13000 && dt < 23000) {
                    s.nightTicks++;
                    Zone z = ZoneData.get(srv).squads.get("тест_п");
                    if (z != null && z.camp != null && n.position().distanceTo(Vec3.atBottomCenterOf(z.camp)) < 4.5) s.campTicks++;
                }
            }
            Brain b = Brain.of(n);
            LivingEntity tg = n.getTarget();
            if (tg == null || b == null) { s.idleStreak = 0; continue; }
            if (s.firstTargetT < 0) s.firstTargetT = t;
            s.rank = b.bb.rank.title + "/" + b.bb.persona.title;
            if (s.contactT < 0 && b.bb.sees) s.contactT = t;
            if (b.bb.sees) s.minDist = Math.min(s.minDist, b.bb.dist);
            s.combatTicks++;
            boolean top = n.onGround() && CoverFinder.obstacle(lv, n.getBlockX(), n.getBlockY(), n.getBlockZ());
            if (top && !s.onTop) { s.climbs++; log("ЗАЛЕЗ НА УКРЫТИЕ: %s у %s (действие %s)", tag(n), n.blockPosition().toShortString(), b.current == null ? "-" : b.current.name); }
            s.onTop = top;
            if (b.bb.sees && t - s.lastShotT > 14)                       // видит, а не стреляет — кто и почему
                s.quiet.merge((b.current == null ? "-" : b.current.name) + "/" + (t - b.gun.whyAt <= 1 ? b.gun.why.isEmpty() ? "?" : b.gun.why : "не стреляет"), 1, Integer::sum);
            if (b.bb.sees) {
                s.seeTicks++;
                if (!n.isCrouching() && n.getDeltaMovement().horizontalDistanceSqr() < 0.0015 && !(b.bb.cover != null && n.blockPosition().closerThan(b.bb.cover.pos, 2.2))) s.openTicks++;
            }
            boolean known = b.bb.sees || b.bb.lostTicks < 60;
            boolean moving = n.getDeltaMovement().horizontalDistanceSqr() > 0.002 || b.nav.moving();
            boolean busy = t - s.lastShotT < 30 || b.bb.reloading || b.isHealing() || NpcAccess.reloadLeft(n) > 0 || t < b.bb.stunUntil
                    || (b.current != null && (b.current instanceof Actions.CoverFight || b.current instanceof Actions.Ambush || b.current instanceof Actions.Suppress
                        || b.current instanceof Actions.ThrowGrenade || b.current instanceof Actions.Medic || b.current instanceof Actions.Surrender));
            if (known && !moving && !busy) {
                s.idleTicks++;
                if (++s.idleStreak == 40) log("ТУПИТ: %s 2 с стоит без дела: действие=%s видит=%s дист=%.0f хп=%d поз=%s цель=%s", tag(n),
                        b.current == null ? "-" : b.current.name, b.bb.sees, b.bb.dist, (int) n.getHealth(), n.blockPosition().toShortString(), tag(tg));
            } else s.idleStreak = 0;
        }
        if ((t - startT) % 200 == 0) {
            StringBuilder sb = new StringBuilder();
            for (Stat s : S.values()) {
                Entity en = lv.getEntity(s.id);
                if (!(en instanceof NpcEntity n) || !n.isAlive()) continue;
                Brain b = Brain.of(n);
                sb.append(String.format(" %s:%s/хп%d/выстр%d/дист%.0f%s", s.name, b != null && b.current != null && n.getTarget() != null ? b.current.name : "патруль", (int) n.getHealth(), s.shots, b == null || b.bb.target == null ? -1 : b.bb.dist, b != null && b.bb.sees ? "видит" : ""));
            }
            log("t=%ds живы А=%d Б=%d |%s", (t - startT) / 20, alive[0], alive[1], sb);
        }
        boolean over = (endT > 0 && t >= endT) || (scenario.equals("duel") && (alive[0] == 0 || alive[1] == 0) && t - startT > 40)
                || (scenario.equals("breach") && alive[1] == 0 && t - startT > 40);
        if (over) { report(srv); active = false; }
    }

    // ---------------------------------------------------------------------------------------- отчёт
    static void report(MinecraftServer srv) {
        ServerLevel lv = srv.overworld();
        long t = lv.getGameTime();
        log("=== ИТОГ «%s» за %.1f с ===", scenario, (t - startT) / 20.0);
        for (Stat s : S.values()) {
            Entity en = lv.getEntity(s.id);
            boolean alive = en instanceof NpcEntity n && n.isAlive();
            StringBuilder acts = new StringBuilder();
            for (var a : s.actions.entrySet()) acts.append(a.getKey()).append('×').append(a.getValue()).append(' ');
            if (scenario.equals("patrol")) log("%s патруль: прошёл %.0f блоков, ночью у костра %d%% времени", s.name, s.moved, s.nightTicks == 0 ? 0 : s.campTicks * 100 / s.nightTicks);
            if (s.seeTicks > 0) log("%s: столбом в открытую %.1f с из %.1f с под взглядом врага (%d%%), залезал на укрытия %d раз", s.name, s.openTicks / 20.0, s.seeTicks / 20.0, s.openTicks * 100 / s.seeTicks, s.climbs);
            if (s.wounds > 0) log("%s: ранений %d, в среднем до укрытия/лечения %.2f с", s.name, s.wounds, s.woundDelay / s.wounds);
            log("%s [%s %s] %s | первый выстрел через %s | выстр=%d попад=%d урон=%.0f | получил=%.0f свистело=%d | своим=%d мешал_свой=%d | перезар=%d леч=%d гран=%d | застр=%d тупил=%.1fс | смен=%d (резких %d) | %s",
                    s.name, s.team, s.gun, alive ? "жив хп" + (int) ((LivingEntity) en).getHealth() : (s.deathT < 0 ? "убран" : "убит на " + String.format("%.1fс", (s.deathT - startT) / 20.0)),
                    s.firstShotT < 0 || s.firstTargetT < 0 ? "-" : String.format("%.2fс", Math.max(0, s.firstShotT - s.firstTargetT) / 20.0),
                    s.shots, s.hits, s.dmgDealt, s.dmgTaken, s.nearMiss, s.ffHits, s.blocked, s.reloads, s.heals, s.grenades, s.stuck, s.idleTicks / 20.0,
                    s.switches, s.fastSwitches, acts);
            if (!s.quiet.isEmpty()) log("%s видел и молчал: %s", s.name, s.quiet.entrySet().stream().sorted((a, c) -> c.getValue() - a.getValue()).limit(6)
                    .map(a -> a.getKey() + " " + String.format("%.1f", a.getValue() / 20.0) + "с").collect(java.util.stream.Collectors.joining(", ")));
            log("%s (%s): увидел → попал %s, → 20 урона %s | ближе всего враг был в %.0f бл. | %s", s.name, s.rank, sec(s.contactT, s.firstHitT), sec(s.contactT, s.kill20T), s.minDist, s.notes);
        }
        log("=== конец ===");
    }

    private static String sec(long a, long b) { return a < 0 || b < 0 ? "-" : String.format("%.1fс", (b - a) / 20.0); }

    static String tag(Entity e) {
        if (e == null) return "-";
        Stat s = S.get(e.getId());
        return s != null ? s.name + "#" + e.getId() : e.getName().getString() + "#" + e.getId();
    }

    static void log(String f, Object... a) {
        String m = String.format(f, a);
        Log.info("[ТЕСТ] " + m);
        MinecraftServer srv = net.minecraftforge.server.ServerLifecycleHooks.getCurrentServer();
        if (srv != null) for (ServerPlayer p : srv.getPlayerList().getPlayers()) p.sendSystemMessage(Component.literal("§8[тест] §7" + m));
    }

    // ---------------------------------------------------------------------------------------- команды
    public static LiteralArgumentBuilder<CommandSourceStack> command() {
        return Commands.literal("test")
                .then(Commands.literal("duel").then(Commands.argument("gunA", StringArgumentType.word()).then(Commands.argument("nA", IntegerArgumentType.integer(1, 8))
                        .then(Commands.argument("gunB", StringArgumentType.word()).then(Commands.argument("nB", IntegerArgumentType.integer(1, 8))
                                .executes(c -> duel(c, 90)).then(Commands.argument("sec", IntegerArgumentType.integer(5, 1200)).executes(c -> duel(c, IntegerArgumentType.getInteger(c, "sec")))))))))
                .then(Commands.literal("breach").then(Commands.argument("gun", StringArgumentType.word()).then(Commands.argument("n", IntegerArgumentType.integer(1, 6))
                        .executes(c -> breach(c, 90)).then(Commands.argument("sec", IntegerArgumentType.integer(5, 1200)).executes(c -> breach(c, IntegerArgumentType.getInteger(c, "sec")))))))
                .then(Commands.literal("player").then(Commands.argument("gun", StringArgumentType.word()).then(Commands.argument("n", IntegerArgumentType.integer(1, 8))
                        .executes(c -> vsPlayer(c, 25, 120)).then(Commands.argument("dist", IntegerArgumentType.integer(4, 80)).executes(c -> vsPlayer(c, IntegerArgumentType.getInteger(c, "dist"), 120))
                                .then(Commands.argument("sec", IntegerArgumentType.integer(5, 1200)).executes(c -> vsPlayer(c, IntegerArgumentType.getInteger(c, "dist"), IntegerArgumentType.getInteger(c, "sec"))))))))
                .then(Commands.literal("patrol").executes(c -> patrol(c, 120)).then(Commands.argument("sec", IntegerArgumentType.integer(10, 1200)).executes(c -> patrol(c, IntegerArgumentType.getInteger(c, "sec")))))
                .then(Commands.literal("poses").executes(TestBench::poses))
                .then(Commands.literal("labels").executes(c -> { labels = !labels; return 1; }).then(Commands.literal("on").executes(c -> { labels = true; return 1; })))
                .then(Commands.literal("arena").then(Commands.argument("kind", StringArgumentType.word())
                        .suggests((c, b) -> net.minecraft.commands.SharedSuggestionProvider.suggest(List.of("open", "house", "clear"), b)).executes(TestBench::arena)))
                .then(Commands.literal("persona").then(Commands.argument("team", StringArgumentType.word()).then(Commands.argument("type", StringArgumentType.word()).executes(TestBench::persona))))
                .then(Commands.literal("rank").then(Commands.argument("type", StringArgumentType.greedyString()).executes(TestBench::rank)))
                .then(Commands.literal("report").executes(c -> { report(c.getSource().getServer()); return 1; }))
                .then(Commands.literal("stop").executes(c -> { if (active) report(c.getSource().getServer()); active = false; clearNpcs(c.getSource().getLevel()); return 1; }));
    }

    private static BlockPos here(CommandContext<CommandSourceStack> c) { return BlockPos.containing(c.getSource().getPosition()); }

    private static int arena(CommandContext<CommandSourceStack> c) {
        ServerLevel lv = c.getSource().getLevel();
        String k = StringArgumentType.getString(c, "kind");
        BlockPos o = here(c);
        clearBox(lv, o, 26, 12);
        floor(lv, o, 26);
        if (k.equals("open")) open(lv, o);
        if (k.equals("house")) { open(lv, o); house(lv, o); }
        c.getSource().sendSuccess(() -> Component.literal("§aПолигон «" + k + "» построен у " + o.toShortString()), false);
        return 1;
    }

    /** все НПС отряда тест_а / тест_б получают характер (ветеран, новичок, трус, отморозок, осторожный, фанатик) */
    private static int persona(CommandContext<CommandSourceStack> c) {
        Persona p = Persona.byTitle(StringArgumentType.getString(c, "type"));
        String team = StringArgumentType.getString(c, "team");
        if (p == null) return 0;
        int n = 0;
        for (NpcEntity e : c.getSource().getLevel().getEntitiesOfClass(NpcEntity.class, new net.minecraft.world.phys.AABB(here(c)).inflate(80)))
            if (e.getTags().contains("stal_test") && NpcAccess.squad(e).endsWith(team)) { Persona.set(e, p); Brain b = Brain.of(e); if (b != null) b.bb.persona = p; n++; }
        int k = n;
        c.getSource().sendSuccess(() -> Component.literal("§aХарактер «" + p.title + "» у " + k + " НПС"), false);
        return n;
    }

    private static int rank(CommandContext<CommandSourceStack> c) {
        Rank r = Rank.byTitle(StringArgumentType.getString(c, "type"));
        if (r == null) return 0;
        int n = 0;
        for (NpcEntity e : c.getSource().getLevel().getEntitiesOfClass(NpcEntity.class, new net.minecraft.world.phys.AABB(here(c)).inflate(80)))
            if (e.getTags().contains("stal_test")) { Rank.set(e, r); Brain b = Brain.of(e); if (b != null) b.bb.rank = r; n++; }
        log("выучка «%s» у %d НПС", r.title, n);
        return n;
    }

    private static void begin(String sc, BlockPos o, int sec, ServerLevel lv) {
        active = true; scenario = sc; center = o; S.clear();
        startT = lv.getGameTime(); endT = startT + sec * 20L;
        Relations r = Relations.get(lv.getServer());
        r.set("тест_а", "тест_б", Relations.ENEMY); r.set("тест_б", "тест_а", Relations.ENEMY);
    }

    private static int duel(CommandContext<CommandSourceStack> c, int sec) {
        ServerLevel lv = c.getSource().getLevel();
        BlockPos o = here(c);
        clearNpcs(lv);
        clearBox(lv, o, 26, 12); floor(lv, o, 26); open(lv, o);
        begin("duel", o, sec, lv);
        int nA = IntegerArgumentType.getInteger(c, "nA"), nB = IntegerArgumentType.getInteger(c, "nB");
        for (int i = 0; i < nA; i++) spawn(lv, Vec3.atBottomCenterOf(o).add(-20, 0, (i - (nA - 1) / 2.0) * 3), 270, "А" + (i + 1), "тест_а", "тест_б", 2, StringArgumentType.getString(c, "gunA"));
        for (int i = 0; i < nB; i++) spawn(lv, Vec3.atBottomCenterOf(o).add(20, 0, (i - (nB - 1) / 2.0) * 3), 90, "Б" + (i + 1), "тест_б", "тест_а", 2, StringArgumentType.getString(c, "gunB"));
        watch(c, o);
        log("старт: дуэль %d×%s против %d×%s, %d с", nA, StringArgumentType.getString(c, "gunA"), nB, StringArgumentType.getString(c, "gunB"), sec);
        return 1;
    }

    private static int breach(CommandContext<CommandSourceStack> c, int sec) {
        ServerLevel lv = c.getSource().getLevel();
        BlockPos o = here(c);
        clearNpcs(lv);
        clearBox(lv, o, 26, 12); floor(lv, o, 26); open(lv, o); house(lv, o);
        begin("breach", o, sec, lv);
        String gun = StringArgumentType.getString(c, "gun");
        NpcEntity d = spawn(lv, Vec3.atBottomCenterOf(o).add(1, 0, 1), 0, "Б1", "тест_б", "тест_а", 2, "zone:ak74m");
        if (d != null) { NpcSettings s = d.settings(); s.stationary = true; d.apply(s); }
        int n = IntegerArgumentType.getInteger(c, "n");
        for (int i = 0; i < n; i++) {
            NpcEntity a = spawn(lv, Vec3.atBottomCenterOf(o).add(-20, 0, -6 + i * 3), 270, "А" + (i + 1), "тест_а", "тест_б", 2, gun);
            if (a != null && d != null) { Intel.report(a, d, d.position(), true); a.setTarget(d); }   // «знают, что он засел в доме»
        }
        watch(c, o);
        log("старт: штурм дома, %d×%s против засевшего, %d с", n, gun, sec);
        return 1;
    }

    private static int vsPlayer(CommandContext<CommandSourceStack> c, int dist, int sec) {
        ServerLevel lv = c.getSource().getLevel();
        if (!(c.getSource().getEntity() instanceof ServerPlayer p)) return 0;
        clearNpcs(lv);
        BlockPos o = p.blockPosition();
        begin("player", o, sec, lv);
        p.setGameMode(GameType.SURVIVAL);
        p.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, sec * 20 + 200, 3, false, false));
        p.addEffect(new MobEffectInstance(MobEffects.REGENERATION, sec * 20 + 200, 2, false, false));
        Relations.setPlayerFaction(p, "тест_б");
        Vec3 fwd = Vec3.directionFromRotation(0, p.getYRot()).multiply(1, 0, 1).normalize();
        Vec3 side = new Vec3(-fwd.z, 0, fwd.x);
        String gun = StringArgumentType.getString(c, "gun");
        int n = IntegerArgumentType.getInteger(c, "n");
        float yaw = p.getYRot() + 180;
        for (int i = 0; i < n; i++) {
            Vec3 at = p.position().add(fwd.scale(dist)).add(side.scale((i - (n - 1) / 2.0) * 3));
            BlockPos g = CoverFinder.groundAny(lv, (int) Math.floor(at.x), (int) Math.floor(at.y), (int) Math.floor(at.z));
            spawn(lv, g != null ? Vec3.atBottomCenterOf(g) : at, yaw, "А" + (i + 1), "тест_а", "тест_б", 2, gun);
        }
        log("старт: %d×%s против игрока, дистанция %d, %d с", n, gun, dist, sec);
        return 1;
    }

    /** выставка анимаций: ряд 1 — все позы, ряд 2 — разные пушки в прицеле, ряд 3 — они же в патруле (лицом на север) */
    private static int poses(CommandContext<CommandSourceStack> c) {
        ServerLevel lv = c.getSource().getLevel();
        BlockPos o = here(c);
        clearNpcs(lv);
        clearBox(lv, o, 26, 12); floor(lv, o, 26);
        begin("poses", o, 1200, lv);
        String[] suits = { "", "loner_1", "loner_5", "bandit_1", "duty_1", "merc_1", "guard_blue", "", "monolith_1", "ssp_green", "heavy_1", "bandit_4", "loner_3" };
        int[][] p = { { 0, 0, 0 }, { 1, 0, 0 }, { 2, 0, 0 }, { 2, 0, 1 }, { 1, 0, 1 }, { 2, 4, 0 }, { 2, 8, 0 }, { 2, 16, 0 }, { 3, 0, 0 }, { 4, 0, 1 }, { 5, 0, 1 }, { 6, 0, 1 }, { 8, 0, 0 } };
        for (int i = 0; i < p.length; i++) stand(lv, o, i * 2 - 12, 0, "ak74m", suits[i], p[i]);
        String[] g = { "m4a1", "svd", "hk_mp5a5", "glock_17", "spas_12", "rpk", "aug", "p90", "ai_awp", "deagle", "m249", "uzi", "kar98" };
        for (int i = 0; i < g.length; i++) { stand(lv, o, i * 2 - 12, 9, g[i], suits[(i + 3) % suits.length], new int[] { 2, 0, 0 }); stand(lv, o, i * 2 - 12, 18, g[i], suits[(i + 6) % suits.length], new int[] { 0, 0, 0 }); }
        watch(c, o);
        return 1;
    }
    private static void stand(ServerLevel lv, BlockPos o, int x, int z, String gun, String suit, int[] pose) {
        NpcEntity n = spawn(lv, Vec3.atBottomCenterOf(o).add(x, 0, z), 180, gun, "тест_поз", "", 1, gun);
        if (n == null) return;
        NpcSettings s = n.settings(); s.stationary = true; s.invulnerable = true; n.apply(s);
        n.setYHeadRot(180); n.yBodyRot = 180;
        var it = suit.isEmpty() ? null : ForgeRegistries.ITEMS.getValue(new ResourceLocation("stalmil", suit));
        if (it != null) n.setItemSlot(EquipmentSlot.CHEST, new ItemStack(it));
        Anim.FORCE.put(n, pose);
    }

    /** патруль: отряд из 3 с зоной (4 точки маршрута) и ночлегом; через половину времени — ночь (садятся у костра?) */
    private static int patrol(CommandContext<CommandSourceStack> c, int sec) {
        ServerLevel lv = c.getSource().getLevel();
        BlockPos o = here(c);
        clearNpcs(lv);
        clearBox(lv, o, 26, 12); floor(lv, o, 26); open(lv, o);
        lv.setBlock(o.offset(0, 0, 18), Blocks.CAMPFIRE.defaultBlockState(), 2 | 16);
        begin("patrol", o, sec, lv);
        ZoneData d = ZoneData.get(lv.getServer());
        Zone z = new Zone(lv.dimension().location().toString(), o, 22, false);
        for (int[] q : new int[][] { { -14, -14 }, { 14, -14 }, { 14, 14 }, { -14, 14 } }) z.points.add(o.offset(q[0], 0, q[1]));
        z.camp = o.offset(0, 0, 18);
        d.squads.put("тест_п", z); d.setDirty();
        for (int i = 0; i < 3; i++) {
            NpcEntity n = spawn(lv, Vec3.atBottomCenterOf(o).add(i * 2, 0, 0), 0, "П" + (i + 1), "тест_п", "", 1, "ak47");
            if (n != null) { NpcSettings s = n.settings(); s.squad = "тест_п"; s.faction = "тест_п"; s.leader = i == 0; n.apply(s); }
        }
        lv.setDayTime(6000);
        NIGHT_AT = lv.getGameTime() + sec * 10L;
        watch(c, o);
        log("старт: патруль 3 НПС, 4 точки, ночлег у костра, ночь через %d с", sec / 2);
        return 1;
    }
    static long NIGHT_AT = Long.MAX_VALUE;
    @SubscribeEvent
    public static void night(TickEvent.ServerTickEvent e) {
        if (!active || e.phase != TickEvent.Phase.END || !scenario.equals("patrol")) return;
        ServerLevel lv = e.getServer().overworld();
        if (lv.getGameTime() == NIGHT_AT) { lv.setDayTime(15000); log("наступила ночь"); }
    }

    /** зритель: игрок в наблюдателе над полем сбоку */
    private static void watch(CommandContext<CommandSourceStack> c, BlockPos o) {
        if (!(c.getSource().getEntity() instanceof ServerPlayer p)) return;
        // творческий, а не наблюдатель: при одних наблюдателях stalperf выключает ИИ мобов (NoAI) — бой бы не начался;
        // творческого игрока НПС не трогают
        p.setGameMode(GameType.CREATIVE);
        p.getAbilities().flying = true; p.onUpdateAbilities();
        p.teleportTo(c.getSource().getLevel(), o.getX() + 0.5, o.getY() + 14, o.getZ() - 24, 0f, 30f);
    }

    static void clearNpcs(ServerLevel lv) {
        List<Entity> kill = new ArrayList<>();                                   // сначала собрать, потом убрать (иначе часть пропускалась)
        for (Entity e : lv.getAllEntities())
            if ((e instanceof NpcEntity n && n.getTags().contains("stal_test")) || e instanceof GrenadeEntity || e instanceof TripwireEntity) kill.add(e);
        for (Entity e : kill) e.discard();
    }

    // ---------------------------------------------------------------------------------------- выставить НПС
    static NpcEntity spawn(ServerLevel lv, Vec3 pos, float yaw, String name, String team, String enemy, int mode, String gunId) {
        @SuppressWarnings("unchecked")
        EntityType<NpcEntity> type = (EntityType<NpcEntity>) ForgeRegistries.ENTITY_TYPES.getValue(new ResourceLocation("stalnpc", "npc"));
        if (type == null) return null;
        NpcEntity n = type.create(lv);
        if (n == null) return null;
        n.moveTo(pos.x, pos.y, pos.z, yaw, 0);
        n.addTag("stal_test");
        NpcSettings s = n.settings();
        s.name = name; s.faction = team; s.squad = team; s.enemies = enemy; s.friends = ""; s.mode = mode; s.health = 30; s.invulnerable = false; s.stationary = false; s.leader = name.endsWith("1");
        n.apply(s);
        n.setHealth(n.getMaxHealth());
        String id = gunId.contains(":") ? gunId : "zone:" + gunId;
        var item = ForgeRegistries.ITEMS.getValue(new ResourceLocation("tacz", "modern_kinetic_gun"));
        if (item != null) {
            ItemStack gun = new ItemStack(item);
            CompoundTag tg = gun.getOrCreateTag();
            tg.putString("GunId", id);
            WeaponProfile w = WeaponProfile.classify(id);
            tg.putString("GunFireMode", w == WeaponProfile.SNIPER || w == WeaponProfile.SHOTGUN || w == WeaponProfile.PISTOL ? "SEMI" : "AUTO");
            tg.putBoolean("HasBulletInBarrel", true);
            TaczBridge.refill(gun);
            n.setItemSlot(EquipmentSlot.MAINHAND, gun);
        }
        n.setPersistenceRequired();
        lv.addFreshEntity(n);
        Stat st = new Stat();
        st.name = name; st.team = team; st.gun = id.replace("zone:", "").replace("tacz:", ""); st.id = n.getId(); st.spawnT = lv.getGameTime();
        S.put(n.getId(), st);
        return n;
    }

    // ---------------------------------------------------------------------------------------- полигоны
    static void clearBox(ServerLevel lv, BlockPos o, int r, int h) {
        BlockState air = Blocks.AIR.defaultBlockState();
        for (int x = -r; x <= r; x++) for (int z = -r; z <= r; z++) for (int y = 0; y <= h; y++) lv.setBlock(o.offset(x, y, z), air, 2 | 16);
    }

    static void floor(ServerLevel lv, BlockPos o, int r) {
        for (int x = -r; x <= r; x++) for (int z = -r; z <= r; z++) {
            boolean edge = Math.abs(x) == r || Math.abs(z) == r;
            lv.setBlock(o.offset(x, -1, z), (edge ? Blocks.POLISHED_ANDESITE : Blocks.SMOOTH_STONE).defaultBlockState(), 2 | 16);
            lv.setBlock(o.offset(x, -2, z), Blocks.STONE.defaultBlockState(), 2 | 16);
            if (edge) for (int y = 0; y < 3; y++) lv.setBlock(o.offset(x, y, z), Blocks.POLISHED_ANDESITE.defaultBlockState(), 2 | 16); // бортик — не свалиться с полигона
        }
    }

    private static void wall(ServerLevel lv, BlockPos a, Direction d, int len, int h, BlockState b) {
        for (int i = 0; i < len; i++) for (int y = 0; y < h; y++) lv.setBlock(a.relative(d, i).above(y), b, 2 | 16);
    }

    /** поле: низкие стенки (присесть), высокие стенки (выглядывать сбоку), ящики, руины в центре — по 4 ряда с каждой стороны */
    static void open(ServerLevel lv, BlockPos o) {
        BlockState low = Blocks.STONE_BRICKS.defaultBlockState(), high = Blocks.BRICKS.defaultBlockState(), crate = Blocks.OAK_PLANKS.defaultBlockState();
        int[][] rows = { { -15, -9 }, { -15, 0 }, { -15, 8 }, { -9, -4 }, { -9, 5 }, { -4, -10 }, { -4, 10 } };
        for (int[] r : rows) for (int sgn = -1; sgn <= 1; sgn += 2) {
            BlockPos p = o.offset(r[0] * sgn, 0, r[1]);
            boolean tall = (Math.abs(r[0]) + Math.abs(r[1])) % 2 == 0;
            wall(lv, p, Direction.SOUTH, tall ? 2 : 3, tall ? 2 : 1, tall ? high : low);
        }
        for (int[] q : new int[][] { { -12, -14 }, { 12, 14 }, { -6, 15 }, { 6, -15 } }) wall(lv, o.offset(q[0], 0, q[1]), Direction.EAST, 2, 1, crate);
        wall(lv, o.offset(-1, 0, -3), Direction.EAST, 3, 2, high);                 // руины в центре: «Г»
        wall(lv, o.offset(-1, 0, -3), Direction.SOUTH, 3, 2, high);
    }

    /** дом 7×7 в центре: стены 3 высотой, дверь на запад, окно на юг, плоская крыша */
    static void house(ServerLevel lv, BlockPos o) {
        BlockState w = Blocks.STONE_BRICKS.defaultBlockState(), roof = Blocks.SPRUCE_PLANKS.defaultBlockState(), air = Blocks.AIR.defaultBlockState();
        for (int x = -3; x <= 3; x++) for (int z = -3; z <= 3; z++) for (int y = 0; y <= 3; y++) {
            boolean edge = Math.abs(x) == 3 || Math.abs(z) == 3;
            lv.setBlock(o.offset(x, y, z), y == 3 ? roof : edge ? w : air, 2 | 16);
        }
        BlockState door = Blocks.OAK_DOOR.defaultBlockState().setValue(DoorBlock.FACING, Direction.WEST);
        lv.setBlock(o.offset(-3, 0, 0), door.setValue(DoorBlock.HALF, DoubleBlockHalf.LOWER), 2 | 16);
        lv.setBlock(o.offset(-3, 1, 0), door.setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER), 2 | 16);
        lv.setBlock(o.offset(0, 1, 3), air, 2 | 16);                                 // окно
        lv.setBlock(o.offset(1, 1, 3), air, 2 | 16);
        lv.setBlock(o.offset(2, 0, -2), Blocks.BARREL.defaultBlockState(), 2 | 16);  // что-то внутри — укрытие
    }

    /** что сейчас идёт (для stalcam/чата) */
    static List<String> status() { List<String> l = new ArrayList<>(); for (Stat s : S.values()) l.add(s.name + ":" + s.action); return l; }
}
