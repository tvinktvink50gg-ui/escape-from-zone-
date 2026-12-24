import org.objectweb.asm.*; import org.objectweb.asm.tree.*; import java.nio.file.*;
/** NpcEntity.rebuildGoals: FollowLeaderGoal → ai.PatrolGoal (патруль зоны / строй), MeleeAttackGoal → ai.MeleeGoal (рукопашная на поводке),
 *  NearestAttackableTargetGoal → ai.SenseTargetGoal и HurtByTargetGoal → ai.SenseHurtGoal (обнаружение и память как в Tarkov).
 *  java -cp asm*.jar:. Swap2 NpcEntity.class NpcEntity.class */
public class Swap2 { public static void main(String[] a) throws Exception {
  byte[] b=Files.readAllBytes(Path.of(a[0])); ClassNode cn=new ClassNode(); new ClassReader(b).accept(cn,0); int n=0;
  for (MethodNode m:cn.methods) { if(!m.name.equals("rebuildGoals")) continue;
    for (AbstractInsnNode i:m.instructions) {
      if (i instanceof TypeInsnNode t && t.getOpcode()==Opcodes.NEW) {
        if (t.desc.equals("ru/tvink/stalnpc/NpcEntity$FollowLeaderGoal")) { t.desc="ru/tvink/stalnpc/ai/PatrolGoal"; n++; }
        if (t.desc.equals("net/minecraft/world/entity/ai/goal/MeleeAttackGoal")) { t.desc="ru/tvink/stalnpc/ai/MeleeGoal"; n++; }
        if (t.desc.equals("net/minecraft/world/entity/ai/goal/target/NearestAttackableTargetGoal")) { t.desc="ru/tvink/stalnpc/ai/SenseTargetGoal"; n++; }
        if (t.desc.equals("net/minecraft/world/entity/ai/goal/target/HurtByTargetGoal")) { t.desc="ru/tvink/stalnpc/ai/SenseHurtGoal"; n++; }
      }
      if (i instanceof MethodInsnNode mi && mi.name.equals("<init>")) {
        if (mi.owner.equals("ru/tvink/stalnpc/NpcEntity$FollowLeaderGoal")) { mi.owner="ru/tvink/stalnpc/ai/PatrolGoal"; mi.desc="(Lru/tvink/stalnpc/NpcEntity;)V"; n++; }
        if (mi.owner.equals("net/minecraft/world/entity/ai/goal/MeleeAttackGoal")) { mi.owner="ru/tvink/stalnpc/ai/MeleeGoal"; n++; }
        if (mi.owner.equals("net/minecraft/world/entity/ai/goal/target/NearestAttackableTargetGoal")) { mi.owner="ru/tvink/stalnpc/ai/SenseTargetGoal"; n++; }
        if (mi.owner.equals("net/minecraft/world/entity/ai/goal/target/HurtByTargetGoal")) { mi.owner="ru/tvink/stalnpc/ai/SenseHurtGoal"; n++; }
      }
    }}
  if (n != 12) throw new IllegalStateException("ожидалось 12 замен, сделано " + n);
  // после смерти остаётся тело — белого облачка (событие 60) нет: handleEntityEvent
  if (cn.methods.stream().anyMatch(m -> m.name.equals("m_7822_"))) throw new IllegalStateException("m_7822_ уже есть");
  MethodNode h=new MethodNode(Opcodes.ACC_PUBLIC,"m_7822_","(B)V",null,null); LabelNode go=new LabelNode(); InsnList l=h.instructions;
  l.add(new VarInsnNode(Opcodes.ILOAD,1)); l.add(new IntInsnNode(Opcodes.BIPUSH,60)); l.add(new JumpInsnNode(Opcodes.IF_ICMPNE,go)); l.add(new InsnNode(Opcodes.RETURN));
  l.add(go); l.add(new FrameNode(Opcodes.F_SAME,0,null,0,null)); l.add(new VarInsnNode(Opcodes.ALOAD,0)); l.add(new VarInsnNode(Opcodes.ILOAD,1)); l.add(new MethodInsnNode(Opcodes.INVOKESPECIAL,cn.superName,"m_7822_","(B)V",false)); l.add(new InsnNode(Opcodes.RETURN)); cn.methods.add(h);
  ClassWriter cw=new ClassWriter(ClassWriter.COMPUTE_MAXS); cn.accept(cw); Files.write(Path.of(a[1]),cw.toByteArray()); System.out.println("patched "+n);
}}
