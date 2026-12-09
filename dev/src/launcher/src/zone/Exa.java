package zone;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

/** Работа с сервером exaroton через его API (только для админа). */
public final class Exa {
    static final String API = "https://api.exaroton.com/v1/";
    static final String SYNC = ".zone-sync.json";
    /** Моды, которые нужны только в игре у игрока: на сервер не кладём. */
    static final List<String> CLIENT_ONLY = List.of("oculus", "embeddium", "entityculling", "immediatelyfast", "dynamic-fps", "mousetweaks",
            "notenoughanimations", "sound-physics", "ambientsounds", "chamber_clarity", "xaeroworldmap", "gltf_renderer_api", "stalload", "stalneck", "dx12", "stalpda");
    final String key;

    Exa(String key) { this.key = key.trim(); }

    HttpRequest.Builder rq(String path) {
        return HttpRequest.newBuilder(URI.create(API + path)).header("Authorization", "Bearer " + key).header("User-Agent", "ZoneLauncher").timeout(Duration.ofMinutes(15));
    }

    Object call(HttpRequest r) throws Exception {
        HttpResponse<String> s = Net.HC.send(r, HttpResponse.BodyHandlers.ofString());
        Object o = null; try { o = Json.parse(s.body()); } catch (Exception ignored) {}
        if (s.statusCode() / 100 != 2 || (o instanceof Map && Boolean.FALSE.equals(Json.obj(o).get("success")))) {
            String err = o instanceof Map ? Json.str(o, "error") : null;
            throw new IOException("exaroton: HTTP " + s.statusCode() + (err != null ? " — " + err : ""));
        }
        return o instanceof Map ? Json.obj(o).get("data") : null;
    }

    public static String enc(String path) {
        StringBuilder b = new StringBuilder();
        for (String p : path.split("/")) { if (b.length() > 0) b.append('/'); b.append(URLEncoder.encode(p, StandardCharsets.UTF_8).replace("+", "%20")); }
        return b.toString();
    }

    List<Object> servers() throws Exception { return Json.arr(call(rq("servers/").GET().build())); }

    String id(Map<String, Object> s) { return Json.str(s, "id"); }

    /** Имена файлов в папке сервера (пусто, если папки нет). */
    List<String> list(String sid, String dir) throws Exception {
        try {
            Object d = call(rq("servers/" + sid + "/files/info/" + enc(dir) + "/").GET().build());
            List<String> out = new ArrayList<>();
            for (Object c : Json.arr(Json.obj(d).get("children"))) if (!Boolean.TRUE.equals(Json.obj(c).get("isDirectory"))) out.add(Json.str(c, "name"));
            return out;
        } catch (IOException e) { if (e.getMessage().contains("404")) return List.of(); throw e; }
    }

    final StringBuilder diag = new StringBuilder();
    String read(String sid, String path) {
        try {
            HttpResponse<String> s = Net.HC.send(rq("servers/" + sid + "/files/data/" + enc(path)).GET().build(), HttpResponse.BodyHandlers.ofString());
            diag.append("GET ").append(path).append(" -> ").append(s.statusCode()).append(' ').append(s.body().length()).append('\n');
            return s.statusCode() == 200 ? s.body() : null;
        } catch (Exception e) { diag.append("GET ").append(path).append(" -> ").append(e).append('\n'); return null; }
    }

    /** Все файлы и папки в папке сервера (для диагностики). */
    List<String> listAll(String sid, String dir) {
        try {
            Object d = call(rq("servers/" + sid + "/files/info/" + enc(dir) + "/").GET().build());
            List<String> out = new ArrayList<>();
            for (Object c : Json.arr(Json.obj(d).get("children"))) out.add(Json.str(c, "name") + (Boolean.TRUE.equals(Json.obj(c).get("isDirectory")) ? "/" : " " + Json.obj(c).get("size")));
            return out;
        } catch (Exception e) { diag.append("LIST ").append(dir).append(" -> ").append(e.getMessage()).append('\n'); return List.of(); }
    }

    void put(String sid, String path, HttpRequest.BodyPublisher body) throws Exception {
        call(rq("servers/" + sid + "/files/data/" + enc(path)).header("Content-Type", "application/octet-stream").PUT(body).build());
    }

    /** exaroton не принимает файлы больше ~100 МБ. */
    static final long LIMIT = 90L << 20;

    /** Копия архива без assets/: текстуры и модели серверу не нужны, а файл становится маленьким. */
    public static Path strip(Path p) throws IOException {
        Path out = Files.createTempFile("zone-srv", ".zip");
        try (var in = new java.util.zip.ZipInputStream(Files.newInputStream(p)); var zo = new java.util.zip.ZipOutputStream(Files.newOutputStream(out))) {
            zo.setLevel(9);
            for (java.util.zip.ZipEntry e; (e = in.getNextEntry()) != null; ) {
                String n = e.getName();
                if (n.startsWith("assets/") || n.contains("/assets/")) continue;
                zo.putNextEntry(new java.util.zip.ZipEntry(n)); in.transferTo(zo); zo.closeEntry();
            }
        }
        if (Files.size(out) > LIMIT + (8L << 20)) throw new IOException("Файл " + p.getFileName() + " слишком большой для exaroton даже без текстур");
        return out;
    }

    final Set<String> dirs = new HashSet<>();
    /** Создаёт папки-родители файла на сервере (exaroton сам их не создаёт). */
    void parents(String sid, String rel) throws Exception {
        String[] p = rel.split("/"); StringBuilder b = new StringBuilder();
        for (int i = 0; i < p.length - 1; i++) {
            if (b.length() > 0) b.append('/'); b.append(p[i]); String d = b.toString();
            if (!dirs.add(d)) continue;
            try { call(rq("servers/" + sid + "/files/data/" + enc(d) + "/").header("Content-Type", "inode/directory").PUT(HttpRequest.BodyPublishers.noBody()).build()); }
            catch (IOException e) { String m = e.getMessage().toLowerCase(Locale.ROOT); if (!m.contains("exist")) throw e; }
        }
    }

    void delete(String sid, String path) throws Exception { call(rq("servers/" + sid + "/files/data/" + enc(path)).DELETE().build()); }

    public static boolean serverSide(String rel) {
        String low = rel.toLowerCase(Locale.ROOT);
        if (low.startsWith("mods/")) { String n = low.substring(5); for (String c : CLIENT_ONLY) if (n.startsWith(c)) return false; return low.endsWith(".jar"); }
        if (low.startsWith("tacz/") && low.endsWith(".zip")) return true;   // ганпаки: серверу нужны их данные
        return low.startsWith("config/") && !low.contains("client") && !low.contains("stalhud") && !low.contains("prettyrain");
    }

    /** Приводит моды и конфиги сервера к манифесту канала. Файлы берёт из уже скачанной папки игры. */
    String sync(String sid, Map<String, Object> ch, Path game, Consumer<String> st, BiConsumer<Long, Long> pr) throws Exception {
        Map<String, String> want = new LinkedHashMap<>(); Map<String, Long> size = new HashMap<>();
        for (Object f : Json.arr(ch.get("files"))) {
            String rel = Json.str(f, "path");
            if (serverSide(rel)) { want.put(rel, Json.str(f, "sha1")); size.put(rel, ((Number) Json.obj(f).get("size")).longValue()); }
        }
        Map<String, Object> had = new HashMap<>();
        String old = read(sid, SYNC);
        if (old != null) try { had = Json.obj(Json.parse(old)); } catch (Exception ignored) {}
        int del = 0, up = 0;
        st.accept("Сервер: проверяю моды");
        for (String n : list(sid, "mods")) {
            String rel = "mods/" + n;
            if (n.toLowerCase(Locale.ROOT).endsWith(".jar") && !want.containsKey(rel)) { st.accept("Сервер: удаляю " + n); delete(sid, rel); del++; }
        }
        Set<String> present = new HashSet<>(list(sid, "mods"));
        List<String> todo = new ArrayList<>();
        for (var e : want.entrySet()) {
            String rel = e.getKey();
            boolean onServer = !rel.startsWith("mods/") || present.contains(rel.substring(5));
            if (!onServer || !e.getValue().equals(had.get(rel))) todo.add(rel);
        }
        long total = 0, done = 0; for (String r : todo) total += size.get(r);
        for (String rel : todo) {
            Path p = game.resolve(rel);
            if (!Net.ok(p, want.get(rel), size.get(rel))) throw new IOException("Нет файла " + rel + " — сначала нажми «ИГРАТЬ», чтобы лаунчер скачал сборку.");
            st.accept("Сервер: загружаю " + p.getFileName() + " (" + (size.get(rel) >> 20) + " МБ)");
            Path src = size.get(rel) > LIMIT ? strip(p) : p;
            parents(sid, rel); put(sid, rel, HttpRequest.BodyPublishers.ofFile(src)); up++;
            if (src != p) Files.deleteIfExists(src);
            done += size.get(rel); pr.accept(done, total);
        }
        Map<String, Object> now = new LinkedHashMap<>(want);
        put(sid, SYNC, HttpRequest.BodyPublishers.ofString(Json.write(now)));
        return "Загружено файлов: " + up + ", удалено лишних модов: " + del + ".";
    }

    /** Вход через наш лаунчер: online-mode=false. */
    void cracked(String sid) throws Exception {
        call(rq("servers/" + sid + "/files/config/server.properties").header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString("{\"online-mode\":false}")).build());
    }

    static String statusOf(Object d) {
        try { Map<String, Object> m = Json.obj(d); return Json.str(m, "status") + " " + Json.str(m, "name"); } catch (Exception e) { return String.valueOf(d); }
    }

    int status(String sid) throws Exception {
        Object d = call(rq("servers/" + sid + "/").GET().build());
        return ((Number) Json.obj(d).getOrDefault("status", -1)).intValue();
    }

    /** Выключает сервер и ждёт, пока exaroton откроет доступ к файлам. После аварии сам включает и сразу выключает. */
    void stopAndWait(String sid, Consumer<String> st) throws Exception {
        long until = System.currentTimeMillis() + 6 * 60_000; int last = -2; long since = System.currentTimeMillis();
        while (System.currentTimeMillis() < until) {
            int s = status(sid);
            if (s == 0) return;
            if (s != last) { last = s; since = System.currentTimeMillis(); }
            boolean stuck = System.currentTimeMillis() - since > 20_000;
            if (s == 7) { st.accept("Сервер после аварии: включаю, чтобы потом выключить…"); try { call(rq("servers/" + sid + "/start/").GET().build()); } catch (IOException ignored) {} }
            else if (s == 1 || s == 2 || s == 6 || s == 10 || stuck) { st.accept("Сервер: выключаю (статус " + s + ")…"); try { call(rq("servers/" + sid + "/stop/").GET().build()); } catch (IOException ignored) {} }
            else st.accept("Сервер: жду (статус " + s + ")…");
            Thread.sleep(4000);
        }
        throw new IOException("Сервер не выключается. Выключи его вручную на exaroton и повтори.");
    }

    /** Текущий лог консоли сервера (работает и после аварии). */
    String log(String sid) {
        try { Object d = call(rq("servers/" + sid + "/logs/").GET().build()); return d == null ? null : Json.str(d, "content"); } catch (Exception e) { return null; }
    }

    void restart(String sid, boolean online) throws Exception { call(rq("servers/" + sid + (online ? "/restart/" : "/start/")).GET().build()); }

    void command(String sid, String cmd) throws Exception {
        call(rq("servers/" + sid + "/command/").header("Content-Type", "application/json").POST(HttpRequest.BodyPublishers.ofString(Json.write(Map.of("command", cmd)))).build());
    }
}
