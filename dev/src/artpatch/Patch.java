import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class Patch {
    public static void main(String[] a) throws Exception {
        byte[] b = Files.readAllBytes(Paths.get(a[0]));
        ClassNode cn = new ClassNode(); new ClassReader(b).accept(cn, 0); int n = 0;
        for (MethodNode m : cn.methods) if (m.name.equals("<init>"))
            for (AbstractInsnNode i : m.instructions.toArray())
                if (i instanceof FieldInsnNode f && f.getOpcode() == Opcodes.PUTFIELD && f.name.equals("arts")) {
                    m.instructions.insertBefore(i, new MethodInsnNode(Opcodes.INVOKESTATIC, "ru/tvink/stalarts/Only3D", "fix", "([Lru/tvink/stalarts/Art;)[Lru/tvink/stalarts/Art;", false)); n++;
                }
        ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[1]), w.toByteArray()); System.out.println("patched " + n);
    }
}
