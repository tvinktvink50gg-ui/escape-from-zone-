package ru.tvink.stalnpc.ai;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.ServerChatEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLPaths;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;

import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.regex.Pattern;

/**
 * Реакция НПС на фразы игрока в чате — config/stalnpc-triggers.json (создаётся сам при первом запуске,
 * правится руками; перечитывается командой /reload не нужно — при изменении файла подхватится при следующей фразе).
 *
 * Фразу «слышат» НПС в радиусе hearRadius от игрока. Слова сравниваются без регистра, «ё» = «е», знаки препинания
 * не мешают. Фраза совпадает целыми словами; "re:..." — регулярное выражение.
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class Triggers {
    private Triggers() {}

    // ---------------------------------------------------------------- формат файла
    public static final class Effects {
        public float aggression;      // + злость (−1..1): меньше прячутся, чаще наступают
        public float grenade;         // + желание бросить гранату (0..1)
        public boolean reinforce;     // позвать подмогу: союзники в reinforceRadius идут на игрока
        public boolean surrenderCheck;// «сдавайся!»: слабые сдаются, сильные злятся
        public int ceasefire;         // игрок сдался: не стрелять в него N тиков (пока он сам не выстрелит)
        public boolean push;          // «отходим!»: НПС давят
        public boolean calm;          // кодовое слово: НПС этой фракции перестают враждовать
        public boolean evade;         // «граната!»: прыгают в укрытие (даже если это блеф)
    }
    public static final class Rule {
        public String id = "";
        public List<String> match = List.of();
        public List<String> factions = List.of(); // пусто — все фракции
        public float chance = 1f;
        public int cooldown = 100;                  // тиков между срабатываниями правила
        public Effects effects = new Effects();
        public List<String> reply = List.of();      // что ответит ближайший НПС
        public List<String> replyRefuse = List.of();// ответ, если не сдался (для surrenderCheck)
        transient List<Pattern> compiled;
        transient long lastFired = -100000;
    }
    public static final class Config {
        public float hearRadius = 32;
        public float reinforceRadius = 64;
        public Map<String, List<String>> shouts = new LinkedHashMap<>();
        public List<Rule> rules = new ArrayList<>();
    }

    private static Config cfg;
    private static long cfgStamp = -1;
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();

    static Path file() { return FMLPaths.CONFIGDIR.get().resolve("stalnpc-triggers.json"); }

    static synchronized Config cfg() {
        Path f = file();
        long stamp = -2;
        try { stamp = Files.getLastModifiedTime(f).toMillis(); } catch (Exception ignored) {}
        if (cfg == null || stamp != cfgStamp) {
            Config c = null;
            if (stamp != -2) try (Reader r = Files.newBufferedReader(f)) { c = GSON.fromJson(r, Config.class); } catch (Exception e) {
                System.out.println("[stalnpc-ai] ошибка в stalnpc-triggers.json: " + e);
            }
            if (c != null && c.shouts != null) for (var d : defaults().shouts.entrySet()) c.shouts.putIfAbsent(d.getKey(), d.getValue()); // новые ключи в старом файле
            if (c == null) { c = defaults(); try (Writer w = Files.newBufferedWriter(f)) { GSON.toJson(c, w); } catch (Exception ignored) {} }
            for (Rule r : c.rules) {
                r.compiled = new ArrayList<>();
                for (String m : r.match) {
                    String re = m.startsWith("re:") ? m.substring(3) : "(^| )" + Pattern.quote(norm(m).trim()) + "($| )";
                    r.compiled.add(Pattern.compile(re));
                }
            }
            cfg = c;
            try { cfgStamp = Files.getLastModifiedTime(f).toMillis(); } catch (Exception ignored) {}
        }
        return cfg;
    }

    static String norm(String s) {
        s = s.toLowerCase(Locale.ROOT).replace('ё', 'е');
        return s.replaceAll("[^\\p{L}\\p{N}]+", " ").trim().replaceAll(" +", " ");
    }

    /** реплика по ключу (граната, перезарядка, …) */
    static String shout(String key, RandomSource r) {
        List<String> l = cfg().shouts.get(key);
        return l == null || l.isEmpty() ? null : l.get(r.nextInt(l.size()));
    }

    // ---------------------------------------------------------------- события
    @SubscribeEvent
    public static void onChat(ServerChatEvent e) {
        if (!AiConfig.triggers) return;
        ServerPlayer pl = e.getPlayer();
        String text = norm(e.getRawText());
        if (text.isEmpty()) return;
        Config c = cfg();
        long now = pl.level().getGameTime();
        for (Rule rule : c.rules) {
            if (rule.compiled.stream().noneMatch(p -> p.matcher(text).find())) continue;
            if (now - rule.lastFired < rule.cooldown || pl.getRandom().nextFloat() > rule.chance) continue;
            List<Brain> heard = hearers(pl, c.hearRadius, rule);
            if (heard.isEmpty()) continue;
            rule.lastFired = now;
            apply(rule, pl, heard, c, now);
        }
    }

    /** игрок, который «сдался», выстрелил — перемирие отменяется, НПС в ярости */
    @SubscribeEvent
    public static void onHurt(LivingHurtEvent e) {
        if (!(e.getSource().getEntity() instanceof Player pl) || !(e.getEntity() instanceof NpcEntity)) return;
        for (Brain b : Brain.all()) {
            if (b.npc.level() != pl.level() || b.npc.distanceToSqr(pl) > 48 * 48) continue;
            if (pl.getUUID().equals(b.bb.ceasefireFor) && pl.level().getGameTime() < b.bb.ceasefireUntil) {
                b.bb.ceasefireFor = null; b.bb.aggression = 1f;
                b.shout("betrayal");
            }
        }
    }

    private static List<Brain> hearers(Player pl, float radius, Rule rule) {
        List<Brain> out = new ArrayList<>();
        for (Brain b : Brain.all()) {
            NpcEntity n = b.npc;
            if (!n.isAlive() || n.level() != pl.level() || n.distanceToSqr(pl) > radius * radius) continue;
            if (!rule.factions.isEmpty() && !rule.factions.contains(NpcAccess.faction(n))) continue;
            // к враждебным словам прислушиваются враги игрока; кодовое слово (calm) — все нужной фракции
            if (!rule.effects.calm && !(n.isEnemy(pl) || n.getTarget() == pl)) continue;
            out.add(b);
        }
        out.sort(Comparator.comparingDouble(b -> b.npc.distanceToSqr(pl)));
        return out;
    }

    private static void apply(Rule rule, ServerPlayer pl, List<Brain> heard, Config c, long now) {
        Effects ef = rule.effects;
        boolean anyRefused = false, anyAgreed = false;
        for (Brain b : heard) {
            Blackboard bb = b.bb;
            if (ef.aggression != 0) bb.aggression = Mth.clamp(bb.aggression + ef.aggression, -1f, 1f);
            if (ef.grenade > 0) { bb.grenadeUrge = Math.min(1f, bb.grenadeUrge + ef.grenade); if (bb.lastSeen == null) bb.lastSeen = pl.position(); }
            if ((ef.aggression > 0 || ef.grenade > 0 || ef.reinforce) && b.npc.getTarget() == null) b.npc.setTarget(pl); // провокация — заметили
            if (ef.push) { bb.pushOrder = true; bb.aggression = Math.min(1f, bb.aggression + 0.2f); }
            if (ef.evade && b.npc.distanceToSqr(pl) < 20 * 20) bb.suppression = 1f;   // «граната!» — все в укрытие
            if (ef.ceasefire > 0) { bb.ceasefireFor = pl.getUUID(); bb.ceasefireUntil = now + ef.ceasefire; }
            if (ef.calm && b.npc.getTarget() == pl) { b.npc.setTarget(null); bb.aggression = -0.5f; }
            if (ef.surrenderCheck) {
                // мораль: здоровье, одиночество, подавление, злость
                float hp = b.npc.getHealth() / b.npc.getMaxHealth();
                float morale = hp + bb.allies * 0.25f - bb.suppression * 0.4f + bb.aggression * 0.3f - (bb.enemies - 1) * 0.15f;
                if (morale < 0.45f * bb.persona.surrender && b.npc.getTarget() == pl) {
                    bb.mood = Blackboard.Mood.SURRENDER; bb.moodUntil = now + 600; anyAgreed = true;
                } else { bb.aggression = Math.min(1f, bb.aggression + 0.2f); anyRefused = true; }
            }
        }
        if (ef.reinforce) {                                           // подмога: союзники первого услышавшего
            NpcEntity caller = heard.get(0).npc;
            for (NpcEntity o : caller.level().getEntitiesOfClass(NpcEntity.class, caller.getBoundingBox().inflate(c.reinforceRadius),
                    o -> o != caller && o.isAlive() && caller.isFriend(o) && o.getTarget() == null)) {
                o.setTarget(pl);
                Brain ob = Brain.of(o);
                if (ob != null) ob.bb.lastSeen = pl.position();
            }
            heard.get(0).shout("reinforce");
        }
        // ответ — от ближайшего
        Brain first = heard.get(0);
        List<String> lines = ef.surrenderCheck ? (anyAgreed ? rule.reply : anyRefused ? rule.replyRefuse : List.of()) : rule.reply;
        if (!lines.isEmpty()) first.say(lines.get(first.npc.getRandom().nextInt(lines.size())));
        if (AiConfig.debug) System.out.println("[stalnpc-ai] фраза '" + rule.id + "' от " + pl.getName().getString() + ", услышали " + heard.size());
    }

    // ---------------------------------------------------------------- значения по умолчанию
    static Config defaults() {
        Config c = new Config();
        c.shouts.put("grenade", List.of("Граната!", "Лови подарочек!", "Получай!"));
        c.shouts.put("grenade_seen", List.of("Граната! Ложись!", "Граната, в сторону!"));
        c.shouts.put("reload", List.of("Перезаряжаюсь!", "Прикройте, перезаряжаюсь!"));
        c.shouts.put("covering", List.of("Прикрываю!", "Давай, я прикрою!"));
        c.shouts.put("flank", List.of("Обхожу!", "Захожу с фланга!"));
        c.shouts.put("surrender", List.of("Не стреляй! Сдаюсь!", "Всё, всё, не стреляй!"));
        c.shouts.put("reinforce", List.of("Братва, сюда! Тут чужой!", "Все сюда!"));
        c.shouts.put("betrayal", List.of("Ах ты гад! Сдался, а сам стреляешь?!"));
        c.shouts.put("flash", List.of("Слепим!", "Светошумовая, глаза!", "Ослепляю!"));
        c.shouts.put("breach", List.of("Заходим!", "Пошли, пошли!", "Чистим комнату!"));
        c.shouts.put("frag_in", List.of("Граната в дверь!", "Лови в окно!", "Граната внутрь!"));
        c.shouts.put("ally_down", List.of("Минус один у нас!", "Братишку завалили!", "Сашку убили, гады!"));
        c.shouts.put("leader_down", List.of("Командира убили!", "Старшего положили! Что делать?!"));
        c.shouts.put("kill", List.of("Минус один!", "Готов.", "Отбегался."));
        c.shouts.put("panic", List.of("Мамочки!", "Я жить хочу!", "Не стреляйте, я ухожу!"));
        c.shouts.put("retreat", List.of("Отходим! Прикрываю!", "Назад, назад!"));
        c.shouts.put("medic", List.of("Держись, братишка, сейчас перевяжу!", "Не дёргайся, бинтую!"));
        c.shouts.put("ambush", List.of("Тихо… ждём.", "Пусть сам выйдет."));
        c.shouts.put("smoke", List.of("Дым!", "Ставлю дым!"));
        c.shouts.put("loot", List.of("Глянем, что у него было…", "Обыщу."));
        c.shouts.put("tripwire", List.of("Растяжку поставил, не наступите.", "Тут растяжка, обходите."));
        c.shouts.put("night", List.of("Темнеет. Все к костру.", "Ночуем тут."));
        c.shouts.put("idle", List.of("Тихо сегодня…", "Курить есть?", "Слышал, выброс скоро.", "Эх, сейчас бы горячего.",
                "Говорят, на Свалке опять стреляли.", "Не нравится мне эта тишина.", "Анекдот хочешь?", "Ноги гудят."));
        c.shouts.put("idle_reply", List.of("Угу.", "Не каркай.", "Держи.", "Давай без этого.", "Ага, слышал.", "Потом расскажешь."));
        c.shouts.put("he_reloads", List.of("Перезаряжается! Дави!", "Он пустой! Пошли!", "Магазин меняет, вперёд!"));
        c.shouts.put("he_heals", List.of("Бинтуется! Дожимай!", "Лечится, гад! Не дай ему!", "Он ранен, дави!"));
        c.shouts.put("heal", List.of("Прикройте, перевязываюсь!", "Зацепило… сейчас, бинт…", "Лечусь, прикрой!"));
        c.rules.add(rule("provocation", List.of("трус", "трусы", "слабак", "лох", "лохи", "выходи", "иди сюда", "кишка тонка"),
                e -> { e.aggression = 0.4f; e.grenade = 0.25f; }, List.of("Ну держись!", "Сейчас ты у меня попляшешь!", "Сам напросился!"), List.of()));
        c.rules.add(rule("threat", List.of("убью", "порву", "вам конец", "всех перебью", "re:(за)?валю (вас|всех)"),
                e -> { e.aggression = 0.25f; e.reinforce = true; }, List.of("Мужики, к бою!"), List.of()));
        c.rules.add(rule("surrender_demand", List.of("сдавайся", "сдавайтесь", "бросай оружие", "руки вверх", "оружие на землю"),
                e -> e.surrenderCheck = true, List.of("Не стреляй! Сдаюсь!", "Ладно, ладно, твоя взяла!"), List.of("Хрен тебе!", "Сам сдавайся!", "Мечтай!")));
        c.rules.add(rule("player_surrender", List.of("сдаюсь", "не стреляйте", "не стреляй", "я свой", "я с миром"),
                e -> e.ceasefire = 400, List.of("Руки чтоб я видел. Медленно...", "Стоять! Не дёргайся."), List.of()));
        c.rules.add(rule("retreat_bluff", List.of("отходим", "отступаем", "уходим", "сваливаем"),
                e -> e.push = true, List.of("Бегут! Дави их!"), List.of()));
        c.rules.add(rule("grenade_bluff", List.of("граната", "ложись", "лови гранату"),
                e -> e.evade = true, List.of(), List.of()));
        Rule code = rule("code_word", List.of("монолит велик", "слава монолиту"), e -> e.calm = true, List.of("Свой. Иди с миром, брат."), List.of());
        code.factions = List.of("monolith");
        c.rules.add(code);
        return c;
    }

    private static Rule rule(String id, List<String> match, java.util.function.Consumer<Effects> fx, List<String> reply, List<String> refuse) {
        Rule r = new Rule(); r.id = id; r.match = match; fx.accept(r.effects); r.reply = reply; r.replyRefuse = refuse; return r;
    }
}
