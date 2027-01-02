package ru.tvink.stalbase;

import com.google.gson.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** base.json — что где на карте базы: люди, точки появления, двери, подписи. Пишет baza/bgen.py */
public final class Plan {
    public record Man(String id, String name, String role, double x, double y, double z, float yaw, String suit, String gun, String pose) { public boolean sits() { return pose.equals("sit"); } }
    public record Mark(String act, String id, String text, String hint, int[] b) { }
    public static final List<Man> MEN = new ArrayList<>(); public static final List<Mark> MARKS = new ArrayList<>(), SLOTS = new ArrayList<>(); public static final Map<String, double[][]> POINTS = new HashMap<>();
    public static int[] zone, size, exit; public static double[] enter;
    static InputStream res(String n) { return Plan.class.getResourceAsStream("/base/" + n); }
    static String str(JsonObject o, String k) { return o.has(k) ? o.get(k).getAsString() : ""; }
    static int[] ints(JsonElement e) { JsonArray a = e.getAsJsonArray(); int[] v = new int[a.size()]; for (int i = 0; i < v.length; i++) v[i] = a.get(i).getAsInt(); return v; }
    static double[] nums(JsonElement e) { JsonArray a = e.getAsJsonArray(); double[] v = new double[a.size()]; for (int i = 0; i < v.length; i++) v[i] = a.get(i).getAsDouble(); return v; }
    static void load() {
        try (var r = new InputStreamReader(res("base.json"), StandardCharsets.UTF_8)) {
            JsonObject J = JsonParser.parseReader(r).getAsJsonObject(); zone = ints(J.get("zone")); MEN.clear(); MARKS.clear(); SLOTS.clear();
            for (JsonElement e : J.getAsJsonArray("npc")) { JsonObject o = e.getAsJsonObject(); MEN.add(new Man(str(o, "id"), str(o, "name"), str(o, "role"), o.get("x").getAsDouble(), o.get("y").getAsDouble(), o.get("z").getAsDouble(), o.get("yaw").getAsFloat(), str(o, "suit"), str(o, "gun"), str(o, "pose"))); }
            for (JsonElement e : J.getAsJsonArray("marks")) { JsonObject o = e.getAsJsonObject(); MARKS.add(new Mark(str(o, "do"), str(o, "id"), str(o, "text"), str(o, "hint"), ints(o.get("box")))); }
            for (var e : J.getAsJsonObject("points").entrySet()) { JsonArray a = e.getValue().getAsJsonArray(); double[][] v = new double[a.size()][]; for (int i = 0; i < v.length; i++) v[i] = nums(a.get(i)); POINTS.put(e.getKey(), v); }
            JsonObject s = J.getAsJsonObject("shelter"); size = ints(s.get("size")); enter = nums(s.get("enter")); exit = ints(s.get("exit")); for (JsonElement e : s.getAsJsonArray("slots")) { JsonObject o = e.getAsJsonObject(); SLOTS.add(new Mark("label", str(o, "id"), str(o, "name"), "Место свободно — улучшения появятся позже", ints(o.get("box")))); }
        } catch (IOException e) { throw new RuntimeException(e); }
    }
    static Man man(String id) { for (Man m : MEN) if (m.id.equals(id)) return m; return null; }
}
