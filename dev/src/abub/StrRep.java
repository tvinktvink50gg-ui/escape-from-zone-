import org.objectweb.asm.*; import org.objectweb.asm.tree.*; import java.nio.file.*;
public class StrRep { public static void main(String[] a) throws Exception {
  ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(a[0]))).accept(cn, 0); int k = 0;
  for (MethodNode m : cn.methods) for (AbstractInsnNode i : m.instructions.toArray())
    if (i instanceof LdcInsnNode l && l.cst instanceof String s && s.contains(a[1])) { l.cst = s.replace(a[1], a[2]); k++; }
  ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[0]), w.toByteArray()); System.out.println("replaced " + k); } }
