import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*; import java.util.*; import java.util.zip.*; import java.io.*;

/** Переносит моды Forge 47.3+ на NeoForge/Forge 47.1: заменяет отсутствующие методы. */
public class Backport {
  static String H;
  static final String CTX = "net/minecraftforge/fml/javafmlmod/FMLJavaModLoadingContext";
  static int changes;
  public static void main(String[] a) throws Exception {
    String in = a[0], out = a[1], helper = a[2]; H = a[3];
    try (ZipFile z = new ZipFile(in); ZipOutputStream zo = new ZipOutputStream(new FileOutputStream(out))) {
      for (ZipEntry e : Collections.list(z.entries())) {
        byte[] b = z.getInputStream(e).readAllBytes();
        if (e.getName().endsWith(".class") && !e.getName().startsWith("META-INF/")) b = patch(b);
        zo.putNextEntry(new ZipEntry(e.getName())); zo.write(b); zo.closeEntry();
      }
      zo.putNextEntry(new ZipEntry(H + ".class")); zo.write(Files.readAllBytes(Path.of(helper))); zo.closeEntry();
    }
    System.out.println("changes: " + changes);
  }
  static byte[] patch(byte[] b) {
    ClassNode cn = new ClassNode(); new ClassReader(b).accept(cn, 0);
    boolean mod = cn.visibleAnnotations != null && cn.visibleAnnotations.stream().anyMatch(an -> an.desc.equals("Lnet/minecraftforge/fml/common/Mod;"));
    boolean ch = false, ctor = false;
    for (MethodNode m : cn.methods) {
      if (mod && m.name.equals("<init>") && m.desc.equals("(L" + CTX + ";)V")) {
        m.desc = "()V"; m.signature = null;
        InsnList pre = new InsnList();
        pre.add(new MethodInsnNode(Opcodes.INVOKESTATIC, CTX, "get", "()L" + CTX + ";", false));
        pre.add(new VarInsnNode(Opcodes.ASTORE, 1));
        // вставить сразу после super()
        AbstractInsnNode at = null;
        for (AbstractInsnNode n : m.instructions) if (n instanceof MethodInsnNode mi && mi.getOpcode() == Opcodes.INVOKESPECIAL && mi.name.equals("<init>")) { at = n; break; }
        if (at != null) m.instructions.insert(at, pre); else m.instructions.insert(pre);
        m.parameters = null; m.visibleParameterAnnotations = null; m.invisibleParameterAnnotations = null;
        if (m.localVariables != null) m.localVariables.clear();
        ch = true; ctor = true; changes++;
      }
      for (AbstractInsnNode n : m.instructions) {
        if (!(n instanceof MethodInsnNode mi)) continue;
        if (mi.owner.equals("net/minecraft/resources/ResourceLocation") && mi.getOpcode() == Opcodes.INVOKESTATIC
            && (mi.name.equals("fromNamespaceAndPath") || mi.name.equals("parse") || mi.name.equals("withDefaultNamespace") || mi.name.equals("tryParse") && false)) {
          mi.owner = H; mi.name = "rl_" + mi.name; ch = true; changes++;
        } else if (mi.owner.equals(CTX) && mi.name.equals("registerConfig")) {
          mi.setOpcode(Opcodes.INVOKESTATIC); mi.owner = H; mi.name = "registerConfig";
          mi.desc = "(L" + CTX + ";" + mi.desc.substring(1); mi.itf = false; ch = true; changes++;
        }
      }
    }
    if (!ch) return b;
    ClassWriter cw = new ClassWriter(ctor ? ClassWriter.COMPUTE_FRAMES | ClassWriter.COMPUTE_MAXS : ClassWriter.COMPUTE_MAXS) {
      protected String getCommonSuperClass(String x, String y) { return "java/lang/Object"; } };
    // кадры пересчитываем только для изменённых конструкторов; остальным хватает исходных
    cn.accept(cw);
    return cw.toByteArray();
  }
}
