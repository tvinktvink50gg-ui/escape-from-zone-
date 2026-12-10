package zone;

import java.io.*;
import java.net.URI;
import java.net.http.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.Consumer;

/** Загрузки с проверкой sha1, параллельно. */
public final class Net {
    private Net() {}
    static final HttpClient HC = HttpClient.newBuilder().followRedirects(HttpClient.Redirect.ALWAYS).connectTimeout(Duration.ofSeconds(20)).build();

    public static String text(String url) throws Exception {
        if (url.startsWith("file:")) return Files.readString(Path.of(url.substring(8)));
        HttpResponse<String> r = HC.send(HttpRequest.newBuilder(URI.create(url + (url.contains("?") ? "&" : "?") + "t=" + System.currentTimeMillis())).header("User-Agent", "ZoneLauncher").timeout(Duration.ofSeconds(60)).build(), HttpResponse.BodyHandlers.ofString());
        if (r.statusCode() / 100 != 2) throw new IOException("HTTP " + r.statusCode() + " " + url);
        return r.body();
    }

    public static String sha1(Path p) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-1");
        try (InputStream in = new BufferedInputStream(Files.newInputStream(p), 1 << 16)) { byte[] b = new byte[1 << 16]; int n; while ((n = in.read(b)) > 0) md.update(b, 0, n); }
        StringBuilder s = new StringBuilder(); for (byte x : md.digest()) s.append(String.format("%02x", x)); return s.toString();
    }

    public static boolean ok(Path p, String sha1, long size) {
        try {
            if (!Files.isRegularFile(p)) return false;
            long sz = Files.size(p); if (size > 0 && sz != size) return false;
            if (sha1 == null) return true;
            return sha1.equalsIgnoreCase(cachedSha1(p, sz));
        } catch (Exception e) { return false; }
    }

    // ---- кэш sha1 по (размер, дата изменения): полный пересчёт только для изменившихся файлов ----
    static final Map<String, String> CACHE = new ConcurrentHashMap<>();
    static volatile boolean loaded, dirty;

    static Path cacheFile() { return Main.DATA == null ? null : Main.DATA.resolve("hashcache.txt"); }

    static synchronized void loadCache() {
        if (loaded) return; loaded = true;
        try {
            Path f = cacheFile();
            if (f != null && Files.isRegularFile(f))
                for (String l : Files.readAllLines(f)) { int i = l.indexOf('\t'); if (i > 0) CACHE.put(l.substring(i + 1), l.substring(0, i)); }
        } catch (Exception ignored) {}
        Runtime.getRuntime().addShutdownHook(new Thread(Net::saveCache));
    }

    /** Сохранить кэш (вызывается и сам при выходе). */
    public static synchronized void saveCache() {
        if (!dirty) return;
        try {
            Path f = cacheFile(); if (f == null) return;
            Files.createDirectories(f.getParent());
            StringBuilder b = new StringBuilder();
            for (var e : CACHE.entrySet()) b.append(e.getValue()).append('\t').append(e.getKey()).append('\n');
            Path tmp = f.resolveSibling("hashcache.tmp"); Files.writeString(tmp, b); Files.move(tmp, f, StandardCopyOption.REPLACE_EXISTING);
            dirty = false;
        } catch (Exception ignored) {}
    }

    static String cachedSha1(Path p, long sz) throws Exception {
        loadCache();
        String key = p.toAbsolutePath().normalize().toString(), stamp = sz + "|" + Files.getLastModifiedTime(p).toMillis() + "|";
        String v = CACHE.get(key);                               // "размер|дата|sha1"
        if (v != null && v.startsWith(stamp)) return v.substring(stamp.length());
        String h = sha1(p);
        CACHE.put(key, stamp + h); dirty = true;
        return h;
    }

    public static void get(String url, Path to, String sha1) throws Exception {
        Files.createDirectories(to.getParent());
        Path tmp = to.resolveSibling(to.getFileName() + ".part");
        if (url.startsWith("file:")) { Files.copy(Path.of(url.substring(8)), to, StandardCopyOption.REPLACE_EXISTING); return; }
        if (url.contains(" ")) {   // большой файл, разрезанный на части
            String[] parts = url.split(" ");
            try (OutputStream os = Files.newOutputStream(tmp)) {
                for (int i = 0; i < parts.length; i++) {
                    Path pp = to.resolveSibling(to.getFileName() + ".p" + i);
                    get(parts[i], pp, null);
                    Files.copy(pp, os); Files.delete(pp);
                }
            }
            if (sha1 != null && !sha1.equalsIgnoreCase(sha1(tmp))) { Files.deleteIfExists(tmp); throw new IOException("Повреждён файл " + to.getFileName()); }
            Files.move(tmp, to, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
            return;
        }
        Exception last = null;
        for (int a = 0; a < 4; a++) {
            try {
                HttpResponse<Path> r = HC.send(HttpRequest.newBuilder(URI.create(url)).header("User-Agent", "ZoneLauncher").timeout(Duration.ofMinutes(10)).build(), HttpResponse.BodyHandlers.ofFile(tmp));
                if (r.statusCode() / 100 != 2) throw new IOException("HTTP " + r.statusCode() + " " + url);
                if (sha1 != null && !sha1.equalsIgnoreCase(sha1(tmp))) throw new IOException("Повреждён файл " + to.getFileName());
                Files.move(tmp, to, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
                return;
            } catch (Exception e) { last = e; Thread.sleep(800L * (a + 1)); }
        }
        throw last;
    }

    public record Job(String url, Path to, String sha1, long size) {}

    /** Качает всё, что не совпадает по sha1/размеру; progress(done,total). */
    public static int all(List<Job> jobs, int threads, Consumer<String> status, java.util.function.BiConsumer<Long, Long> progress) throws Exception {
        List<Job> need = new ArrayList<>();
        for (Job j : jobs) if (!ok(j.to, j.sha1, j.size)) need.add(j);
        if (need.isEmpty()) return 0;
        long total = 0; for (Job j : need) total += Math.max(j.size, 1);
        AtomicLong done = new AtomicLong(); final long tot = total;
        ExecutorService ex = Executors.newFixedThreadPool(threads);
        List<Future<?>> fs = new ArrayList<>();
        for (Job j : need) fs.add(ex.submit(() -> { get(j.url, j.to, j.sha1); progress.accept(done.addAndGet(Math.max(j.size, 1)), tot); status.accept(j.to.getFileName().toString()); return null; }));
        ex.shutdown();
        try { for (Future<?> f : fs) f.get(); } catch (ExecutionException e) { ex.shutdownNow(); throw (Exception) e.getCause(); }
        return need.size();
    }
}
