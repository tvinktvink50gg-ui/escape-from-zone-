package ru.stalker.stalinv;

/** Предмет сам знает свой размер в клетках; громоздкий нельзя взять в руки — только в рюкзак, на полку или на землю */
public interface Sized { int[] cells(); default boolean bulky() { return true; } /** во сколько раз увеличить значок, чтобы заполнил свои клетки */ default float fit() { return 1; } /** вес, кг */ default double kg() { int[] v = cells(); return .15 + v[0] * v[1] * .4; } /** ячейка снаряжения: "vest" — броник, "helmet" — шлем, "mask" — маска, "grenade" — граната, "" — никуда */ default String slot() { return ""; } /** строки для вкладки «Состояние»: название, значение */ default String[][] info(net.minecraft.world.item.ItemStack s) { return new String[0][]; } }
