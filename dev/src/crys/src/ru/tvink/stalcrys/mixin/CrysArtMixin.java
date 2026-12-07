package ru.tvink.stalcrys.mixin;

import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Mutable;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.gen.Invoker;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalarts.Art;
import ru.tvink.stalcrys.Crys;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

@Mixin(value = Art.class, remap = false)
public abstract class CrysArtMixin {
    @Shadow(remap = false) @Final @Mutable private static Art[] $VALUES;

    @Invoker(value = "<init>", remap = false)
    public static Art stalcrys$create(String name, int ord, String id, String title, int color, int rarity, String lore) { throw new AssertionError(); }

    @Inject(method = "<clinit>", at = @At("TAIL"), remap = false)
    private static void stalcrys$add(CallbackInfo ci) {
        List<Art> l = new ArrayList<>(Arrays.asList($VALUES));
        Art g = stalcrys$create("GRAVI_CRYSTAL", l.size(), "gravi_crystal", "Гравитационный кристалл", 0x6A3FA0, 4,
                "Обсидиановый кристалл в кольцах искривлённой гравитации. Смягчает падения.");
        l.add(g);
        Art p = stalcrys$create("PSI_CRYSTAL", l.size(), "psi_crystal", "Пси-кристалл", 0xC060FF, 4,
                "Аметистовый кристалл, гасящий пси-излучение. Чуть обостряет зрение в темноте.");
        l.add(p);
        $VALUES = l.toArray(new Art[0]);
        Crys.GRAVI = g; Crys.PSI = p;
    }
}
