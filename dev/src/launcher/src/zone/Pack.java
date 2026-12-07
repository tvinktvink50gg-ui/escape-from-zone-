package zone;

import java.nio.file.*;
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

/** Файлы сборки: синхронизация по манифесту и подготовка обновления (publish). */
public final class Pack {
    private Pack() {}
    static final List<String> DIRS = List.of("mods", "config", "defaultconfigs", "resourcepacks", "kubejs", "scripts", "shaderpacks", "global_packs", "paxi", "tacz", "ltmodels", "stalnpc_skins", "zcraft_decorations", "coremods");
    static boolean skip(String rel) { return rel.contains("/.") || rel.contains("/cache/") || rel.contains(".archive-unpack") || rel.endsWith(".log") || rel.endsWith(".bak") || rel.endsWith(".disabled") || rel.startsWith("mods/.") ; }
    static final Set<String> KEEP = Set.of("options.txt", "servers.dat", "optionsof.txt", "optionsshaders.txt");

    /** Приводит gameDir к списку канала: качает новое/изменённое, удаляет лишнее в управляемых папках. */
    static int sync(Map<String, Object> ch, Path gameDir, Consumer<String> st, BiConsumer<Long, Long> pr) throws Exception {
        if (ch.get("localSource") != null) { localSync(Paths.get(ch.get("localSource").toString()), gameDir, st, pr); return 0; }
        List<Net.Job> jobs = new ArrayList<>(); Set<Path> want = new HashSet<>();
        for (Object f : Json.arr(ch.get("files"))) {
            Map<String, Object> m = Json.obj(f); Path p = gameDir.resolve(Json.str(m, "path")).normalize();
            if (!p.startsWith(gameDir)) continue;
            want.add(p);
            if (Boolean.TRUE.equals(m.get("keep")) && Files.exists(p)) continue;   // настройки игрока не перетираем
            jobs.add(new Net.Job(Json.str(m, "url"), p, Json.str(m, "sha1"), ((Number) m.getOrDefault("size", 0)).longValue()));
        }
        st.accept("Проверка файлов сборки");
        int changed = Net.all(jobs, 6, s -> st.accept("Загрузка: " + s), pr);
        for (Object d : Json.arr(ch.getOrDefault("managed", List.of("mods")))) {
            Path dir = gameDir.resolve(d.toString());
            if (!Files.isDirectory(dir)) continue;
            List<Path> extra;
            try (Stream<Path> s = Files.walk(dir)) { extra = s.filter(Files::isRegularFile).filter(p -> !want.contains(p.normalize())).collect(Collectors.toList()); }
            for (Path p : extra) { st.accept("Удаляю " + p.getFileName()); Files.deleteIfExists(p); changed++; }
        }
        return changed;
    }

    /**
     * Одиночная сборка (папка game-solo): файлы берутся из канала, но ничего лишнего не удаляется
     * и мод автоподключения к серверу (stalload) не ставится. overwrite=false — только недостающее,
     * чтобы не затереть то, что игрок поменял сам; overwrite=true — привести к каналу файлы с теми же именами.
     */
    static int fill(Map<String, Object> ch, Path gameDir, boolean overwrite, Consumer<String> st, BiConsumer<Long, Long> pr) throws Exception {
        List<Net.Job> jobs = new ArrayList<>();
        for (Object f : Json.arr(ch.get("files"))) {
            Map<String, Object> m = Json.obj(f); String rel = Json.str(m, "path");
            if (rel.startsWith("mods/stalload")) continue;
            Path p = gameDir.resolve(rel).normalize();
            if (!p.startsWith(gameDir)) continue;
            if (Files.exists(p) && (!overwrite || Boolean.TRUE.equals(m.get("keep")))) continue;
            jobs.add(new Net.Job(Json.str(m, "url"), p, Json.str(m, "sha1"), ((Number) m.getOrDefault("size", 0)).longValue()));
        }
        st.accept("Проверка файлов одиночной сборки");
        return Net.all(jobs, 6, s -> st.accept("Загрузка: " + s), pr);
    }

    /** Сколько файлов канала отличается от папки игры (без загрузки). */
    static int pending(Map<String, Object> ch, Path gameDir) {
        int n = 0; Set<Path> want = new HashSet<>();
        for (Object f : Json.arr(ch.get("files"))) {
            Map<String, Object> m = Json.obj(f); Path p = gameDir.resolve(Json.str(m, "path")).normalize(); want.add(p);
            if (Boolean.TRUE.equals(m.get("keep")) && Files.exists(p)) continue;
            if (!Net.ok(p, Json.str(m, "sha1"), ((Number) m.getOrDefault("size", 0)).longValue())) n++;
        }
        for (Object d : Json.arr(ch.getOrDefault("managed", List.of("mods")))) {
            Path dir = gameDir.resolve(d.toString()); if (!Files.isDirectory(dir)) continue;
            try (Stream<Path> s = Files.walk(dir)) { n += (int) s.filter(Files::isRegularFile).filter(q -> !want.contains(q.normalize())).count(); } catch (java.io.IOException ignored) {}
        }
        return n;
    }

    /**
     * publish: java -jar ZoneLauncher.jar publish <папка minecraft инстанса> <канал> <baseUrl> <bigBaseUrl> <manifest.json> [адрес_сервера]
     * Складывает файлы в out/files/<sha1> (до 95 МБ) и out/big/<sha1> (больше), обновляет канал в манифесте.
     */
    static void publish(String[] a) throws Exception {
        Path inst = Paths.get(a[1]).toAbsolutePath(); String chName = a[2], base = a[3], big = a[4]; Path manP = Paths.get(a[5]);
        Map<String, Object> man = Files.exists(manP) ? Json.obj(Json.parse(Files.readString(manP))) : new LinkedHashMap<>();
        man.putIfAbsent("name", "Сталкер: Зона"); man.putIfAbsent("minecraft", "1.20.1"); man.putIfAbsent("forge", "47.1.106");
        man.putIfAbsent("forgeInstaller", "https://maven.neoforged.net/releases/net/neoforged/forge/1.20.1-47.1.106/forge-1.20.1-47.1.106-installer.jar");
        man.putIfAbsent("news", ""); man.putIfAbsent("admins", new ArrayList<>());
        Map<String, Object> chans = Json.obj(man.computeIfAbsent("channels", k -> new LinkedHashMap<>()));
        Map<String, Object> ch = Json.obj(chans.computeIfAbsent(chName, k -> new LinkedHashMap<>()));
        if (a.length > 6) ch.put("server", a[6]);
        Path out = manP.toAbsolutePath().getParent();
        List<Object> files = new ArrayList<>(); List<Object> managed = new ArrayList<>();
        for (String d : DIRS) {
            Path dir = inst.resolve(d); if (!Files.isDirectory(dir)) continue;
            managed.add(d);
            try (Stream<Path> s = Files.walk(dir)) {
                for (Path p : (Iterable<Path>) s.filter(Files::isRegularFile).sorted()::iterator) {
                    String rel = inst.relativize(p).toString().replace('\\', '/');
                    if (skip(rel)) continue;
                    files.add(entry(p, rel, out, base, big, false));
                }
            }
        }
        for (String k : KEEP) { Path p = inst.resolve(k); if (Files.isRegularFile(p)) files.add(entry(p, k, out, base, big, true)); }
        ch.put("managed", managed); ch.put("files", files);
        ch.put("version", new java.text.SimpleDateFormat("yyyy.MM.dd-HHmm").format(new Date()));
        Files.writeString(manP, Json.write(man));
        System.out.println("Готово: " + files.size() + " файлов, канал " + chName + " → " + manP);
    }

    /** Тестовый режим: берём сборку прямо из папки (без хостинга). */
    static void localSync(Path src, Path gameDir, Consumer<String> st, BiConsumer<Long, Long> pr) throws Exception {
        List<Path[]> todo = new ArrayList<>(); Set<Path> want = new HashSet<>(); long total = 0;
        for (String d : DIRS) {
            Path dir = src.resolve(d); if (!Files.isDirectory(dir)) continue;
            try (Stream<Path> s = Files.walk(dir)) {
                for (Path p : (Iterable<Path>) s.filter(Files::isRegularFile)::iterator) {
                    String rel = src.relativize(p).toString().replace('\\', '/'); if (skip(rel)) continue;
                    Path t = gameDir.resolve(rel); want.add(t.normalize());
                    if (!Files.exists(t) || Files.size(t) != Files.size(p) || Files.getLastModifiedTime(t).compareTo(Files.getLastModifiedTime(p)) < 0) { todo.add(new Path[]{p, t}); total += Files.size(p); }
                }
            }
        }
        for (String k : KEEP) { Path p = src.resolve(k), t = gameDir.resolve(k); if (Files.isRegularFile(p) && !Files.exists(t)) { todo.add(new Path[]{p, t}); } want.add(t.normalize()); }
        long done = 0;
        for (Path[] f : todo) { st.accept("Копирую " + f[0].getFileName()); Files.createDirectories(f[1].getParent());
            Files.copy(f[0], f[1], StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.COPY_ATTRIBUTES); done += Files.size(f[0]); pr.accept(done, Math.max(total, 1)); }
        for (String d : DIRS) { Path dir = gameDir.resolve(d); if (!Files.isDirectory(dir)) continue;
            List<Path> extra; try (Stream<Path> s = Files.walk(dir)) { extra = s.filter(Files::isRegularFile).filter(p -> !want.contains(p.normalize())).collect(Collectors.toList()); }
            for (Path p : extra) Files.deleteIfExists(p); }
    }

    static Map<String, Object> entry(Path p, String rel, Path out, String base, String big, boolean keep) throws Exception {
        String h = Net.sha1(p); long sz = Files.size(p); boolean isBig = sz > 95L * 1024 * 1024;
        Path dst = out.resolve((isBig ? "big/" : "files/") + h);
        if (!Files.exists(dst)) { Files.createDirectories(dst.getParent()); Files.copy(p, dst); }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("path", rel); m.put("sha1", h); m.put("size", sz); m.put("url", (isBig ? big : base) + h);
        if (keep) m.put("keep", true);
        return m;
    }

    static String sha256(String s) throws Exception {
        byte[] d = java.security.MessageDigest.getInstance("SHA-256").digest(s.trim().getBytes(java.nio.charset.StandardCharsets.UTF_8));
        StringBuilder b = new StringBuilder(); for (byte x : d) b.append(String.format("%02x", x)); return b.toString();
    }
}
