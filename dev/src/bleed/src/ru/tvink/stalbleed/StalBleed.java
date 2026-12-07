package ru.tvink.stalbleed;

import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.BuildCreativeModeTabContentsEvent;
import net.minecraftforge.event.entity.living.LivingEntityUseItemEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.player.ItemTooltipEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

/** Кровотечение в стиле S.T.A.L.K.E.R.: от ранений, лечится бинтом; медицина — в своей вкладке. */
@Mod("stalbleed")
public class StalBleed {
    static final DeferredRegister<MobEffect> EFFECTS = DeferredRegister.create(ForgeRegistries.MOB_EFFECTS, "stalbleed");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalbleed");
    public static final RegistryObject<MobEffect> BLEEDING = EFFECTS.register("bleeding", Bleeding::new);
    static final List<String> MED = List.of("bandage", "medkit", "army_medkit", "science_medkit", "antirad", "antidote", "psy_block");
    static final Set<String> STOP = Set.of("bandage", "army_medkit", "science_medkit");   // полностью останавливают
    static final Random RND = new Random();

    static Item med(String id) { return ForgeRegistries.ITEMS.getValue(new ResourceLocation("stalarts", id)); }

    static CreativeModeTab.Builder builder() {   // CreativeModeTab.builder() добавляет Forge — в ванильных классах её нет
        try { return (CreativeModeTab.Builder) CreativeModeTab.class.getMethod("builder").invoke(null); }
        catch (Exception ex) { throw new RuntimeException(ex); }
    }

    public static final RegistryObject<CreativeModeTab> TAB = TABS.register("medicine", () -> builder()
            .title(Component.literal("Медицина Зоны"))
            .icon(() -> { Item i = med("bandage"); return i == null ? ItemStack.EMPTY : new ItemStack(i); })
            .displayItems((p, out) -> { for (String id : MED) { Item i = med(id); if (i != null) out.accept(new ItemStack(i)); } })
            .build());

    public StalBleed() {
        IEventBus mod = FMLJavaModLoadingContext.get().getModEventBus();
        EFFECTS.register(mod); TABS.register(mod);
        mod.addListener(StalBleed::tabs);
        MinecraftForge.EVENT_BUS.addListener(StalBleed::hurt);
        MinecraftForge.EVENT_BUS.addListener(StalBleed::used);
        MinecraftForge.EVENT_BUS.addListener(StalBleed::tooltip);
    }

    /** Убираем медицину из вкладок мода артефактов. */
    static void tabs(BuildCreativeModeTabContentsEvent e) {
        if (!e.getTabKey().location().getNamespace().equals("stalarts")) return;
        List<ItemStack> rm = new ArrayList<>();
        @SuppressWarnings({"unchecked", "rawtypes"}) Iterable<Map.Entry<ItemStack, Object>> it = (Iterable) e.getEntries();
        for (Map.Entry<ItemStack, Object> en : it) {
            ResourceLocation k = ForgeRegistries.ITEMS.getKey(en.getKey().getItem());
            if (k != null && k.getNamespace().equals("stalarts") && MED.contains(k.getPath())) rm.add(en.getKey());
        }
        for (ItemStack s : rm) e.getEntries().remove(s);
    }

    /** Ранение от моба, выстрела или взрыва может открыть кровотечение. */
    static void hurt(LivingHurtEvent e) {
        if (!(e.getEntity() instanceof ServerPlayer p) || p.isCreative() || p.isSpectator()) return;
        DamageSource s = e.getSource(); float dmg = e.getAmount();
        boolean wound = s.getEntity() != null || s.getDirectEntity() != null || s.is(DamageTypeTags.IS_EXPLOSION) || s.is(DamageTypeTags.IS_PROJECTILE);
        if (!wound || dmg < 1.5f) return;
        if (RND.nextFloat() > Math.min(0.85f, 0.12f + dmg * 0.06f)) return;
        int amp = dmg < 4 ? 0 : dmg < 8 ? 1 : 2;
        MobEffectInstance cur = p.getEffect(BLEEDING.get());
        if (cur != null) amp = Math.min(2, Math.max(amp, cur.getAmplifier() + 1));
        p.addEffect(new MobEffectInstance(BLEEDING.get(), duration(amp), amp, false, true, true));
    }

    static int duration(int amp) { return amp == 0 ? 45 * 20 : amp == 1 ? 3 * 60 * 20 : MobEffectInstance.INFINITE_DURATION; }

    /** Бинт и армейская/научная аптечка останавливают кровотечение, обычная — ослабляет. */
    static void used(LivingEntityUseItemEvent.Finish e) {
        LivingEntity le = e.getEntity();
        if (le.level().isClientSide) return;
        ResourceLocation k = ForgeRegistries.ITEMS.getKey(e.getItem().getItem());
        if (k == null || !k.getNamespace().equals("stalarts")) return;
        MobEffectInstance cur = le.getEffect(BLEEDING.get());
        if (cur == null) return;
        if (STOP.contains(k.getPath())) {
            le.removeEffect(BLEEDING.get());
            if (le instanceof Player p) p.displayClientMessage(Component.literal("Кровотечение остановлено").withStyle(ChatFormatting.GREEN), true);
        } else if (k.getPath().equals("medkit")) {
            le.removeEffect(BLEEDING.get());
            if (cur.getAmplifier() > 0) le.addEffect(new MobEffectInstance(BLEEDING.get(), duration(cur.getAmplifier() - 1), cur.getAmplifier() - 1, false, true, true));
            if (le instanceof Player p) p.displayClientMessage(Component.literal(cur.getAmplifier() > 0 ? "Кровотечение ослабло — нужен бинт" : "Кровотечение остановлено").withStyle(ChatFormatting.YELLOW), true);
        }
    }

    static void tooltip(ItemTooltipEvent e) {
        ResourceLocation k = ForgeRegistries.ITEMS.getKey(e.getItemStack().getItem());
        if (k == null || !k.getNamespace().equals("stalarts")) return;
        if (STOP.contains(k.getPath())) e.getToolTip().add(Component.literal("Останавливает кровотечение").withStyle(ChatFormatting.RED));
        else if (k.getPath().equals("medkit")) e.getToolTip().add(Component.literal("Ослабляет кровотечение").withStyle(ChatFormatting.GOLD));
    }

    /** Эффект: каждые несколько секунд отнимает здоровье, сильнее — чаще. Молоко не лечит. */
    public static class Bleeding extends MobEffect {
        public Bleeding() { super(MobEffectCategory.HARMFUL, 0x9A0E0E); }
        @Override public boolean isDurationEffectTick(int duration, int amp) { return true; }
        @Override public void applyEffectTick(LivingEntity e, int amp) {
            if (e.level().isClientSide) return;
            int every = amp >= 2 ? 30 : amp == 1 ? 50 : 80;
            if (e.tickCount % every != 0) return;
            if (e instanceof Player p && (p.isCreative() || p.isSpectator())) return;
            e.hurt(e.damageSources().generic(), 1.0f);
        }
        public List<ItemStack> getCurativeItems() { return new ArrayList<>(); }
    }
}
