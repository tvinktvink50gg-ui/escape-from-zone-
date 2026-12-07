import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class Hook {
    public static void main(String[] a) throws Exception {
        ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(a[0]))).accept(cn, 0); int n = 0;
        for (MethodNode m : cn.methods) if (m.name.equals("<init>"))
            for (AbstractInsnNode i : m.instructions.toArray()) if (i.getOpcode() == Opcodes.RETURN) {
                m.instructions.insertBefore(i, new MethodInsnNode(Opcodes.INVOKESTATIC, "ru/tvink/stalarts/bubble/Bubble", "init", "()V", false)); n++; }
        ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[1]), w.toByteArray()); System.out.println("hooked " + n);
    }
}
