import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class Spin {
    public static void main(String[] a) throws Exception {
        ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(a[0]))).accept(cn, 0); int n = 0, k = 0;
        for (MethodNode m : cn.methods) for (AbstractInsnNode i : m.instructions.toArray()) {
            if (i instanceof FieldInsnNode f && f.getOpcode() == Opcodes.GETFIELD && (f.name.equals("ownAnim") || f.name.equals("own")) && f.desc.equals("Z")
                    && i.getNext() != null && i.getNext().getOpcode() == Opcodes.IFNE) {
                m.instructions.insertBefore(i, new InsnNode(Opcodes.POP)); m.instructions.set(i, new InsnNode(Opcodes.ICONST_0)); n++;
            }
            if (i instanceof LdcInsnNode l && l.cst instanceof Float fl && fl == 4.5E-4f) { l.cst = 7.0E-4f; k++; }
        }
        ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[1]), w.toByteArray()); System.out.println(a[0] + " own " + n + " speed " + k);
    }
}
