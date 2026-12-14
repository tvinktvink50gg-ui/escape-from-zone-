import org.objectweb.asm.*; import org.objectweb.asm.tree.*; import java.nio.file.*;
/** NpcEntity.rebuildGoals: FollowLeaderGoal → ai.PatrolGoal (патруль зоны / строй), MeleeAttackGoal → ai.MeleeGoal (рукопашная на поводке).
 *  java -cp asm*.jar:. Swap2 NpcEntity.class NpcEntity.class */
public class Swap2 { public static void main(String[] a) throws Exception {
  byte[] b=Files.readAllBytes(Path.of(a[0])); ClassNode cn=new ClassNode(); new ClassReader(b).accept(cn,0); int n=0;
  for (MethodNode m:cn.methods) { if(!m.name.equals("rebuildGoals")) continue;
    for (AbstractInsnNode i:m.instructions) {
      if (i instanceof TypeInsnNode t && t.getOpcode()==Opcodes.NEW) {
        if (t.desc.equals("ru/tvink/stalnpc/NpcEntity$FollowLeaderGoal")) { t.desc="ru/tvink/stalnpc/ai/PatrolGoal"; n++; }
        if (t.desc.equals("net/minecraft/world/entity/ai/goal/MeleeAttackGoal")) { t.desc="ru/tvink/stalnpc/ai/MeleeGoal"; n++; }
      }
      if (i instanceof MethodInsnNode mi && mi.name.equals("<init>")) {
        if (mi.owner.equals("ru/tvink/stalnpc/NpcEntity$FollowLeaderGoal")) { mi.owner="ru/tvink/stalnpc/ai/PatrolGoal"; mi.desc="(Lru/tvink/stalnpc/NpcEntity;)V"; n++; }
        if (mi.owner.equals("net/minecraft/world/entity/ai/goal/MeleeAttackGoal")) { mi.owner="ru/tvink/stalnpc/ai/MeleeGoal"; n++; }
      }
    }}
  if (n != 4) throw new IllegalStateException("ожидалось 4 замены, сделано " + n);
  ClassWriter cw=new ClassWriter(ClassWriter.COMPUTE_MAXS); cn.accept(cw); Files.write(Path.of(a[1]),cw.toByteArray()); System.out.println("patched "+n);
}}
