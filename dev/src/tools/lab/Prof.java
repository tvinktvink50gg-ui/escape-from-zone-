import jdk.jfr.consumer.*; import java.nio.file.*; import java.time.*; import java.util.*;
/** Разбор записи JFR: java Prof.java запись.jfr [ЧЧ:ММ:СС — с какого времени]. Процессор по потокам, выделение памяти, паузы сборщика, ожидание в драйвере */
public class Prof {
    static String m(RecordedFrame f) { String t = f.getMethod().getType().getName(); return t + "." + f.getMethod().getName(); }
    static void top(String h, Map<String, Double> c, double all, int n, boolean cut) { System.out.println(h); c.entrySet().stream().sorted((a, b) -> Double.compare(b.getValue(), a.getValue())).filter(e -> !cut || !e.getKey().matches("(java|jdk|cpw|sun)\\..*")).limit(n).forEach(e -> System.out.printf("  %5.1f%% %s%n", e.getValue() * 100 / all, e.getKey())); }
    public static void main(String[] a) throws Exception {
        LocalTime from = a.length > 1 ? LocalTime.parse(a[1]) : LocalTime.MIN; Map<String, Map<String, Double>> cpu = new HashMap<>(), self = new HashMap<>(), mem = new HashMap<>(); Map<String, Double> cn = new HashMap<>(), mn = new HashMap<>(), nat = new HashMap<>(); int gc = 0; double pause = 0, max = 0, nn = 0; List<String> gcs = new ArrayList<>();
        try (var r = new RecordingFile(Path.of(a[0]))) {
            while (r.hasMoreEvents()) {
                RecordedEvent e = r.readEvent(); if (e.getStartTime().atZone(ZoneId.systemDefault()).toLocalTime().isBefore(from)) continue; String n = e.getEventType().getName();
                switch (n) {
                    case "jdk.ExecutionSample", "jdk.ObjectAllocationSample" -> { boolean c = n.equals("jdk.ExecutionSample"); RecordedThread t = c ? e.getThread("sampledThread") : e.getThread(); String th = t == null || t.getJavaName() == null ? "?" : t.getJavaName().replaceAll("[-# ]*\\d+$", ""); double w = c ? 1 : e.getLong("weight"); (c ? cn : mn).merge(th, w, Double::sum); if (e.getStackTrace() == null) break; var fr = e.getStackTrace().getFrames(); if (c) self.computeIfAbsent(th, k -> new HashMap<>()).merge(m(fr.get(0)), w, Double::sum); Set<String> u = new HashSet<>(); for (var f : fr) u.add(m(f)); for (String s : u) (c ? cpu : mem).computeIfAbsent(th, k -> new HashMap<>()).merge(s, w, Double::sum); }
                    case "jdk.NativeMethodSample" -> { RecordedThread t = e.getThread("sampledThread"); if (t == null || !"main".equals(t.getJavaName()) || e.getStackTrace() == null) break; nn++; StringBuilder b = new StringBuilder(); var fr = e.getStackTrace().getFrames(); for (int i = 0; i < Math.min(9, fr.size()); i++) { String s = m(fr.get(i)); b.append(s.substring(s.lastIndexOf('.', s.lastIndexOf('.') - 1) + 1)).append(" < "); } nat.merge(b.toString(), 1d, Double::sum); }
                    case "jdk.GarbageCollection" -> { gc++; double p = e.getDuration("sumOfPauses").toNanos() / 1e6; pause += p; max = Math.max(max, p); gcs.add(e.getString("name") + " " + Math.round(p)); }
                    default -> { }
                }
            }
        }
        System.out.println("процессор, выборок: " + cn); mn.replaceAll((k, v) -> (double) Math.round(v / 1048576)); System.out.println("выделено, МБ: " + mn); System.out.printf("сборок %d, пауз %.0f мс, самая долгая %.0f %s%n", gc, pause, max, gcs.subList(0, Math.min(12, gcs.size())));
        for (String th : cn.keySet().stream().sorted((x, y) -> Double.compare(cn.get(y), cn.get(x))).limit(4).toList()) { top("== " + th + " — сами", self.get(th), cn.get(th), 14, false); top("-- вместе с вложенными", cpu.get(th), cn.get(th), 45, true); }
        for (String th : mn.keySet().stream().sorted((x, y) -> Double.compare(mn.get(y), mn.get(x))).limit(3).toList()) top("== память: " + th, mem.getOrDefault(th, Map.of()), mn.get(th) * 1048576, 40, true);
        if (nn > 0) top("== main в драйвере (" + (int) nn + ")", nat, nn, 25, false);
    }
}
