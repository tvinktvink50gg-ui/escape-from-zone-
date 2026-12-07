package ru.tvink.stalflora;

/** Сколько света задерживает клетка дерева: кроны дают мягкую тень на землю и траву. */
public final class Shade {
    private Shade() {}
    private static byte[] cache;
    public static int light(int variant) {
        if (cache == null) {
            byte[] c = new byte[TreeData.NAMES.length];
            for (int i = 0; i < c.length; i++) {
                String n = TreeData.NAMES[i];
                c[i] = (byte) (n.startsWith("birch") || n.startsWith("pine") || n.startsWith("spruce") || n.startsWith("linden") ? 1 : 0);
            }
            cache = c;
        }
        return variant >= 0 && variant < cache.length ? cache[variant] : 0;
    }
    public static boolean sky(int variant) { return light(variant) == 0; }
}
