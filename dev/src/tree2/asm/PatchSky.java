import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
/** Облака: сетка слоя 48x48 -> 20x20 квадов (в 6 раз меньше вершин каждый кадр). */
public class PatchSky {
    public static void main(String[] a) throws Exception {
        ClassNode cn = new ClassNode();
        new ClassReader(Files.readAllBytes(Path.of(a[0]))).accept(cn, 0);
        int n = 0;
        for (MethodNode m : cn.methods) if (m.name.equals("layer"))
            for (AbstractInsnNode in : m.instructions.toArray())
                if (in instanceof IntInsnNode ii && ii.getOpcode() == Opcodes.BIPUSH && ii.operand == 24) { ii.operand = Integer.parseInt(a[2]); n++; }
        if (n != 1) throw new RuntimeException("found " + n);
        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS); cn.accept(cw);
        Files.write(Path.of(a[1]), cw.toByteArray()); System.out.println("ok");
    }
}
