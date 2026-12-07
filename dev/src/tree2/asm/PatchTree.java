import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class PatchTree {
    public static void main(String[] a) throws Exception {
        ClassNode cn = new ClassNode();
        new ClassReader(Files.readAllBytes(Path.of(a[0]))).accept(cn, 0);
        int n = 0;
        for (MethodNode m : cn.methods) {
            String h = null, d = null;
            if (m.name.equals("m_7753_")) { h = "light"; d = "(I)I"; }
            if (m.name.equals("m_7420_")) { h = "sky"; d = "(I)Z"; }
            if (h == null) continue;
            m.instructions.clear(); m.tryCatchBlocks.clear(); if (m.localVariables != null) m.localVariables.clear();
            m.instructions.add(new VarInsnNode(Opcodes.ALOAD, 0));
            m.instructions.add(new FieldInsnNode(Opcodes.GETFIELD, "ru/tvink/stalflora/TreeBlock", "variant", "I"));
            m.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC, "ru/tvink/stalflora/Shade", h, d, false));
            m.instructions.add(new InsnNode(h.equals("light") ? Opcodes.IRETURN : Opcodes.IRETURN));
            n++;
        }
        if (n != 2) throw new RuntimeException("patched " + n);
        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS);
        cn.accept(cw); Files.write(Path.of(a[1]), cw.toByteArray()); System.out.println("ok");
    }
}
