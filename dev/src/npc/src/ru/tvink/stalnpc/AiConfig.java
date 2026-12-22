package ru.tvink.stalnpc;

import net.minecraftforge.fml.loading.FMLPaths;

import java.io.Reader;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

/** Настройки боевого ИИ НПС. Хранятся в config/stalnpc-ai.properties, меняются из меню мода. */
public final class AiConfig {
    private AiConfig() {}

    public static float accuracy = 55;      // меткость, %
    public static float reaction = 0.25f;   // реакция, сек (снова увидел того же, кого потерял < 3 с назад, или идёт штурм — сразу)
    public static float range = 40;         // дальность боя, блоков
    public static boolean cover = true;     // искать укрытия
    public static boolean crouch = true;    // приседать
    public static float reposition = 7;     // смена позиции, сек
    public static float hideTime = 1.6f;    // сидеть в укрытии, сек
    public static float burst = 5;          // выстрелов в очереди
    public static float burstPause = 0.8f;  // пауза между очередями, сек
    public static boolean suppression = true; // ранение сбивает прицел и загоняет в укрытие
    public static float lead = 60;          // упреждение, %
    public static boolean coverAllies = true; // прикрывать союзников огнём
    public static float retreatHp = 25;     // отступать при здоровье ниже, %
    // --- оценка обстановки ---
    public static boolean assault = true;   // штурм при численном перевесе
    public static float squadRadius = 24;   // радиус оценки отряда, блоков
    public static float pushMin = 3;        // минимум НПС в отряде для штурма
    public static float pursuit = 40;       // радиус преследования при штурме, блоков
    public static float cautiousDist = 18;  // дистанция в осторожном бою, блоков
    public static boolean doors = true;     // открывать двери
    // --- тактика v2 (только в файле config/stalnpc-ai.properties) ---
    public static boolean grenades = true;  // бросать гранаты
    public static float grenadeCount = 2;   // гранат у НПС на бой
    public static float grenadeCooldown = 12; // пауза между бросками одного НПС, сек
    public static float grenadePower = 2.6f; // сила взрыва (ТНТ = 4)
    public static float grenadeFuse = 3.2f; // запал, сек
    public static boolean grenadeBreaksBlocks = false; // ломает ли граната блоки
    public static float grenadeMinDist = 7; // ближе не бросают (заденет самих)
    public static float grenadeMaxDist = 26; // дальше не добрасывают
    public static float thinkInterval = 5;  // как часто НПС «думает» (выбор действия), тиков
    public static float losInterval = 2;    // как часто проверять линию видимости, тиков
    public static float coverBudget = 3;    // поисков укрытия на весь сервер за тик
    public static float flankers = 50;      // доля фланговых в отряде, %
    public static boolean triggers = true;  // реакция на фразы в чате (config/stalnpc-triggers.json)
    public static boolean shout = true;     // НПС выкрикивают «Граната!», «Прикрой!» и т.п.
    public static boolean debug = false;    // писать решения ИИ в лог
    // --- территория и патруль (зоны отрядов: /stalnpc zone …) ---
    public static float leash = 32;         // радиус «дома» НПС без отрядной зоны, блоков (0 — без поводка)
    public static float leashChase = 12;    // на сколько можно выйти за границу зоны в бою, блоков
    public static float engage = 24;        // цели дальше границы+leashChase на столько — не берут и бросают, блоков
    public static float patrolPause = 5;    // стоянка на точке патруля, сек
    public static float patrolSpeed = 0.7f; // скорость патруля (1 — обычный шаг НПС)
    // --- восприятие (как в Tarkov) ---
    public static float memory = 90;        // сколько помнят врага на своей территории после последнего контакта, сек
    public static float memoryOut = 20;     // … за её пределами, сек
    public static float fov = 150;          // угол зрения, градусов (сбоку и сзади замечают в 6–7 раз медленнее)
    public static float detect = 100;       // скорость обнаружения, %
    public static boolean hearing = true;   // слышат шаги и выстрелы
    public static float hearWalk = 8;       // слышно шаги, блоков
    public static float hearSprint = 16;    // слышно бег, блоков
    public static float hearShot = 64;      // слышно выстрел, блоков
    // --- характеры, мораль, A-Life ---
    public static boolean personas = true;  // у НПС разные характеры (ветеран, новичок, трус, отморозок, осторожный, фанатик)
    public static boolean morale = true;    // мораль отряда: потери → отход перекатами, паника; победы → наглеют
    public static boolean tripwires = true; // отряды ставят растяжки на точках патруля
    public static int tripwireMax = 2;      // растяжек на отряд
    public static boolean loot = true;      // после боя осматривают тела
    public static boolean nightCamp = true; // ночью отряд идёт на ночлег (точка в меню зоны)
    public static boolean chatter = true;   // переговариваются в патруле и у костра
    public static boolean fightMutants = true;  // сами бьются с мутантами и враждебными мобами
    public static boolean fightFactions = true; // сами бьются с НПС враждебных фракций
    public static float anomalyAvoid = 2.5f; // обходить аномалии stalarts на столько блоков (0 — не обходить)
    // --- честность и читаемость боя ---
    public static int attackSlots = 2;      // сколько НПС одновременно прицельно бьют по одному игроку (остальные давят огнём, обходят)
    public static boolean friendlyFire = false; // false — не стреляют, если на линии огня свой (шаг в сторону)
    public static float nearMiss = 3;       // пуля прошла ближе стольких блоков — «под огнём» (0 — только попадания)
    public static boolean tacticalReload = true; // меняют неполный магазин, когда врага не видно
    // --- штурм помещений ---
    public static boolean breach = true;    // заходить за врагом в помещение (сначала граната)
    public static int flashbangs = 1;       // светошумовых у НПС на бой
    public static float breachFlash = 0.5f; // шанс, что в помещение кинут светошумовую, а не Ф-1 (0..1)
    public static float flashRadius = 14;   // радиус ослепления светошумовой, блоков
    public static float flashFuse = 1.6f;   // запал светошумовой, сек
    // --- лечение в бою ---
    public static int medkits = 2;          // аптечек у НПС на бой (пополняются через 5 мин без боя)
    public static float healAmount = 10;    // сколько здоровья даёт аптечка
    public static float healHp = 50;        // лечиться, если здоровья меньше, %
    public static int healTicks = 60;       // сколько длится лечение, тиков (20 = 1 с); получил урон — сбивается

    // --- хардкор (как в Escape From Tarkov) ---
    public static int difficulty = 2;       // 1 — обычный (поблажки игроку), 2 — хардкор, 3 — кошмар
    public static boolean wounds = true;    // ранения по частям тела: хромота, сбитый прицел, кровотечение и бинт
    public static boolean punish = true;    // слышат перезарядку и лечение игрока и давят в этот момент
    public static float hearReload = 14;    // на сколько слышно перезарядку, лечение, дверь, блоков
    public static float sniperDist = 28;    // снайпер не подпускает врага ближе, блоков
    public static float runSpeed = 1.17f;   // самый быстрый бег НПС в бою (1,17 ≈ 5,4 блока/с — чуть медленнее бегущего игрока)
    public static boolean foliage = true;   // трава и кусты прячут присевшего
    public static boolean hard() { return difficulty >= 2; }

    private static boolean loaded;

    static Path file() { return FMLPaths.CONFIGDIR.get().resolve("stalnpc-ai.properties"); }

    public static void ensure() { if (!loaded) load(); }

    public static void load() {
        loaded = true;
        Properties p = new Properties();
        try (Reader r = Files.newBufferedReader(file())) { p.load(r); } catch (Exception ignored) { p.clear(); }
        accuracy = f(p, "accuracy", accuracy, 5, 100);
        reaction = f(p, "reaction", reaction, 0, 3);
        range = f(p, "range", range, 8, 96);
        cover = b(p, "cover", cover);
        crouch = b(p, "crouch", crouch);
        reposition = f(p, "reposition", reposition, 2, 30);
        hideTime = f(p, "hideTime", hideTime, 0.3f, 6);
        burst = f(p, "burst", burst, 1, 30);
        burstPause = f(p, "burstPause", burstPause, 0.1f, 4);
        suppression = b(p, "suppression", suppression);
        lead = f(p, "lead", lead, 0, 100);
        coverAllies = b(p, "coverAllies", coverAllies);
        retreatHp = f(p, "retreatHp", retreatHp, 0, 90);
        assault = b(p, "assault", assault);
        squadRadius = f(p, "squadRadius", squadRadius, 8, 64);
        pushMin = f(p, "pushMin", pushMin, 2, 10);
        pursuit = f(p, "pursuit", pursuit, 10, 96);
        cautiousDist = f(p, "cautiousDist", cautiousDist, 6, 48);
        doors = b(p, "doors", doors);
        grenades = b(p, "grenades", grenades);
        grenadeCount = f(p, "grenadeCount", grenadeCount, 0, 10);
        grenadeCooldown = f(p, "grenadeCooldown", grenadeCooldown, 2, 120);
        grenadePower = f(p, "grenadePower", grenadePower, 0.5f, 6);
        grenadeFuse = f(p, "grenadeFuse", grenadeFuse, 1, 8);
        grenadeBreaksBlocks = b(p, "grenadeBreaksBlocks", grenadeBreaksBlocks);
        grenadeMinDist = f(p, "grenadeMinDist", grenadeMinDist, 4, 20);
        grenadeMaxDist = f(p, "grenadeMaxDist", grenadeMaxDist, 8, 40);
        thinkInterval = f(p, "thinkInterval", thinkInterval, 1, 40);
        losInterval = f(p, "losInterval", losInterval, 1, 20);
        coverBudget = f(p, "coverBudget", coverBudget, 1, 50);
        flankers = f(p, "flankers", flankers, 0, 100);
        triggers = b(p, "triggers", triggers);
        shout = b(p, "shout", shout);
        debug = b(p, "debug", debug);
        leash = f(p, "leash", leash, 0, 256);
        leashChase = f(p, "leashChase", leashChase, 0, 64);
        engage = f(p, "engage", engage, 4, 96);
        patrolPause = f(p, "patrolPause", patrolPause, 0, 60);
        patrolSpeed = f(p, "patrolSpeed", patrolSpeed, 0.3f, 1.5f);
        memory = f(p, "memory", memory, 5, 600);
        memoryOut = f(p, "memoryOut", memoryOut, 3, 300);
        fov = f(p, "fov", fov, 60, 360);
        detect = f(p, "detect", detect, 10, 500);
        hearing = b(p, "hearing", hearing);
        hearWalk = f(p, "hearWalk", hearWalk, 0, 32);
        hearSprint = f(p, "hearSprint", hearSprint, 0, 48);
        hearShot = f(p, "hearShot", hearShot, 0, 160);
        personas = b(p, "personas", personas); morale = b(p, "morale", morale);
        tripwires = b(p, "tripwires", tripwires);
        tripwireMax = (int) f(p, "tripwireMax", tripwireMax, 0, 10); loot = b(p, "loot", loot);
        nightCamp = b(p, "nightCamp", nightCamp); chatter = b(p, "chatter", chatter);
        fightMutants = b(p, "fightMutants", fightMutants); fightFactions = b(p, "fightFactions", fightFactions);
        anomalyAvoid = f(p, "anomalyAvoid", anomalyAvoid, 0, 8);
        attackSlots = (int) f(p, "attackSlots", attackSlots, 1, 20); friendlyFire = b(p, "friendlyFire", friendlyFire);
        nearMiss = f(p, "nearMiss", nearMiss, 0, 8); tacticalReload = b(p, "tacticalReload", tacticalReload);
        breach = b(p, "breach", breach);
        flashbangs = (int) f(p, "flashbangs", flashbangs, 0, 10);
        breachFlash = f(p, "breachFlash", breachFlash, 0, 1);
        flashRadius = f(p, "flashRadius", flashRadius, 4, 32);
        flashFuse = f(p, "flashFuse", flashFuse, 0.5f, 5);
        medkits = (int) f(p, "medkits", medkits, 0, 20);
        healAmount = f(p, "healAmount", healAmount, 1, 100);
        healHp = f(p, "healHp", healHp, 5, 95);
        healTicks = (int) f(p, "healTicks", healTicks, 10, 400);
        difficulty = (int) f(p, "difficulty", difficulty, 1, 3); wounds = b(p, "wounds", wounds); punish = b(p, "punish", punish);
        hearReload = f(p, "hearReload", hearReload, 0, 48); foliage = b(p, "foliage", foliage);
        runSpeed = f(p, "runSpeed", runSpeed, 0.8f, 1.6f);
        sniperDist = f(p, "sniperDist", sniperDist, 10, 60);
        int ver = (int) f(p, "cfgVersion", 1, 1, 100);
        if (ver < 3) {                          // v3: хардкор — старые значения по умолчанию заменить, изменённые руками не трогать
            if (attackSlots == 2) attackSlots = 4;
            if (hearWalk == 8) hearWalk = 11;
            if (hearSprint == 16) hearSprint = 24;
            if (hearShot == 64) hearShot = 96;
            if (range == 40) range = 56;
            if (reposition == 7) reposition = 6;
        }
        if (ver < 2) {                          // v2: быстрее реакция и проверка видимости (старые 0,6 с / 3 тика — заменить)
            if (reaction >= 0.6f) reaction = 0.25f;
            if (losInterval >= 3) losInterval = 2;
        }
        if (ver < 3 || p.getProperty("grenades") == null || p.getProperty("leash") == null || p.getProperty("memory") == null || p.getProperty("medkits") == null || p.getProperty("breach") == null || p.getProperty("personas") == null || p.getProperty("attackSlots") == null || p.getProperty("sniperDist") == null || p.getProperty("runSpeed") == null || p.getProperty("smokes") != null) save();   // старый файл — дописать новые ключи
    }

    public static void save() {
        Properties p = new Properties();
        p.setProperty("cfgVersion", "3");
        p.setProperty("difficulty", "" + difficulty); p.setProperty("wounds", "" + wounds); p.setProperty("punish", "" + punish);
        p.setProperty("hearReload", "" + hearReload); p.setProperty("foliage", "" + foliage); p.setProperty("sniperDist", "" + sniperDist); p.setProperty("runSpeed", "" + runSpeed);
        p.setProperty("accuracy", "" + accuracy); p.setProperty("reaction", "" + reaction); p.setProperty("range", "" + range);
        p.setProperty("cover", "" + cover); p.setProperty("crouch", "" + crouch); p.setProperty("reposition", "" + reposition);
        p.setProperty("hideTime", "" + hideTime); p.setProperty("burst", "" + burst); p.setProperty("burstPause", "" + burstPause);
        p.setProperty("suppression", "" + suppression); p.setProperty("lead", "" + lead); p.setProperty("coverAllies", "" + coverAllies);
        p.setProperty("retreatHp", "" + retreatHp);
        p.setProperty("assault", "" + assault); p.setProperty("squadRadius", "" + squadRadius); p.setProperty("pushMin", "" + pushMin);
        p.setProperty("pursuit", "" + pursuit); p.setProperty("cautiousDist", "" + cautiousDist); p.setProperty("doors", "" + doors);
        p.setProperty("grenades", "" + grenades); p.setProperty("grenadeCount", "" + grenadeCount); p.setProperty("grenadeCooldown", "" + grenadeCooldown);
        p.setProperty("grenadePower", "" + grenadePower); p.setProperty("grenadeFuse", "" + grenadeFuse); p.setProperty("grenadeBreaksBlocks", "" + grenadeBreaksBlocks);
        p.setProperty("grenadeMinDist", "" + grenadeMinDist); p.setProperty("grenadeMaxDist", "" + grenadeMaxDist);
        p.setProperty("thinkInterval", "" + thinkInterval); p.setProperty("losInterval", "" + losInterval); p.setProperty("coverBudget", "" + coverBudget);
        p.setProperty("flankers", "" + flankers); p.setProperty("triggers", "" + triggers); p.setProperty("shout", "" + shout); p.setProperty("debug", "" + debug);
        p.setProperty("leash", "" + leash); p.setProperty("leashChase", "" + leashChase); p.setProperty("engage", "" + engage);
        p.setProperty("patrolPause", "" + patrolPause); p.setProperty("patrolSpeed", "" + patrolSpeed);
        p.setProperty("memory", "" + memory); p.setProperty("memoryOut", "" + memoryOut); p.setProperty("fov", "" + fov);
        p.setProperty("detect", "" + detect); p.setProperty("hearing", "" + hearing); p.setProperty("hearWalk", "" + hearWalk);
        p.setProperty("hearSprint", "" + hearSprint); p.setProperty("hearShot", "" + hearShot);
        p.setProperty("personas", "" + personas); p.setProperty("morale", "" + morale);
        p.setProperty("tripwires", "" + tripwires); p.setProperty("tripwireMax", "" + tripwireMax); p.setProperty("loot", "" + loot);
        p.setProperty("nightCamp", "" + nightCamp); p.setProperty("chatter", "" + chatter);
        p.setProperty("fightMutants", "" + fightMutants); p.setProperty("fightFactions", "" + fightFactions);
        p.setProperty("anomalyAvoid", "" + anomalyAvoid);
        p.setProperty("attackSlots", "" + attackSlots); p.setProperty("friendlyFire", "" + friendlyFire);
        p.setProperty("nearMiss", "" + nearMiss); p.setProperty("tacticalReload", "" + tacticalReload);
        p.setProperty("breach", "" + breach); p.setProperty("flashbangs", "" + flashbangs); p.setProperty("breachFlash", "" + breachFlash);
        p.setProperty("flashRadius", "" + flashRadius); p.setProperty("flashFuse", "" + flashFuse);
        p.setProperty("medkits", "" + medkits); p.setProperty("healAmount", "" + healAmount);
        p.setProperty("healHp", "" + healHp); p.setProperty("healTicks", "" + healTicks);
        try (Writer w = Files.newBufferedWriter(file())) { p.store(w, "StalNPC: настройки боевого ИИ (меняются в меню мода)"); } catch (Exception ignored) {}
    }

    private static float f(Properties p, String k, float d, float lo, float hi) {
        try { return Math.max(lo, Math.min(hi, Float.parseFloat(p.getProperty(k)))); } catch (Exception e) { return d; }
    }
    private static boolean b(Properties p, String k, boolean d) {
        String v = p.getProperty(k); return v == null ? d : Boolean.parseBoolean(v);
    }
}
