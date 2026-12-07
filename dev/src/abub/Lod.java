import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class Lod {
    public static void main(String[] a) throws Exception {
        ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(a[0]))).accept(cn, 0); int n = 0;
        for (MethodNode m : cn.methods) if (m.name.equals("m_108829_"))
            for (AbstractInsnNode i : m.instructions.toArray())
                if (n == 0 && i instanceof FieldInsnNode f && f.getOpcode() == Opcodes.GETSTATIC && f.desc.endsWith("ItemDisplayContext;")
                        && i.getNext() instanceof JumpInsnNode j && j.getOpcode() == Opcodes.IF_ACMPNE
                        && j.getNext() != null && j.getNext().getNext() instanceof FieldInsnNode g && g.name.equals("lods")) {
                    m.instructions.set(i, new MethodInsnNode(Opcodes.INVOKESTATIC, "ru/tvink/stalarts/bubble/LodPick", "low", "(Lnet/minecraft/world/item/ItemDisplayContext;)Z", false));
                    j.setOpcode(Opcodes.IFEQ); n++;
                }
        ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[1]), w.toByteArray()); System.out.println("lod patched " + n);
    }
}
