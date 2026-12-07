package zone;

import java.util.*;

/** Минимальный JSON: разбор в Map/List/String/Double/Boolean/null и запись обратно. */
public final class Json {
    private final String s; private int i;
    private Json(String s) { this.s = s; }
    public static Object parse(String s) { Json j = new Json(s); j.ws(); Object o = j.val(); return o; }
    private void ws() { while (i < s.length() && Character.isWhitespace(s.charAt(i))) i++; }
    private Object val() {
        ws(); char c = s.charAt(i);
        if (c == '{') { i++; Map<String, Object> m = new LinkedHashMap<>(); ws();
            if (s.charAt(i) == '}') { i++; return m; }
            while (true) { ws(); String k = str(); ws(); i++; m.put(k, val()); ws(); char d = s.charAt(i++); if (d == '}') return m; } }
        if (c == '[') { i++; List<Object> l = new ArrayList<>(); ws();
            if (s.charAt(i) == ']') { i++; return l; }
            while (true) { l.add(val()); ws(); char d = s.charAt(i++); if (d == ']') return l; } }
        if (c == '"') return str();
        if (s.startsWith("true", i)) { i += 4; return true; }
        if (s.startsWith("false", i)) { i += 5; return false; }
        if (s.startsWith("null", i)) { i += 4; return null; }
        int st = i; while (i < s.length() && "+-0123456789.eE".indexOf(s.charAt(i)) >= 0) i++;
        return Double.parseDouble(s.substring(st, i));
    }
    private String str() {
        StringBuilder b = new StringBuilder(); i++;
        while (true) { char c = s.charAt(i++);
            if (c == '"') return b.toString();
            if (c == '\\') { char e = s.charAt(i++);
                switch (e) { case 'n' -> b.append('\n'); case 't' -> b.append('\t'); case 'r' -> b.append('\r'); case 'b' -> b.append('\b'); case 'f' -> b.append('\f');
                    case 'u' -> { b.append((char) Integer.parseInt(s.substring(i, i + 4), 16)); i += 4; } default -> b.append(e); } }
            else b.append(c); }
    }
    public static String write(Object o) { StringBuilder b = new StringBuilder(); w(b, o, 0); return b.toString(); }
    private static void w(StringBuilder b, Object o, int ind) {
        String pad = "  ".repeat(ind + 1), end = "  ".repeat(ind);
        if (o == null) b.append("null");
        else if (o instanceof String t) { b.append('"'); for (char c : t.toCharArray()) { if (c == '"' || c == '\\') b.append('\\').append(c); else if (c == '\n') b.append("\\n"); else if (c < 32) b.append(String.format("\\u%04x", (int) c)); else b.append(c); } b.append('"'); }
        else if (o instanceof Number n) { double d = n.doubleValue(); if (d == Math.rint(d) && Math.abs(d) < 1e15) b.append((long) d); else b.append(d); }
        else if (o instanceof Boolean) b.append(o);
        else if (o instanceof Map<?, ?> m) { b.append("{\n"); int k = 0; for (var e : m.entrySet()) { b.append(pad); w(b, String.valueOf(e.getKey()), ind + 1); b.append(": "); w(b, e.getValue(), ind + 1); if (++k < m.size()) b.append(','); b.append('\n'); } b.append(end).append('}'); }
        else if (o instanceof List<?> l) { b.append("[\n"); int k = 0; for (Object x : l) { b.append(pad); w(b, x, ind + 1); if (++k < l.size()) b.append(','); b.append('\n'); } b.append(end).append(']'); }
        else b.append('"').append(o).append('"');
    }
    @SuppressWarnings("unchecked") public static Map<String, Object> obj(Object o) { return (Map<String, Object>) o; }
    @SuppressWarnings("unchecked") public static List<Object> arr(Object o) { return o == null ? List.of() : (List<Object>) o; }
    public static String str(Object o, String k) { Object v = obj(o).get(k); return v == null ? null : v.toString(); }
}
