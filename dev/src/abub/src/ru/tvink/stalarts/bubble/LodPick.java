package ru.tvink.stalarts.bubble;

import net.minecraft.world.item.ItemDisplayContext;

/** Упрощённая модель артефакта (LOD1) — на земле, в рамке, у других игроков; полная — только в своей руке. */
public final class LodPick {
    private LodPick() {}
    public static boolean low(ItemDisplayContext c) {
        return c == ItemDisplayContext.GUI || c == ItemDisplayContext.GROUND || c == ItemDisplayContext.FIXED
                || c == ItemDisplayContext.THIRD_PERSON_LEFT_HAND || c == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND || c == ItemDisplayContext.HEAD;
    }
}
