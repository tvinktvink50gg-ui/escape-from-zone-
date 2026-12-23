package ru.tvink.stalmut.anim;

import java.io.*;
import java.util.*;
import org.joml.Vector3f;

/** Сетка с весами и скелетом (.zmut, делает dev/src/mut/rig.py). Нос — на +z, верх — +y, левый бок — +x, метры = блоки */
public final class Rig {
    public static final class Lod { public int nv, nt; public float[] pos, nrm, uv; public int[] tri; public byte[] bi, bw, rgb; }
    public static final class Limb { public int a, b, c = -1, d = -1; public boolean front; public int side; public final Vector3f hip = new Vector3f(), knee = new Vector3f(), ankle = new Vector3f(), foot = new Vector3f(), tip = new Vector3f(); public float len; }
    public String[] name; public int[] parent; public Vector3f[] head, tail; public Lod[] lod; /** пучки шерсти: четырёхугольники по 4 вершины со своим цветом */ public Lod fur; public final Map<String, Integer> ix = new HashMap<>(); public final List<Limb> legs = new ArrayList<>(), arms = new ArrayList<>(); public float height, leg;
    public int i(String n) { return ix.getOrDefault(n, -1); }
    public static Rig load(InputStream in) throws IOException {
        DataInputStream d = new DataInputStream(new BufferedInputStream(in, 1 << 16)); if (d.readInt() != 0x5A4D5554) throw new IOException("не zmut"); Rig r = new Rig(); int n = d.readUnsignedShort(); r.name = new String[n]; r.parent = new int[n]; r.head = new Vector3f[n]; r.tail = new Vector3f[n];
        for (int i = 0; i < n; i++) { r.name[i] = d.readUTF(); r.ix.put(r.name[i], i); r.parent[i] = d.readShort(); r.head[i] = new Vector3f(d.readFloat(), d.readFloat(), d.readFloat()); r.tail[i] = new Vector3f(d.readFloat(), d.readFloat(), d.readFloat()); }
        r.lod = new Lod[d.readUnsignedShort()]; for (int k = 0; k < r.lod.length; k++) { Lod l = r.lod[k] = new Lod(); l.nv = d.readInt(); l.pos = f(d, l.nv * 3); l.nrm = f(d, l.nv * 3); l.bi = new byte[l.nv * 4]; d.readFully(l.bi); l.bw = new byte[l.nv * 4]; d.readFully(l.bw); l.nt = d.readInt(); l.tri = new int[l.nt * 3]; for (int i = 0; i < l.tri.length; i++) l.tri[i] = d.readUnsignedShort(); l.uv = f(d, l.nt * 6); }
        int nc = d.readInt(); if (nc > 0) { Lod l = r.fur = new Lod(); l.nv = nc; l.pos = f(d, nc * 3); l.nrm = f(d, nc * 3); l.bi = new byte[nc * 4]; d.readFully(l.bi); l.bw = new byte[nc * 4]; d.readFully(l.bw); l.uv = f(d, nc * 2); l.rgb = new byte[nc * 3]; d.readFully(l.rgb); }
        for (float y = 0, i = 1; i < r.lod[0].pos.length; i += 3) { y = r.lod[0].pos[(int) i]; if (y > r.height) r.height = y; }
        for (String s : new String[]{"L", "R"}) { limb(r, s, "hu", "hl", "hh", "hf", false); limb(r, s, "fu", "fl", "ff", null, true); limb(r, s, "au", "al", "ah", null, true); } for (Limb l : r.legs) if (!l.front) r.leg = Math.max(r.leg, l.len); return r;
    }
    static float[] f(DataInputStream d, int n) throws IOException { byte[] b = new byte[n * 4]; d.readFully(b); float[] a = new float[n]; java.nio.ByteBuffer.wrap(b).asFloatBuffer().get(a); return a; }
    static void limb(Rig r, String s, String a, String b, String c, String e, boolean front) {
        if (r.i(a + s) < 0) return; Limb l = new Limb(); l.front = front; l.side = s.equals("L") ? 1 : -1; l.a = r.i(a + s); l.b = r.i(b + s); l.c = r.i(c + s); l.d = e == null ? -1 : r.i(e + s); if (l.c < 0 && l.d >= 0) { l.c = l.d; l.d = -1; } l.hip.set(r.head[l.a]); l.knee.set(r.head[l.b]); l.ankle.set(r.tail[l.b]); int q = l.d >= 0 ? l.d : l.c >= 0 ? l.c : l.b; l.foot.set(l.d >= 0 ? r.head[l.d] : l.ankle); l.tip.set(r.tail[q]); l.len = l.hip.distance(l.knee) + l.knee.distance(l.ankle) + (l.d >= 0 ? l.ankle.distance(l.foot) : 0); (a.equals("au") || a.equals("fu") && c.equals("ff") && l.c < 0 ? r.arms : r.legs).add(l);
    }
}
