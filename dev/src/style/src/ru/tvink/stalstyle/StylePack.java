package ru.tvink.stalstyle;
import com.google.gson.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.*;
import net.minecraft.server.packs.metadata.MetadataSectionSerializer;
import net.minecraft.server.packs.metadata.pack.PackMetadataSection;
import net.minecraft.server.packs.resources.IoSupplier;
import net.minecraftforge.fml.ModList;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.stream.Stream;
/** Всегда включённый набор ресурсов: готовые файлы из /stylepack + на лету перекрашенный декор модов + полотна стен */
public final class StylePack implements PackResources {
    static final String ID = "stalstyle";
    static final String[] DECOR = {"sbm", "zcraft_decorations", "tarkovdayz", "doomsday_decoration", "stalinterior", "stalunder", "stalhouse"};
    final Map<ResourceLocation, IoSupplier<InputStream>> files = new TreeMap<>(); final Set<String> ns = new HashSet<>();
    static Path mod(String id, String... p) { var f = ModList.get().getModFileById(id); return f == null ? null : f.getFile().findResource(p); }
    StylePack() {
        Cfg.load(); long t = System.nanoTime(); int st = 0, dec = 0, sp = 0;
        if (Cfg.decor) for (String m : DECOR) {
          for (String d : new String[]{"block", "item"}) {
            Path r = mod(m, "assets", m, "textures", d); if (r == null || !Files.isDirectory(r)) continue; boolean item = d.equals("item");
            try (Stream<Path> s = Files.walk(r)) { for (Path p : (Iterable<Path>) s::iterator) { String n = r.relativize(p).toString().replace('\\', '/'); if (!n.endsWith(".png") || Files.exists(p.resolveSibling(p.getFileName() + ".mcmeta"))) continue;
                ResourceLocation k = ResourceLocation.tryParse(m + ":textures/" + d + "/" + n); if (k == null) continue; put(k, () -> make(p, k.toString(), item)); dec++; } } catch (IOException e) { StalStyle.LOG.warn("декор {}: {}", m, e.toString()); } }
        }
        int big = 0;
        for (var mi : ModList.get().getModFiles()) { String m = mi.moduleName(); for (var im : mi.getMods()) { String id = im.getModId(); if (id.equals("minecraft") || id.equals("forge") || id.equals(ID)) continue; for (String d : new String[]{"block", "item"}) {
            Path q = mod(id, "assets", id, "textures", d); if (q == null || !Files.isDirectory(q)) continue;
            try (Stream<Path> s = Files.walk(q)) { for (Path p : (Iterable<Path>) s::iterator) { String n = q.relativize(p).toString().replace('\\', '/'); if (!n.endsWith(".png")) continue; ResourceLocation k = ResourceLocation.tryParse(id + ":textures/" + d + "/" + n); if (k == null || files.containsKey(k)) continue;
                int[] z = size(p); int lim = id.equals("stalarts") && d.equals("item") || id.equals("stalkercubedr") ? 256 : 512; if (z == null || z[0] <= lim || z[0] != z[1] || z[0] % 256 != 0 || Files.exists(p.resolveSibling(p.getFileName() + ".mcmeta"))) continue; put(k, () -> { try (InputStream in = Files.newInputStream(p)) { byte[] b = Grade.cap(in, lim); return b == null ? Files.newInputStream(p) : new ByteArrayInputStream(b); } }); big++; } } catch (IOException e) { }
        } } }
        for (String d : new String[]{"blocks", "item"}) { Path q = mod("sbm", "assets", "sbm", "textures", d); if (q == null || !Files.isDirectory(q)) continue;      // у SBM есть ещё папка blocks: картинки 280…1161 точек → 256, иначе атлас не помещается в 16384
            try (Stream<Path> s = Files.walk(q)) { for (Path p : (Iterable<Path>) s::iterator) { String n = q.relativize(p).toString().replace('\\', '/'); int[] z = n.endsWith(".png") ? size(p) : null; if (z == null || z[0] <= 256 || z[0] != z[1] || Files.exists(p.resolveSibling(p.getFileName() + ".mcmeta"))) continue; ResourceLocation k = ResourceLocation.tryParse("sbm:textures/" + d + "/" + n); if (k == null) continue;
                put(k, () -> { try (InputStream in = Files.newInputStream(p)) { byte[] b = Grade.fit(in, 256); return b == null ? Files.newInputStream(p) : new ByteArrayInputStream(b); } }); big++; } } catch (IOException e) { } }
        Path r = mod(ID, "stylepack", "assets");
        if (r != null) try (Stream<Path> s = Files.walk(r)) { for (Path p : (Iterable<Path>) s::iterator) { if (!Files.isRegularFile(p)) continue; String n = r.relativize(p).toString().replace('\\', '/'); int i = n.indexOf('/'); if (n.startsWith("stalstyle/textures/span/") && !Cfg.spans) continue;
            ResourceLocation k = ResourceLocation.tryParse(n.substring(0, i) + ":" + n.substring(i + 1)); if (k != null) { put(k, IoSupplier.create(p)); st++; } } } catch (IOException e) { StalStyle.LOG.warn("stylepack: {}", e.toString()); }
        if (Cfg.spans) for (String e : spanList()) {
            String[] a = e.split(" "); ResourceLocation tex = ResourceLocation.tryParse(a[0]); if (tex == null) continue; Path p = mod(tex.getNamespace(), "assets", tex.getNamespace(), "textures", tex.getPath() + ".png"); if (p == null || !Files.exists(p)) continue;
            boolean floor = a.length > 1 && a[1].equals("floor"); float am = a.length > 2 ? Float.parseFloat(a[2]) : 1; ResourceLocation k = new ResourceLocation(ID, "textures/span/" + key(tex) + ".png"); if (files.containsKey(k)) continue;
            for (int v = 0; v < (a.length > 3 ? 3 : 1); v++) { int w = v; put(new ResourceLocation(ID, "textures/span/" + key(tex) + (v > 0 ? "_v" + v : "") + ".png"), () -> { try (InputStream in = Files.newInputStream(p)) { byte[] b = Grade.span(in, tex.toString(), floor, am, w); return b == null ? Files.newInputStream(p) : new ByteArrayInputStream(b); } }); } sp++;
        }
        StalStyle.LOG.info("Стиль Зоны: своих файлов {}, декор модов {}, стен-полотен {}, крупных уменьшено {} ({} мс)", st, dec, sp, big, (System.nanoTime() - t) / 1000000);
    }
    static String key(ResourceLocation tex) { String p = tex.getPath(); return tex.getNamespace() + "/" + (p.startsWith("block/") ? p.substring(6) : p); }
    static List<String> lines(String f) { List<String> l = new ArrayList<>(); try (BufferedReader b = new BufferedReader(new InputStreamReader(StylePack.class.getResourceAsStream("/stylemaps/" + f), StandardCharsets.UTF_8))) { String s; while ((s = b.readLine()) != null) if (!s.isBlank() && s.charAt(0) != '#') l.add(s.trim()); } catch (Exception e) { StalStyle.LOG.warn("{}: {}", f, e.toString()); } return l; }
    static List<String> spanList() { List<String> l = lines("spans.txt"); for (String s : Cfg.extra) l.add(s + " wall"); return l; }
    static int[] size(Path p) { try (DataInputStream d = new DataInputStream(Files.newInputStream(p))) { if (d.readLong() != 0x89504E470D0A1A0AL) return null; d.readLong(); return new int[]{d.readInt(), d.readInt()}; } catch (IOException e) { return null; } }
    static InputStream make(Path p, String name, boolean item) throws IOException { byte[] src = Files.readAllBytes(p); byte[] b = null; try { b = Grade.prop(new ByteArrayInputStream(src), name, item); } catch (Exception e) { StalStyle.LOG.debug("{}: {}", name, e.toString()); } if (item && name.startsWith("tarkovdayz:")) { byte[] c = Grade.cap(new ByteArrayInputStream(b == null ? src : b), 128); if (c != null) b = c; }      // место в атласе — под базу «Депо»
        return new ByteArrayInputStream(b == null ? src : b); }
    void put(ResourceLocation k, IoSupplier<InputStream> s) { files.put(k, s); ns.add(k.getNamespace()); }
    @Override public IoSupplier<InputStream> getRootResource(String... p) { return null; }
    @Override public IoSupplier<InputStream> getResource(PackType t, ResourceLocation k) { return t == PackType.CLIENT_RESOURCES ? files.get(k) : null; }
    @Override public void listResources(PackType t, String n, String path, ResourceOutput out) { if (t != PackType.CLIENT_RESOURCES || !ns.contains(n)) return; String q = path.isEmpty() ? "" : path + "/"; files.forEach((k, v) -> { if (k.getNamespace().equals(n) && k.getPath().startsWith(q)) out.accept(k, v); }); }
    @Override public Set<String> getNamespaces(PackType t) { return t == PackType.CLIENT_RESOURCES ? ns : Set.of(); }
    @SuppressWarnings("unchecked") @Override public <T> T getMetadataSection(MetadataSectionSerializer<T> s) { return s == PackMetadataSection.TYPE ? (T) new PackMetadataSection(Component.literal("Стиль Зоны"), 15) : null; }
    @Override public String packId() { return ID; }
    @Override public boolean isBuiltin() { return true; }
    @Override public void close() { }
}
