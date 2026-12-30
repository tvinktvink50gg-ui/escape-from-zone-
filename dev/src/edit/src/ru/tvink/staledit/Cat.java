package ru.tvink.staledit;

import com.google.gson.JsonObject;
import java.lang.reflect.Method;
import java.util.List;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/** Каталог построек (stalbuilder): исходников у нас нет, поэтому через отражение */
final class Cat {
    static Clip load(MinecraftServer s, String id) throws Exception {
        Class<?> c = Class.forName("ru.stalker.stalbuilder.Catalog"); Method m = c.getDeclaredMethod("template", MinecraftServer.class, String.class); m.setAccessible(true); StructureTemplate t = (StructureTemplate) m.invoke(null, s, id); if (t == null) return null;
        m = c.getDeclaredMethod("list", MinecraftServer.class); m.setAccessible(true); int y = -1; String n = id; for (Object e : (List<?>) m.invoke(null, s)) if (get(e, "id").equals(id)) { y = (int) get(e, "yoff"); n = (String) get(e, "name"); } return Clip.of(t.save(new CompoundTag()), y, n);
    }
    static Object get(Object o, String f) throws Exception { Method m = o.getClass().getDeclaredMethod(f); m.setAccessible(true); return m.invoke(o); }
}
