package zone;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.function.*;

/** Установка Minecraft + Forge в свою папку и сборка команды запуска (как официальный лаунчер). */
public final class Mc {
    final Path root;   // общая папка: versions, libraries, assets
    final Consumer<String> st; final BiConsumer<Long, Long> pr;
    Mc(Path root, Consumer<String> st, BiConsumer<Long, Long> pr) { this.root = root; this.st = st; this.pr = pr; }

    static String os() { String o = System.getProperty("os.name").toLowerCase(); return o.contains("win") ? "windows" : o.contains("mac") ? "osx" : "linux"; }

    static boolean allowed(Object lib) {
        List<Object> rules = Json.arr(Json.obj(lib).get("rules"));
        if (rules.isEmpty()) return true;
        boolean ok = false;
        for (Object r : rules) {
            Map<String, Object> m = Json.obj(r); boolean allow = "allow".equals(m.get("action"));
            if (m.containsKey("features")) continue;
            Object osO = m.get("os");
            if (osO == null) ok = allow;
            else { String n = Json.str(osO, "name"); if (n == null || n.equals(os())) ok = allow; }
        }
        return ok;
    }

    Map<String, Object> versionJson(String id, String url, String sha1) throws Exception {
        Path p = root.resolve("versions/" + id + "/" + id + ".json");
        if (url != null && !Net.ok(p, sha1, 0)) Net.get(url, p, sha1);
        return Json.obj(Json.parse(Files.readString(p)));
    }

    /** Ванилла: json, client.jar, библиотеки, ассеты. */
    Map<String, Object> vanilla(String ver) throws Exception {
        st.accept("Проверка Minecraft " + ver);
        Map<String, Object> man = Json.obj(Json.parse(Net.text("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json")));
        String url = null, sha = null;
        for (Object v : Json.arr(man.get("versions"))) if (ver.equals(Json.str(v, "id"))) { url = Json.str(v, "url"); sha = Json.str(v, "sha1"); }
        Map<String, Object> vj = versionJson(ver, url, sha);
        List<Net.Job> jobs = new ArrayList<>();
        Map<String, Object> cl = Json.obj(Json.obj(vj.get("downloads")).get("client"));
        jobs.add(new Net.Job(Json.str(cl, "url"), root.resolve("versions/" + ver + "/" + ver + ".jar"), Json.str(cl, "sha1"), ((Number) cl.get("size")).longValue()));
        libJobs(vj, jobs);
        Map<String, Object> ai = Json.obj(vj.get("assetIndex"));
        Path idx = root.resolve("assets/indexes/" + Json.str(ai, "id") + ".json");
        if (!Net.ok(idx, Json.str(ai, "sha1"), 0)) Net.get(Json.str(ai, "url"), idx, Json.str(ai, "sha1"));
        Map<String, Object> objs = Json.obj(Json.obj(Json.parse(Files.readString(idx))).get("objects"));
        for (Object o : objs.values()) { String h = Json.str(o, "hash"); long sz = ((Number) Json.obj(o).get("size")).longValue();
            jobs.add(new Net.Job("https://resources.download.minecraft.net/" + h.substring(0, 2) + "/" + h, root.resolve("assets/objects/" + h.substring(0, 2) + "/" + h), null, sz)); }
        st.accept("Загрузка Minecraft");
        Net.all(jobs, 12, s -> {}, pr);
        return vj;
    }

    void libJobs(Map<String, Object> vj, List<Net.Job> jobs) {
        for (Object l : Json.arr(vj.get("libraries"))) {
            if (!allowed(l)) continue;
            Object dl = Json.obj(l).get("downloads"); if (dl == null) continue;
            Object art = Json.obj(dl).get("artifact"); if (art == null) continue;
            String u = Json.str(art, "url"); if (u == null || u.isEmpty()) continue;
            jobs.add(new Net.Job(u, root.resolve("libraries/" + Json.str(art, "path")), Json.str(art, "sha1"), ((Number) Json.obj(art).getOrDefault("size", 0)).longValue()));
        }
    }

    /** Forge через официальный установщик (--installClient). Возвращает id версии. */
    String forge(String ver, String forgeVer, String installerUrl, Path java) throws Exception {
        String id = ver + "-forge-" + forgeVer;
        Path vj = root.resolve("versions/" + id + "/" + id + ".json");
        if (!Files.exists(vj)) {
            st.accept("Установка Forge " + forgeVer);
            Path prof = root.resolve("launcher_profiles.json");
            if (!Files.exists(prof)) Files.writeString(prof, "{\"profiles\":{}}");
            Path inst = root.resolve("forge-installer.jar");
            Net.get(installerUrl, inst, null);
            Process p = new ProcessBuilder(java.toString(), "-jar", inst.toString(), "--installClient", root.toString())
                    .directory(root.toFile()).redirectErrorStream(true).redirectOutput(root.resolve("forge-install.log").toFile()).start();
            if (p.waitFor() != 0 || !Files.exists(vj)) {
                // некоторые установщики пишут id по-своему — ищем
                try (var ds = Files.list(root.resolve("versions"))) { for (Path d : (Iterable<Path>) ds::iterator) if (d.getFileName().toString().contains(forgeVer)) { id = d.getFileName().toString(); vj = d.resolve(id + ".json"); } }
                if (!Files.exists(vj)) throw new IOException("Forge не установился, см. forge-install.log");
            }
        }
        // библиотеки Forge (на случай повреждения)
        List<Net.Job> jobs = new ArrayList<>(); libJobs(Json.obj(Json.parse(Files.readString(vj))), jobs); Net.all(jobs, 8, s -> {}, pr);
        Path jar = root.resolve("versions/" + id + "/" + id + ".jar");
        if (!Files.exists(jar)) Files.copy(root.resolve("versions/" + ver + "/" + ver + ".jar"), jar);
        return id;
    }

    static String coord(Object l) { String n = Json.str(l, "name"); String[] p = n.split(":"); return p[0] + ":" + p[1] + (p.length > 3 ? ":" + p[3] : ""); }

    /** Команда запуска. */
    List<String> command(String id, Path java, Path gameDir, String nick, int ramMb, String server) throws Exception {
        Map<String, Object> f = Json.obj(Json.parse(Files.readString(root.resolve("versions/" + id + "/" + id + ".json"))));
        String parent = Json.str(f, "inheritsFrom");
        Map<String, Object> v = parent == null ? f : Json.obj(Json.parse(Files.readString(root.resolve("versions/" + parent + "/" + parent + ".json"))));
        LinkedHashMap<String, String> cp = new LinkedHashMap<>();
        for (Map<String, Object> j : parent == null ? List.of(f) : List.of(f, v))
            for (Object l : Json.arr(j.get("libraries"))) {
                if (!allowed(l)) continue; Object dl = Json.obj(l).get("downloads"); if (dl == null) continue; Object art = Json.obj(dl).get("artifact"); if (art == null) continue;
                cp.putIfAbsent(coord(l), root.resolve("libraries/" + Json.str(art, "path")).toString());
            }
        String sep = File.pathSeparator;
        String classpath = String.join(sep, cp.values()) + sep + root.resolve("versions/" + id + "/" + id + ".jar");
        String uuid = UUID.nameUUIDFromBytes(("OfflinePlayer:" + nick).getBytes(StandardCharsets.UTF_8)).toString().replace("-", "");
        Map<String, String> vars = new HashMap<>();
        vars.put("auth_player_name", nick); vars.put("version_name", id); vars.put("game_directory", gameDir.toString());
        vars.put("assets_root", root.resolve("assets").toString()); vars.put("assets_index_name", Json.str(v.get("assetIndex"), "id"));
        vars.put("auth_uuid", uuid); vars.put("auth_access_token", "0"); vars.put("clientid", "0"); vars.put("auth_xuid", "0");
        vars.put("user_type", "legacy"); vars.put("version_type", "release"); vars.put("natives_directory", root.resolve("natives").toString());
        vars.put("launcher_name", "ZoneLauncher"); vars.put("launcher_version", "1.0"); vars.put("classpath", classpath);
        vars.put("library_directory", root.resolve("libraries").toString()); vars.put("classpath_separator", sep); vars.put("user_properties", "{}");
        List<String> cmd = new ArrayList<>(); cmd.add(java.toString());
        cmd.add("-Xmx" + ramMb + "M"); cmd.add("-Xms" + Math.min(ramMb, 2048) + "M");
        cmd.addAll(List.of("-XX:+UseG1GC", "-XX:+ParallelRefProcEnabled", "-XX:MaxGCPauseMillis=200", "-XX:+UnlockExperimentalVMOptions", "-XX:+DisableExplicitGC",
                "-XX:G1NewSizePercent=30", "-XX:G1MaxNewSizePercent=40", "-XX:G1HeapRegionSize=8M", "-XX:G1ReservePercent=20", "-Dfile.encoding=UTF-8"));
        if (server != null && !server.isBlank()) cmd.add("-Dzone.server=" + server);   // мод stalload сам подключит и покажет загрузку
        for (Map<String, Object> j : parent == null ? List.of(v) : List.of(v, f)) args(Json.obj(j.getOrDefault("arguments", Map.of())).get("jvm"), vars, cmd);
        cmd.add(Json.str(f, "mainClass") != null ? Json.str(f, "mainClass") : Json.str(v, "mainClass"));
        for (Map<String, Object> j : parent == null ? List.of(v) : List.of(v, f)) args(Json.obj(j.getOrDefault("arguments", Map.of())).get("game"), vars, cmd);
        return cmd;
    }

    static void args(Object list, Map<String, String> vars, List<String> out) {
        for (Object a : Json.arr(list)) {
            if (a instanceof String s) out.add(sub(s, vars));
            else if (allowed(a)) { Object val = Json.obj(a).get("value");
                if (val instanceof String s) out.add(sub(s, vars)); else for (Object x : Json.arr(val)) out.add(sub(x.toString(), vars)); }
        }
    }
    static String sub(String s, Map<String, String> v) {
        StringBuilder b = new StringBuilder(); int i = 0;
        while (i < s.length()) { int a = s.indexOf("${", i); if (a < 0) { b.append(s, i, s.length()); break; }
            int e = s.indexOf('}', a); b.append(s, i, a); String k = s.substring(a + 2, e); b.append(v.getOrDefault(k, "")); i = e + 1; }
        return b.toString();
    }
}
