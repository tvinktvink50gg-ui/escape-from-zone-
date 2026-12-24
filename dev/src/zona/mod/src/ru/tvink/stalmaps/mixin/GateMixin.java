package ru.tvink.stalmaps.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import ru.tvink.stalmaps.SafeMap;

import java.util.HashMap;

/** Шлюз stalloot запоминает формы в обычном HashMap, а спрашивают их сразу несколько потоков прорисовки — игра падала рядом с гермодверью. Когда в loot поставят ConcurrentHashMap, это просто перестанет срабатывать (require = 0). */
@Mixin(targets = "ru.tvink.stalloot.gate.GateBlock", remap = false)
abstract class GateMixin {
    @Redirect(method = "<clinit>", at = @At(value = "NEW", target = "java/util/HashMap", remap = false), require = 0, remap = false)
    private static HashMap<Object, Object> stalmaps$safe() { return new SafeMap<>(); }
}
