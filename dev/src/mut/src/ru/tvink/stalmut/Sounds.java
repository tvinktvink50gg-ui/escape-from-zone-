package ru.tvink.stalmut;

import java.util.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.*;

/** Звуки: записи из STALKER Cubed (MIT, уже в сборке) и ванильные; что чему соответствует — assets/stalmut/sounds.json */
public final class Sounds {
    static final DeferredRegister<SoundEvent> REG = DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, StalMut.MODID); private static final Map<String, RegistryObject<SoundEvent>> MAP = new HashMap<>();
    static { for (Kind k : Kind.values()) for (String s : new String[]{"idle", "hurt", "death", "attack", "special"}) add(k.id + "." + s); for (String s : new String[]{"psi", "voices", "acid", "slam"}) add(s); }
    static void add(String n) { MAP.put(n, REG.register(n, () -> SoundEvent.createVariableRangeEvent(new ResourceLocation(StalMut.MODID, n)))); }
    public static SoundEvent get(Kind k, String s) { return MAP.get(k.id + "." + s).get(); } public static SoundEvent get(String s) { return MAP.get(s).get(); }
}
