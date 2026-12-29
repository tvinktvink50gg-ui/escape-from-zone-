package ru.tvink.staldecor;

import java.util.*;
import net.minecraft.world.level.chunk.*;

/** Только что прочитанные чистые чанки: первые секунды движок света «сообщает об изменениях», хотя просто принял готовый свет из файла. */
public final class Fresh {
    private static final Map<ChunkAccess, Long> M = Collections.synchronizedMap(new WeakHashMap<>());
    private static final long T = 5_000_000_000L;
    public static void read(ImposterProtoChunk i) { i.setUnsaved(false); M.put(i.getWrapped(), System.nanoTime()); }
    /** свет поменялся: считать ли чанк изменённым */
    public static boolean dirty(ChunkAccess c) { if (c instanceof ImposterProtoChunk i) c = i.getWrapped(); Long t = M.get(c); if (t == null) return true; if (System.nanoTime() - t < T) return false; M.remove(c); return true; }
}
