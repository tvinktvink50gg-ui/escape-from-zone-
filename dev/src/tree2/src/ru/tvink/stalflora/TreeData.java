package ru.tvink.stalflora;

import java.io.DataInputStream;

/** Данные деревьев (клетки, рамки, коллизии) — читаются из assets/stalflora/treedata.bin. */
final class TreeData {
    static final String[] NAMES;
    static final int[][] OFF;
    static final float[][][] BOX;
    static final float[][][] COL;
    static {
        String[] n; int[][] o; float[][][] b, c;
        try (DataInputStream in = new DataInputStream(new java.io.BufferedInputStream(TreeData.class.getResourceAsStream("/assets/stalflora/treedata.bin")))) {
            int t = in.readInt();
            n = new String[t]; o = new int[t][]; b = new float[t][][]; c = new float[t][][];
            for (int i = 0; i < t; i++) {
                n[i] = in.readUTF();
                int k = in.readInt();
                o[i] = new int[k * 3];
                for (int j = 0; j < k * 3; j++) o[i][j] = in.readInt();
                b[i] = read(in, k); c[i] = read(in, k);
            }
        } catch (Exception e) { throw new RuntimeException("stalflora: treedata.bin", e); }
        NAMES = n; OFF = o; BOX = b; COL = c;
    }
    private static float[][] read(DataInputStream in, int k) throws java.io.IOException {
        float[][] r = new float[k][];
        for (int j = 0; j < k; j++) if (in.readByte() != 0) { r[j] = new float[6]; for (int q = 0; q < 6; q++) r[j][q] = in.readFloat(); }
        return r;
    }
    private TreeData() {}
}
