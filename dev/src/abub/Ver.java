import org.objectweb.asm.*; import org.objectweb.asm.tree.*; import org.objectweb.asm.tree.analysis.*; import java.nio.file.*;
public class Ver { public static void main(String[] a) throws Exception { for (String f : a) { ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(f))).accept(cn, 0);
  for (MethodNode m : cn.methods) { try { new Analyzer<>(new BasicVerifier()).analyze(cn.name, m); } catch (Exception e) { System.out.println(f + " " + m.name + " " + e.getMessage()); } } } System.out.println("checked"); } }
