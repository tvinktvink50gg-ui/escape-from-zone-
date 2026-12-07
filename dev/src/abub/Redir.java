import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class Redir {
    public static void main(String[] a) throws Exception {
        ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(a[0]))).accept(cn, 0); int n = 0;
        for (MethodNode m : cn.methods) for (AbstractInsnNode i : m.instructions.toArray())
            if (i instanceof MethodInsnNode mi && mi.owner.equals("net/minecraft/client/renderer/RenderType") && mi.name.equals("m_110473_")) {
                mi.owner = "ru/tvink/stalarts/bubble/MirageRT"; mi.name = "pick"; n++; }
        ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[1]), w.toByteArray()); System.out.println("redirected " + n);
    }
}
