package ru.tvink.stalraid;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.*;

public final class Sfx {
    static final DeferredRegister<SoundEvent> REG = DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, StalRaid.ID); static RegistryObject<SoundEvent> s(String n) { return REG.register(n, () -> SoundEvent.createVariableRangeEvent(new ResourceLocation(StalRaid.ID, n))); }
    public static final RegistryObject<SoundEvent> SIREN = s("siren"), HELI = s("heli"), RUMBLE = s("rumble");
}
