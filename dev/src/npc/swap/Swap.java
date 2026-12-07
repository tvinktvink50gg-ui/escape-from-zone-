import org.objectweb.asm.*; import org.objectweb.asm.tree.*; import java.nio.file.*;
public class Swap { public static void main(String[] a) throws Exception {
  byte[] b=Files.readAllBytes(Path.of(a[0])); ClassNode cn=new ClassNode(); new ClassReader(b).accept(cn,0); int n=0;
  for (MethodNode m:cn.methods) { if(!m.name.equals("rebuildGoals")) continue;
    for (AbstractInsnNode i:m.instructions) {
      if (i instanceof TypeInsnNode t && t.getOpcode()==Opcodes.NEW && t.desc.equals("ru/tvink/stalnpc/NpcEntity$GunGoal")) { t.desc="ru/tvink/stalnpc/TacticalGoal"; n++; }
      if (i instanceof MethodInsnNode mi && mi.owner.equals("ru/tvink/stalnpc/NpcEntity$GunGoal") && mi.name.equals("<init>")) { mi.owner="ru/tvink/stalnpc/TacticalGoal"; mi.desc="(Lru/tvink/stalnpc/NpcEntity;)V"; n++; }
    }}
  ClassWriter cw=new ClassWriter(ClassWriter.COMPUTE_MAXS); cn.accept(cw); Files.write(Path.of(a[1]),cw.toByteArray()); System.out.println("patched "+n);
}}
