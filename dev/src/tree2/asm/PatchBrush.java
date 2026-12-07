import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;

/** Добавляет липы в список деревьев кисти FOREST (массивы имён и весов). */
public class PatchBrush {
    public static void main(String[] a) throws Exception {
        ClassNode cn = new ClassNode();
        new ClassReader(Files.readAllBytes(Path.of(a[0]))).accept(cn, 0);
        String[] add = {"linden_1", "linden_2", "linden_3"}; int[] w = {12, 11, 12};
        int done = 0;
        for (MethodNode m : cn.methods) {
            for (AbstractInsnNode in : m.instructions.toArray()) {
                if (in instanceof LdcInsnNode l && "dead_3".equals(l.cst) && in.getNext().getOpcode() == Opcodes.AASTORE) {
                    // найти размер массива имён: BIPUSH 10 перед ANEWARRAY, назад от "birch_1"
                    AbstractInsnNode p = in;
                    while (p != null && p.getOpcode() != Opcodes.ANEWARRAY) p = p.getPrevious();
                    ((IntInsnNode) p.getPrevious()).operand = 10 + add.length;
                    AbstractInsnNode at = in.getNext();
                    InsnList ins = new InsnList();
                    for (int i = 0; i < add.length; i++) {
                        ins.add(new InsnNode(Opcodes.DUP)); ins.add(new IntInsnNode(Opcodes.BIPUSH, 10 + i));
                        ins.add(new LdcInsnNode(add[i])); ins.add(new InsnNode(Opcodes.AASTORE));
                    }
                    m.instructions.insert(at, ins);
                    // массив весов идёт сразу после: BIPUSH 10, NEWARRAY T_INT
                    AbstractInsnNode q = at.getNext();
                    while (q != null && q.getOpcode() != Opcodes.NEWARRAY) q = q.getNext();
                    ((IntInsnNode) q.getPrevious()).operand = 10 + add.length;
                    AbstractInsnNode last = q; int stores = 0;
                    while (stores < 10) { last = last.getNext(); if (last.getOpcode() == Opcodes.IASTORE) stores++; }
                    InsnList iw = new InsnList();
                    for (int i = 0; i < add.length; i++) {
                        iw.add(new InsnNode(Opcodes.DUP)); iw.add(new IntInsnNode(Opcodes.BIPUSH, 10 + i));
                        iw.add(new IntInsnNode(Opcodes.BIPUSH, w[i])); iw.add(new InsnNode(Opcodes.IASTORE));
                    }
                    m.instructions.insert(last, iw);
                    done++;
                    break;
                }
            }
        }
        if (done != 1) throw new RuntimeException("patched " + done);
        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS);
        cn.accept(cw);
        Files.write(Path.of(a[1]), cw.toByteArray());
        System.out.println("ok");
    }
}
