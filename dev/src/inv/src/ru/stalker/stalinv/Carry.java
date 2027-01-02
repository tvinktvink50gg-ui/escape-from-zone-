package ru.stalker.stalinv;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.network.NetworkEvent;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Supplier;

/**
 * Груз. До free кг не мешает; дальше чем больше, тем медленнее — плавно, к max кг минус atMax скорости;
 * сверх max: бегать нельзя, прыжок ниже, скорость падает круто (на max × crawl — почти стоит).
 * Костюм (экзоскелет) добавляет запас: max растёт на bonus, free — на 0,7 bonus.
 * Правила лежат в config/stalinv-sizes.json (carry, kg, bonus) и приходят игрокам с сервера вместе с размерами.
 */
public final class Carry {
    private Carry() {}
    static double free = 15, max = 45, atMax = 0.28, crawl = 1.6;
    static boolean on = true;
    private static final Map<String, Double> KG = new LinkedHashMap<>(), BONUS = new LinkedHashMap<>();
    /** вес пушек с пустым магазином, кг — как у настоящих */
    private static final String GUNS = "ak74m 3.6 akm 3.5 aks74u 2.9 an94 4.2 as_val 2.9 vss 3.2 aug 3.7 g36 3.6 hk416 3.6 l85a1 4.3 lr300 3.2 m4a1 3.2 scarh 3.9 scarl 3.5 sg550 4.1 groza 3.4 rpk16 4.7 "
            + "bizon 2.9 evo3 2.8 mp7 2.0 p90 2.9 ppsh 3.9 vector 2.9 vityaz 2.9 saiga 3.8 mossberg 3.4 r870 3.5 spas 4.3 usas 5.6 svd 4.4 sr25 4.9 g28 5.8 sv98 6.2 l96a1 6.6 "
            + "rpk 5.0 rpd 7.2 m249 7.6 pkp 8.7 mg42 11.6 gauss 9.5 sgauss 8.5 pm 0.8 tt33 0.9 usp 0.9 nagant 0.9 beretta 1.0 deagle 1.9";
    static {
        String[] g = GUNS.split(" "); for (int i = 0; i < g.length; i += 2) KG.put("gun:" + g[i], Double.parseDouble(g[i + 1]));
        // запас экзоскелетов и костюмов с рюкзаком
        String[] b = {"stalarts:exorust 25", "stalarts:exoscout 35", "stalarts:exo 45", "stalarts:dolgexo 45", "stalarts:freedomexo 45", "stalarts:mercexo 45", "stalarts:monolithexo 45", "stalarts:servoexo 60", "stalarts:strizh 50", "stalarts:apostol 50",
                "stalarts:bastion 55", "stalarts:exoheavy 45", "stalarts:exokremen 50", "stalarts:exomolot 50", "stalarts:exogranit 45", "stalarts:sxbandit 55", "stalarts:sxfreedom 55", "stalarts:sxduty 55", "stalarts:sxmerc 55", "stalarts:sxmil 60", "stalarts:sxmono 55", "stalarts:juggernaut 20",
                "stalmil:karkas 45", "stalmil:bastion 45", "stalmil:sci_guard_3 40",
                "stalarts:brodyaga 10", "stalarts:veter 8", "stalarts:veterheavy 8", "stalarts:zaryaheavy 8", "stalarts:milmedic 8", "stalarts:scifield 6", "stalarts:scibio 6", "stalmil:loner_5 8"};
        for (String s : b) { String[] q = s.split(" "); BONUS.put(q[0], Double.parseDouble(q[1])); }
    }

    // ------------------------------------------------------------------ правила
    static String key(ItemStack s) { return Sizes.isGun(s) ? "gun:" + Sizes.gunId(s) : String.valueOf(ForgeRegistries.ITEMS.getKey(s.getItem())); }
    /** вес из правил или null */
    static Double kg(ItemStack s) { return KG.get(key(s)); }
    public static double bonus(ItemStack suit) { Double b = suit.isEmpty() ? null : BONUS.get(key(suit)); return b != null ? b : suit.getItem() instanceof Sized z ? z.carry() : 0; }
    public static double bonus(Player p) { double b = 0; for (ItemStack s : p.getArmorSlots()) b += bonus(s); if (!p.level().isClientSide) b += bonus(Extra.get(p).getItem(Extra.RIG)) + bonus(Extra.get(p).getItem(Extra.PACK)); return b; }
    public static double max(double bonus) { return max + bonus; }
    public static double free(double bonus) { return Math.min(max(bonus) - 1, free + bonus * 0.7); }
    static boolean wearable(ItemStack s) { return LivingEntity.getEquipmentSlotForItem(s).isArmor() || Sizes.slot(s, "rig"); }

    /** на сколько медленнее (0…0,9) */
    public static double penalty(double kg, double bonus) {
        if (!on) return 0;
        double f = free(bonus), m = max(bonus);
        if (kg <= f) return 0;
        if (kg <= m) return atMax * Math.pow((kg - f) / (m - f), 1.35);
        return Math.min(0.9, atMax + (0.9 - atMax) * Math.min(1, (kg / m - 1) / (crawl - 1)));
    }

    /** дописать недостающее в файл и прочитать; true — файл надо сохранить */
    static boolean fill(JsonObject o) {
        boolean ch = false;
        if (!o.has("carry")) {
            JsonObject c = new JsonObject();
            c.addProperty("_info", "Груз, кг: до free не мешает, к max — медленнее на atMax (0.28 = 28%), сверх max нельзя бегать, на max*crawl почти стоит. on=false — выключить");
            c.addProperty("on", true); c.addProperty("free", free); c.addProperty("max", max); c.addProperty("atMax", atMax); c.addProperty("crawl", crawl); o.add("carry", c); ch = true;
        }
        if (!o.has("kg")) { o.addProperty("_kg", "Вес, кг: ид предмета или gun:<ид пушки>. Проще править в игре: рюкзак → «Размеры»"); JsonObject k = new JsonObject(); KG.forEach(k::addProperty); o.add("kg", k); ch = true; }
        if (!o.has("bonus")) { o.addProperty("_bonus", "Запас груза от костюма, кг (экзоскелеты)"); JsonObject k = new JsonObject(); BONUS.forEach(k::addProperty); o.add("bonus", k); ch = true; }
        return ch;
    }
    static void apply(JsonObject o) {
        if (o.has("carry")) {
            JsonObject c = o.getAsJsonObject("carry");
            on = !c.has("on") || c.get("on").getAsBoolean(); free = num(c, "free", free); max = Math.max(1, num(c, "max", max)); atMax = Mth.clamp(num(c, "atMax", atMax), 0, 0.85); crawl = Math.max(1.05, num(c, "crawl", crawl));
        }
        read(o, "kg", KG); read(o, "bonus", BONUS);
    }
    private static double num(JsonObject o, String k, double d) { return o.has(k) ? o.get(k).getAsDouble() : d; }
    private static void read(JsonObject o, String k, Map<String, Double> m) {
        if (!o.has(k)) return; if (m == BONUS) m.clear();                       // запас можно убрать, вес — только поменять
        for (Map.Entry<String, JsonElement> e : o.getAsJsonObject(k).entrySet()) try { m.put(e.getKey(), Math.max(0, e.getValue().getAsDouble())); } catch (Exception ignored) {}
    }
    /** правка из игры: вес предмета (what = kg) или запас костюма (bonus) */
    static void set(ItemStack s, boolean bonus, double v) {
        Sizes.edit(o -> { String k = bonus ? "bonus" : "kg"; if (!o.has(k)) o.add(k, new JsonObject()); if (bonus && v <= 0) o.getAsJsonObject(k).remove(key(s)); else o.getAsJsonObject(k).addProperty(key(s), Math.round(v * 100) / 100.0); });
    }

    // ------------------------------------------------------------------ сервер: раз в полсекунды
    record Load(float kg, float bonus) {
        Load(FriendlyByteBuf b) { this(b.readFloat(), b.readFloat()); }
        void enc(FriendlyByteBuf b) { b.writeFloat(kg); b.writeFloat(bonus); }
        void run(Supplier<NetworkEvent.Context> c) { var x = c.get(); x.enqueueWork(() -> mine = this); x.setPacketHandled(true); }
    }
    /** груз своего игрока на клиенте */
    static Load mine = new Load(0, 0);
    private static final Map<Player, Load> LAST = new WeakHashMap<>();

    static void tick(ServerPlayer p) {
        AttributeInstance sp = p.getAttribute(Attributes.MOVEMENT_SPEED);
        if (sp == null) return;
        boolean ghost = p.isCreative() || p.isSpectator();
        Load l = new Load(ghost ? 0 : (float) Weights.totalAll(p), (float) bonus(p)), o = LAST.get(p);
        double pen = Math.round(penalty(l.kg, l.bonus) * 200) / 200.0;
        AttributeModifier m = sp.getModifier(StalInv.WEIGHT_MOD);
        if (m == null ? pen > 0 : Math.abs(m.getAmount() + pen) > 1e-4) {
            if (m != null) sp.removeModifier(StalInv.WEIGHT_MOD);
            if (pen > 0) sp.addTransientModifier(new AttributeModifier(StalInv.WEIGHT_MOD, "stalinv overweight", -pen, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
        if (o == null || Math.abs(o.kg - l.kg) > 0.04f || o.bonus != l.bonus) {
            boolean was = o != null && o.kg > max(o.bonus), now = l.kg > max(l.bonus);
            if (now && !was) p.displayClientMessage(Component.literal("Перегруз: бежать не получится"), true);
            LAST.put(p, l);
            if (StalInv.NET.isRemotePresent(p.connection.connection)) StalInv.NET.send(PacketDistributor.PLAYER.with(() -> p), l);
        }
        if (l.kg > max(l.bonus) && p.isSprinting()) p.setSprinting(false);
    }
    static void forget(Player p) { LAST.remove(p); }

    /** перегруз: насколько (0 — нет, 1 — на 35% сверх предела) */
    static float over(Player p) {
        Load l = p.level().isClientSide ? mine : LAST.get(p);
        if (!on || l == null || p.isCreative() || p.isSpectator()) return 0;
        double m = max(l.bonus);
        return l.kg <= m ? 0 : (float) Math.min(1, 0.15 + (l.kg / m - 1) / 0.35);
    }
    static void jump(LivingEvent.LivingJumpEvent e) {
        if (!(e.getEntity() instanceof Player p) || p.level().isClientSide && !p.isLocalPlayer()) return;
        float o = over(p);
        if (o > 0) p.setDeltaMovement(p.getDeltaMovement().multiply(1, 1 - 0.38 * o, 1));
    }
}
