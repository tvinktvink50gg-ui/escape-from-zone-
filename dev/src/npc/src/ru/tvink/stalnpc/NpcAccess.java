package ru.tvink.stalnpc;

/** Доступ к служебным полям НПС для пакета ai (они package-private в NpcEntity). */
public final class NpcAccess {
    private NpcAccess() {}
    public static int reloadLeft(NpcEntity n) { return n.reloadLeft; }
    public static void setReload(NpcEntity n, int t) { n.reloadLeft = t; }
    public static boolean stationary(NpcEntity n) { return n.stationary; }
    public static String squad(NpcEntity n) { return n.squad == null ? "" : n.squad; }
    public static boolean canEdit(net.minecraft.world.entity.player.Player p) { return NpcEntity.canEdit(p); }
    public static String faction(NpcEntity n) { return n.faction == null ? "" : n.faction; }
}
