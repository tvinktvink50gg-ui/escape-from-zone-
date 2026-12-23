import org.objectweb.asm.*;
import org.objectweb.asm.commons.*;
import java.io.*; import java.nio.file.*; import java.util.*; import java.util.zip.*;

/** deobf <srg2moj> <in.jar> <out.jar>      : m_/f_ -> mojang (global)
 *  obf <srg2moj> <out.jar> <classesDir> <srgJar...> : mojang -> srg with hierarchy */
public class Remap {
    static Map<String,String> s2m = new HashMap<>();
    static Map<String,String> sup = new HashMap<>();          // class -> super
    static Map<String,String[]> itf = new HashMap<>();
    static Map<String,String> mIdx = new HashMap<>();         // owner.name+desc -> srg
    static Map<String,String> fIdx = new HashMap<>();         // owner.name -> srg
    static Map<String,List<String>> byName = new HashMap<>();  // owner.name -> srg list (indy)

    public static void main(String[] a) throws Exception {
        for (String l : Files.readAllLines(Path.of(a[1]))) { String[] p = l.split(" "); s2m.put(p[0], p[1]); }
        if (a[0].equals("deobf")) deobf(a[2], a[3]); else obf(a);
    }
    static void deobf(String in, String out) throws Exception {
        Remapper r = new Remapper() {
            public String mapMethodName(String o, String n, String d) { return s2m.getOrDefault(n, n); }
            public String mapFieldName(String o, String n, String d) { return s2m.getOrDefault(n, n); }
            public String mapInvokeDynamicMethodName(String n, String d) { return s2m.getOrDefault(n, n); }
            public String mapRecordComponentName(String o, String n, String d) { return s2m.getOrDefault(n, n); }
        };
        try (ZipFile z = new ZipFile(in); ZipOutputStream zo = new ZipOutputStream(new FileOutputStream(out))) {
            for (var e : Collections.list(z.entries())) {
                if (!e.getName().endsWith(".class")) continue;
                byte[] b = z.getInputStream(e).readAllBytes();
                ClassReader cr = new ClassReader(b); ClassWriter cw = new ClassWriter(0);
                cr.accept(new ClassRemapper(cw, r), 0);
                zo.putNextEntry(new ZipEntry(e.getName())); zo.write(cw.toByteArray()); zo.closeEntry();
            }
        }
    }
    static void index(byte[] b) {
        ClassReader cr = new ClassReader(b);
        String name = cr.getClassName();
        sup.put(name, cr.getSuperName()); itf.put(name, cr.getInterfaces());
        cr.accept(new ClassVisitor(Opcodes.ASM9) {
            public MethodVisitor visitMethod(int acc, String n, String d, String s, String[] ex) {
                if (s2m.containsKey(n)) { String m = s2m.get(n); mIdx.put(name + "." + m + d, n); if ((acc & Opcodes.ACC_ABSTRACT) != 0) { List<String> l = byName.computeIfAbsent(name + "." + m, k -> new ArrayList<>()); if (!l.contains(n)) l.add(n); } }
                else if ((acc & Opcodes.ACC_ABSTRACT) != 0 && name.startsWith("net/minecraftforge/")) byName.computeIfAbsent(name + "." + n, k -> new ArrayList<>(List.of(n)));   // свой метод Forge не путать с методом игры выше
                return null;
            }
            public FieldVisitor visitField(int acc, String n, String d, String s, Object v) {
                if (s2m.containsKey(n)) fIdx.put(name + "." + s2m.get(n), n);
                return null;
            }
        }, ClassReader.SKIP_CODE);
    }
    static String findM(String owner, String n, String d, Set<String> seen) {
        if (owner == null || !seen.add(owner)) return null;
        String r = mIdx.get(owner + "." + n + d); if (r != null) return r;
        r = findM(sup.get(owner), n, d, seen); if (r != null) return r;
        for (String i : itf.getOrDefault(owner, new String[0])) { r = findM(i, n, d, seen); if (r != null) return r; }
        return null;
    }
    static String findF(String owner, String n, Set<String> seen) {
        if (owner == null || !seen.add(owner)) return null;
        String r = fIdx.get(owner + "." + n); if (r != null) return r;
        r = findF(sup.get(owner), n, seen); if (r != null) return r;
        for (String i : itf.getOrDefault(owner, new String[0])) { r = findF(i, n, seen); if (r != null) return r; }
        return null;
    }
    static void obf(String[] a) throws Exception {
        for (int i = 4; i < a.length; i++) try (ZipFile z = new ZipFile(a[i])) {
            for (var e : Collections.list(z.entries())) if (e.getName().endsWith(".class")) index(z.getInputStream(e).readAllBytes());
        }
        Path dir = Path.of(a[3]); List<Path> files = new ArrayList<>();
        Files.walk(dir).filter(p -> p.toString().endsWith(".class")).forEach(files::add);
        for (Path p : files) index(Files.readAllBytes(p));   // own classes for hierarchy
        Remapper r = new Remapper() {
            public String mapMethodName(String o, String n, String d) { if (o.startsWith("[")) return n; String x = findM(o, n, d, new HashSet<>()); return x != null ? x : n; }
            public String mapFieldName(String o, String n, String d) { String x = findF(o, n, new HashSet<>()); return x != null ? x : n; }
            public String mapInvokeDynamicMethodName(String n, String d) {
                String owner = Type.getReturnType(d).getInternalName();
                List<String> l = byNameDeep(owner, n, new HashSet<>());
                if (l != null && l.size() == 1) return l.get(0);
                if (l != null || owner.startsWith("net/minecraft/")) throw new IllegalStateException("лямбда не переведена: " + owner + "." + n + " " + l);   // иначе AbstractMethodError уже в игре
                return n;
            }
        };
        try (ZipOutputStream zo = new ZipOutputStream(new FileOutputStream(a[2]))) {
            for (Path p : files) {
                ClassReader cr = new ClassReader(Files.readAllBytes(p)); ClassWriter cw = new ClassWriter(0);
                cr.accept(new ClassRemapper(cw, r), 0);
                zo.putNextEntry(new ZipEntry(dir.relativize(p).toString())); zo.write(cw.toByteArray()); zo.closeEntry();
            }
        }
    }
    static List<String> byNameDeep(String owner, String n, Set<String> seen) {
        if (owner == null || !seen.add(owner)) return null;
        List<String> l = byName.get(owner + "." + n); if (l != null) return l;
        l = byNameDeep(sup.get(owner), n, seen); if (l != null) return l;
        for (String i : itf.getOrDefault(owner, new String[0])) { l = byNameDeep(i, n, seen); if (l != null) return l; }
        return null;
    }
}
