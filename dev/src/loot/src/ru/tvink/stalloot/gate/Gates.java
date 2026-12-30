package ru.tvink.stalloot.gate;

import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.item.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.*;
import ru.tvink.stalloot.LootMod;

/** Шлюзы: большие двери, которые открываются с пульта. Всё, что регистрируется, и времена движений */
public final class Gates {
    /** ширина, высота проёма, тиков на открытие; big/small — створки в стороны, vault — круглая на петле */
    public enum Kind {
        BIG(7, 5, 150), SMALL(5, 4, 130), VAULT(5, 5, 142); public final int w, h, time; public final String id = name().toLowerCase(Locale.ROOT); Kind(int w, int h, int t) { this.w = w; this.h = h; time = t; }
        public static Kind of(String s) { for (Kind k : values()) if (k.id.equals(s)) return k; return BIG; }
        // ---- кривые движения: t — тик от начала открытия (при закрытии идёт обратно)
        static float s(float x) { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); } static float e(float x) { x = Math.max(0, Math.min(1, x)); return x * x * x * (x * (x * 6 - 15) + 10); }
        /** поворот диска/штурвала, градусы */
        public float disc(float t) { return this == VAULT ? 720 * s((t - 4) / 32) : 180 * s((t - 8) / 22); }
        /** ход засовов, м */
        public float bolt(float t) { return this == VAULT ? .3f * s((t - 30) / 16) : .62f * s((t - 26) / 13); }
        /** створка: сдвиг в сторону, м */
        public float leaf(float t) { if (this == VAULT) return 0; float run = time - 58, k = (t - 50) / run, end = t > time - 8 ? .012f * (float) Math.sin((t - time + 8) * 1.3) * Math.max(0, (time - t) / 8) : 0; return .045f * s((t - 40) / 6) + (w / 2f - .045f) * e(k) + end; }
        /** круглая: отход вперёд, м, и поворот на петле, градусы */
        public float pop(float t) { return .12f * s((t - 46) / 9); } public float swing(float t) { return 104 * e((t - 56) / (time - 60f)); }
        public boolean pass(float t) { return this == VAULT ? t > 78 : t > 52; }
        /** угловые блоки круглого проёма */
        public boolean solid(int dx, int dy) { return Math.abs(dx) > w / 2 || dy >= h || this == VAULT && Math.abs(dx) == 2 && (dy == 0 || dy == 4); }
    }
    static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, LootMod.ID); static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, LootMod.ID); static final DeferredRegister<BlockEntityType<?>> BES = DeferredRegister.create(ForgeRegistries.BLOCK_ENTITY_TYPES, LootMod.ID); static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, LootMod.ID); static final DeferredRegister<SoundEvent> SND = DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, LootMod.ID);
    public static final RegistryObject<GateBlock> GATE = BLOCKS.register("gate", GateBlock::new); public static final RegistryObject<PanelBlock> PANEL = BLOCKS.register("gate_panel", PanelBlock::new);
    public static final Map<Kind, RegistryObject<Item>> ITEM = new EnumMap<>(Kind.class); static { for (Kind k : Kind.values()) ITEM.put(k, ITEMS.register("gate_" + k.id, () -> new GateItem(k))); } public static final RegistryObject<Item> PANEL_ITEM = ITEMS.register("gate_panel", () -> new BlockItem(PANEL.get(), new Item.Properties()));
    public static final RegistryObject<BlockEntityType<GateBE>> GATE_BE = BES.register("gate", () -> BlockEntityType.Builder.of(GateBE::new, GATE.get()).build(null)); public static final RegistryObject<BlockEntityType<PanelBE>> PANEL_BE = BES.register("gate_panel", () -> BlockEntityType.Builder.of(PanelBE::new, PANEL.get()).build(null));
    static final RegistryObject<CreativeModeTab> TAB = TABS.register("gates", () -> CreativeModeTab.builder().title(Component.literal("Шлюзы Зоны")).icon(() -> new ItemStack(ITEM.get(Kind.VAULT).get())).displayItems((p, o) -> { ITEM.values().forEach(i -> o.accept(i.get())); o.accept(PANEL_ITEM.get()); }).build());
    static final Map<String, RegistryObject<SoundEvent>> SOUNDS = new HashMap<>(); static { for (String s : new String[]{"door_handle", "door_metal", "door_wood", "lock_drop", "key_in", "key_turn", "lock_open", "card_swipe", "card_ok", "gate_deny", "gate_press", "gate_buzz", "gate_bolt", "gate_steam", "gate_move", "gate_move_small", "gate_swing", "gate_stop"}) SOUNDS.put(s, SND.register(s, () -> SoundEvent.createVariableRangeEvent(new ResourceLocation(LootMod.ID, s)))); }
    public static SoundEvent snd(String s) { return SOUNDS.get(s).get(); }
    public static void init(IEventBus b) { BLOCKS.register(b); ITEMS.register(b); BES.register(b); TABS.register(b); SND.register(b); net.minecraftforge.common.MinecraftForge.EVENT_BUS.register(Press.class); }

    /** место части: вправо от зрителя, который смотрит на лицевую сторону */
    public static BlockPos at(BlockPos core, Direction face, int dx, int dy) { return core.relative(face.getCounterClockWise(), dx).above(dy); }
}
