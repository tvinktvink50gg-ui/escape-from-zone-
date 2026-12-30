package ru.tvink.stalarmor;

import net.minecraft.world.item.ItemStack;
import ru.stalker.stalinv.Wear;

import java.util.function.Function;

/** Что с чем носить: у костюма может быть свой шлем с маской или своя броня; под забрало штурмового шлема противогаз не лезет. */
final class Rules implements Wear.Rule {
    /** забрало закрывает всё лицо, под ним помещается только балаклава */
    static boolean clash(ItemStack helmet, ItemStack mask) { return helmet.getItem() instanceof GearItem h && mask.getItem() instanceof GearItem m && StalArmor.CLOSED.contains(h.g.geo()) && !m.g.geo().equals("baff") && !m.g.geo().equals("hustka"); }

    @Override public Wear.Block test(String slot, ItemStack s, Function<String, ItemStack> on) {
        Looks.Look suit = Looks.of(on.apply("suit")); boolean own = suit != null && suit.sealed(), arm = suit != null && suit.vest() != null;
        switch (slot) {
            case "suit" -> {
                Looks.Look l = Looks.of(s); if (l == null) return null;
                if (l.sealed() && !on.apply("helmet").isEmpty()) return new Wear.Block("helmet", "у костюма свой шлем, сними шлем"); if (l.sealed() && !on.apply("mask").isEmpty()) return new Wear.Block("mask", "у костюма своя маска, сними маску");
                if (l.vest() != null && !on.apply("vest").isEmpty()) return new Wear.Block("vest", "у костюма своя броня, сними броник"); if (l.vest() != null && !on.apply("rig").isEmpty()) return new Wear.Block("rig", "у костюма своя броня, сними разгрузку");
            }
            case "helmet" -> { if (own) return new Wear.Block("suit", "шлем уже встроен в костюм"); if (clash(s, on.apply("mask"))) return new Wear.Block("mask", "маска не лезет под этот шлем"); }
            case "mask" -> { if (own) return new Wear.Block("suit", "маска уже встроена в костюм"); if (clash(on.apply("helmet"), s)) return new Wear.Block("helmet", "мешает шлем, он закрывает лицо"); }
            case "vest" -> { if (arm) return new Wear.Block("suit", "броня уже встроена в костюм"); }
            case "rig" -> { if (arm) return new Wear.Block("suit", "подсумки уже есть на костюме"); }
            default -> { }
        }
        return null;
    }
}
