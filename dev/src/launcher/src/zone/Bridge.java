package zone;

import java.net.URI;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Duration;
import java.time.LocalTime;
import java.util.*;
import java.util.concurrent.CompletionStage;
import java.util.function.Consumer;

/**
 * Мост для Claude: пока включён, лаунчер выполняет запросы к API exaroton из папки claude/in
 * и пишет ответы в claude/out, а консоль сервера в реальном времени — в claude/console.log.
 * Запрос: {"method":"GET|POST|PUT|DELETE","path":"servers/<id>/...","body":"...","file":"путь для загрузки","save":"имя файла для ответа"}.
 */
final class Bridge {
    final Exa exa; final Path dir, in, out, console; volatile boolean on = true; final Consumer<String> st;
    WebSocket ws;

    Bridge(Exa exa, Path data, Consumer<String> st) throws Exception {
        this.exa = exa; this.st = st; dir = data.resolve("claude"); in = dir.resolve("in"); out = dir.resolve("out"); console = dir.resolve("console.log");
        Files.createDirectories(in); Files.createDirectories(out);
        Files.writeString(dir.resolve("README.txt"), "Мост лаунчера для Claude. Пока он включён, запросы из in/ уходят в API exaroton, ответы пишутся в out/.\n");
    }

    void start(String sid) {
        Thread t = new Thread(() -> { while (on) { try { poll(); } catch (Exception e) { log("bridge: " + e); } sleep(1000); } }, "claude-bridge");
        t.setDaemon(true); t.start();
        Thread c = new Thread(() -> { while (on) { try { if (ws == null || ws.isOutputClosed()) connect(sid); } catch (Exception e) { log("ws: " + e); } sleep(10_000); } }, "claude-console");
        c.setDaemon(true); c.start();
    }

    void stop() { on = false; try { if (ws != null) ws.sendClose(WebSocket.NORMAL_CLOSURE, "bye"); } catch (Exception ignored) {} }

    static void sleep(long ms) { try { Thread.sleep(ms); } catch (InterruptedException ignored) {} }

    synchronized void log(String s) {
        try { Files.writeString(console, "[" + LocalTime.now().withNano(0) + "] " + s + "\n", StandardCharsets.UTF_8, StandardOpenOption.CREATE, StandardOpenOption.APPEND); } catch (Exception ignored) {}
    }

    void poll() throws Exception {
        List<Path> reqs = new ArrayList<>();
        try (var s = Files.list(in)) { s.filter(p -> p.toString().endsWith(".json")).sorted().forEach(reqs::add); }
        for (Path r : reqs) {
            String name = r.getFileName().toString().replace(".json", "");
            Map<String, Object> q; try { q = Json.obj(Json.parse(Files.readString(r))); } catch (Exception e) { Files.delete(r); continue; }
            Files.delete(r);
            st.accept("Claude: " + q.getOrDefault("method", "GET") + " " + q.getOrDefault("path", "консоль"));
            Map<String, Object> res = new LinkedHashMap<>();
            try {
                if (q.get("ws") != null) { if (ws == null) throw new IllegalStateException("нет консоли"); ws.sendText(Json.str(q, "ws"), true); res.put("status", "sent"); Files.writeString(out.resolve(name + ".json"), Json.write(res)); continue; }
                String path = Json.str(q, "path"); if (path == null || path.contains("..") || path.startsWith("/") || path.contains("://")) throw new IllegalArgumentException("bad path");
                String m = String.valueOf(q.getOrDefault("method", "GET"));
                HttpRequest.Builder b = exa.rq(path);
                String ct = Json.str(q, "contentType");
                HttpRequest.BodyPublisher body = q.get("file") != null ? HttpRequest.BodyPublishers.ofFile(Paths.get(Json.str(q, "file")))
                        : q.get("body") != null ? HttpRequest.BodyPublishers.ofString(Json.str(q, "body")) : HttpRequest.BodyPublishers.noBody();
                if (ct != null) b.header("Content-Type", ct); else if (q.get("body") != null) b.header("Content-Type", "application/json");
                b.method(m, body);
                HttpResponse<byte[]> s = Net.HC.send(b.build(), HttpResponse.BodyHandlers.ofByteArray());
                res.put("status", s.statusCode());
                String save = Json.str(q, "save");
                if (save != null) { Files.write(out.resolve(save.replaceAll("[\\\\/:]", "_")), s.body()); res.put("savedBytes", s.body().length); }
                else { String t = new String(s.body(), StandardCharsets.UTF_8); res.put("body", t.length() > 400_000 ? t.substring(t.length() - 400_000) : t); }
            } catch (Exception e) { res.put("error", String.valueOf(e)); }
            Files.writeString(out.resolve(name + ".json"), Json.write(res));
        }
    }

    void connect(String sid) throws Exception {
        log("--- подключаюсь к консоли сервера ---");
        StringBuilder buf = new StringBuilder();
        ws = Net.HC.newWebSocketBuilder().header("Authorization", "Bearer " + exa.key).connectTimeout(Duration.ofSeconds(20))
                .buildAsync(URI.create("wss://api.exaroton.com/v1/servers/" + sid + "/websocket"), new WebSocket.Listener() {
                    public void onOpen(WebSocket w) { w.request(1); }
                    public CompletionStage<?> onText(WebSocket w, CharSequence d, boolean last) {
                        buf.append(d);
                        if (last) {
                            String msg = buf.toString(); buf.setLength(0);
                            try {
                                Map<String, Object> o = Json.obj(Json.parse(msg));
                                String stream = Json.str(o, "stream"), type = Json.str(o, "type");
                                if ("ready".equals(type) || ("connected".equals(type) && stream == null))
                                    w.sendText("{\"stream\":\"console\",\"type\":\"start\",\"data\":{\"tail\":500}}", true);
                                if ("console".equals(stream) && "line".equals(type)) log(String.valueOf(o.get("data")));
                                else if ("status".equals(stream)) {
                                    log("СТАТУС: " + Exa.statusOf(o.get("data")));
                                    int stt = ((Number) Json.obj(o.get("data")).getOrDefault("status", -1)).intValue();
                                    if (stt == 1 || stt == 2 || stt == 6 || stt == 3 || stt == 4) w.sendText("{\"stream\":\"console\",\"type\":\"start\",\"data\":{\"tail\":500}}", true);
                                }
                                else if (!"keep-alive".equals(type)) log("ws " + msg);
                            } catch (Exception e) { log("ws raw " + msg); }
                        }
                        w.request(1); return null;
                    }
                    public CompletionStage<?> onClose(WebSocket w, int code, String reason) { log("--- консоль отключилась " + code + " " + reason + " ---"); return null; }
                    public void onError(WebSocket w, Throwable e) { log("--- ошибка консоли: " + e + " ---"); }
                }).get();
    }
}
