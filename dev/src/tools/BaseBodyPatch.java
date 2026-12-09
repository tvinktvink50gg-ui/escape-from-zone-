import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;

/** SuitMeshClient.pre: игрок без костюма -> модель "base" (glb), а не тело со скином (Стив). NPC — как было. */
public class BaseBodyPatch {
    static AbstractInsnNode prev(AbstractInsnNode i) { AbstractInsnNode p = i.getPrevious(); while (p != null && p.getOpcode() < 0) p = p.getPrevious(); return p; }
    public static void main(String[] a) throws Exception {
        byte[] in = Files.readAllBytes(Path.of(a[0]));
        ClassNode cn = new ClassNode(); new ClassReader(in).accept(cn, ClassReader.EXPAND_FRAMES);
        String C = cn.name, ACT = C + "$Active", SM = "ru/tvink/stalzone/client/SuitMesh";
        for (MethodNode m : cn.methods) {
            if (!m.name.equals("pre")) continue;
            LabelNode noSuit = null, merge = null;
            for (AbstractInsnNode i : m.instructions) {
                if (noSuit == null && i.getOpcode() == Opcodes.IFNULL && i.getPrevious() instanceof VarInsnNode v && v.var == 5)
                    noSuit = ((JumpInsnNode) i).label;
                if (merge == null && i.getOpcode() == Opcodes.GOTO && prev(i) instanceof VarInsnNode v2 && v2.var == 7 && v2.getOpcode() == Opcodes.ASTORE) merge = ((JumpInsnNode) i).label;
            }
            if (noSuit == null || merge == null) throw new RuntimeException("не нашёл места");
            LabelNode orig = new LabelNode();
            InsnList L = new InsnList();
            L.add(new VarInsnNode(Opcodes.ALOAD, 2));
            L.add(new TypeInsnNode(Opcodes.INSTANCEOF, "net/minecraft/world/entity/player/Player"));
            L.add(new JumpInsnNode(Opcodes.IFEQ, orig));
            L.add(new LdcInsnNode("base"));
            L.add(new MethodInsnNode(Opcodes.INVOKESTATIC, C, "mesh", "(Ljava/lang/String;)L" + SM + ";", false));
            L.add(new VarInsnNode(Opcodes.ASTORE, 8));
            L.add(new VarInsnNode(Opcodes.ALOAD, 8));
            L.add(new JumpInsnNode(Opcodes.IFNULL, orig));
            L.add(new TypeInsnNode(Opcodes.NEW, ACT));
            L.add(new InsnNode(Opcodes.DUP));
            L.add(new VarInsnNode(Opcodes.ALOAD, 8));
            L.add(new InsnNode(Opcodes.ICONST_0));
            L.add(new VarInsnNode(Opcodes.ILOAD, 6));
            L.add(new InsnNode(Opcodes.ACONST_NULL));
            L.add(new InsnNode(Opcodes.ACONST_NULL));
            L.add(new MethodInsnNode(Opcodes.INVOKESPECIAL, ACT, "<init>", "(L" + SM + ";ZZ[ZL" + SM + ";)V", false));
            L.add(new VarInsnNode(Opcodes.ASTORE, 7));
            L.add(new JumpInsnNode(Opcodes.GOTO, merge));
            L.add(orig);
            AbstractInsnNode at = noSuit;
            FrameNode fr = null;
            for (AbstractInsnNode q = noSuit.getNext(); q != null; q = q.getNext()) {
                if (q instanceof FrameNode f) { fr = f; at = q; break; }
                if (q.getOpcode() >= 0) break;
            }
            if (fr == null) throw new RuntimeException("нет кадра после метки");
            L.add(new FrameNode(fr.type, fr.local == null ? 0 : fr.local.size(), fr.local == null ? null : fr.local.toArray(),
                                fr.stack == null ? 0 : fr.stack.size(), fr.stack == null ? null : fr.stack.toArray()));
            m.instructions.insert(at, L);
            System.out.println("frame locals: " + fr.local);
            System.out.println("pre: вставлено");
        }
        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS) {
            @Override protected String getCommonSuperClass(String t1, String t2) { return "java/lang/Object"; }
        };
        cn.accept(cw);
        Files.write(Path.of(a[1]), cw.toByteArray());
    }
}
