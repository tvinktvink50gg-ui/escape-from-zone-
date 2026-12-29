package lt;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.GZIPOutputStream;
import net.minecraft.core.SectionPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.*;
import net.minecraft.world.level.chunk.*;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.common.Mod;

/** Свет и карты высот, посчитанные самой игрой, — в файл /tmp/light/<карта>.gz; light.py кладёт их в регионы карты. Участки — /tmp/light/areas.txt: имя, первый чанк X Z, сколько чанков по X и Z. */
@Mod("stallight") public class Light {
    static final int B = 14; static final Deque<int[]> Q = new ArrayDeque<>(); static final List<String> N = new ArrayList<>(); static DataOutputStream out; static int cur = -1, t, step, i, done; static int[] b; static long from = System.currentTimeMillis();
    public Light() { MinecraftForge.EVENT_BUS.addListener(Light::tick); }
    static void tick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return; ServerLevel l = e.getServer().overworld(); t++;
        try {
            if (t == 20) for (String s : Files.readAllLines(Path.of("/tmp/light/areas.txt"))) { String[] a = s.trim().split("\\s+"); if (a.length < 5) continue; int x = Integer.parseInt(a[1]), z = Integer.parseInt(a[2]), w = Integer.parseInt(a[3]), h = Integer.parseInt(a[4]); N.add(a[0]); for (int p = 0; p < h; p += B) for (int q = 0; q < w; q += B) Q.add(new int[]{N.size() - 1, x + q, z + p, Math.min(B, w - q), Math.min(B, h - p)}); }
            if (t < 40) return;
            if (step == 0) { if (Q.isEmpty()) { if (out != null) out.close(); System.out.println("LIGHT всё, чанков " + done + ", " + (System.currentTimeMillis() - from) / 1000 + " с"); e.getServer().halt(false); t = Integer.MIN_VALUE; return; } b = Q.poll(); i = 0; step = 1; for (int x = -1; x <= b[3]; x++) for (int z = -1; z <= b[4]; z++) l.setChunkForced(b[1] + x, b[2] + z, true); }
            else if (step == 1) { int w = b[3] + 2, n = w * (b[4] + 2); for (long s = System.nanoTime(); i < n && System.nanoTime() - s < 400_000_000L; i++) l.getChunk(b[1] - 1 + i % w, b[2] - 1 + i / w); if (i >= n) { step = 2; i = 0; } }
            else if (step == 2) { if (++i > 12) step = 3; }
            else {
                if (b[0] != cur) { if (out != null) out.close(); cur = b[0]; out = new DataOutputStream(new BufferedOutputStream(new GZIPOutputStream(new FileOutputStream("/tmp/light/" + N.get(cur) + ".gz")), 1 << 16)); }
                for (int z = 0; z < b[4]; z++) for (int x = 0; x < b[3]; x++) {
                    LevelChunk c = l.getChunk(b[1] + x, b[2] + z); if (!c.isLightCorrect()) System.out.println("LIGHT нет света " + c.getPos()); out.writeInt(c.getPos().x); out.writeInt(c.getPos().z); List<Map.Entry<Heightmap.Types, Heightmap>> H = new ArrayList<>(); for (var h : c.getHeightmaps()) if (ChunkStatus.FULL.heightmapsAfter().contains(h.getKey())) H.add(h);
                    out.writeByte(H.size()); for (var h : H) { out.writeUTF(h.getKey().getSerializationKey()); long[] a = h.getValue().getRawData(); out.writeInt(a.length); for (long v : a) out.writeLong(v); }
                    for (int y = -5; y <= 20; y++) { DataLayer bl = l.getLightEngine().getLayerListener(LightLayer.BLOCK).getDataLayerData(SectionPos.of(c.getPos(), y)), sk = l.getLightEngine().getLayerListener(LightLayer.SKY).getDataLayerData(SectionPos.of(c.getPos(), y)); boolean p = bl != null && !bl.isEmpty(), q = sk != null && !sk.isEmpty(); out.writeByte((p ? 1 : 0) | (q ? 2 : 0)); if (p) out.write(bl.getData()); if (q) out.write(sk.getData()); }
                    done++;
                }
                for (int x = -1; x <= b[3]; x++) for (int z = -1; z <= b[4]; z++) l.setChunkForced(b[1] + x, b[2] + z, false); step = 0; System.out.println("LIGHT " + N.get(cur) + " " + done + " " + (System.currentTimeMillis() - from) / 1000 + " с, ещё " + Q.size());
            }
        } catch (Throwable x) { x.printStackTrace(); e.getServer().halt(false); t = Integer.MIN_VALUE; }
    }
}
