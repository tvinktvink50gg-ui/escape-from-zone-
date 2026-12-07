import org.objectweb.asm.*; import org.objectweb.asm.tree.*; import java.nio.file.*;
public class Patch { public static void main(String[] a) throws Exception {
  ClassNode cn=new ClassNode(); new ClassReader(Files.readAllBytes(Path.of(a[0]))).accept(cn,0); int n=0;
  for (MethodNode m: cn.methods) if (m.name.equals("suitId")) {
    m.instructions.clear(); m.tryCatchBlocks.clear(); if (m.localVariables!=null) m.localVariables.clear();
    m.instructions.add(new VarInsnNode(Opcodes.ALOAD,0));
    m.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"ru/tvink/stalzone/client/SuitAdd","suitId",m.desc,false));
    m.instructions.add(new InsnNode(Opcodes.ARETURN)); n++;
  }
  ClassWriter cw=new ClassWriter(ClassWriter.COMPUTE_MAXS|ClassWriter.COMPUTE_FRAMES){protected String getCommonSuperClass(String x,String y){return "java/lang/Object";}};
  cn.accept(cw); Files.write(Path.of(a[1]),cw.toByteArray()); System.out.println("patched "+n);
}}
