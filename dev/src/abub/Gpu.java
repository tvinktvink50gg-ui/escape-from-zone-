import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class Gpu {
    static int pub(int a) { return (a & ~(Opcodes.ACC_PRIVATE | Opcodes.ACC_PROTECTED)) | Opcodes.ACC_PUBLIC; }
    public static void main(String[] a) throws Exception {
        String dir = a[0];
        Path pr = Paths.get(dir, "ru/tvink/stalarts/client/ArtMeshRenderer.class");
        ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(pr)).accept(cn, 0); int n = 0;
        for (FieldNode f : cn.fields) if (f.name.equals("gm") || f.name.equals("gGlow") || f.name.equals("gVis") || f.name.equals("HALO")) f.access = pub(f.access);
        for (MethodNode m : cn.methods) {
            if (m.name.equals("animate") || m.name.equals("halo")) m.access = pub(m.access);
            if (m.name.equals("m_108829_")) for (AbstractInsnNode i : m.instructions.toArray())
                if (i instanceof MethodInsnNode mi && mi.owner.equals("ru/tvink/stalarts/client/GltfArts") && mi.name.equals("renderMesh")) { mi.owner = "ru/tvink/stalarts/client/GpuArt"; mi.name = "render"; n++; }
        }
        for (InnerClassNode ic : cn.innerClasses) if (ic.name.endsWith("$Mesh")) ic.access = pub(ic.access);
        ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(pr, w.toByteArray());
        Path pm = Paths.get(dir, "ru/tvink/stalarts/client/ArtMeshRenderer$Mesh.class");
        ClassNode mn = new ClassNode(); new ClassReader(Files.readAllBytes(pm)).accept(mn, 0);
        mn.access = pub(mn.access); for (FieldNode f : mn.fields) f.access = pub(f.access);
        for (MethodNode m : mn.methods) if (m.name.equals("<init>")) m.access = pub(m.access);
        for (InnerClassNode ic : mn.innerClasses) if (ic.name.endsWith("$Mesh")) ic.access = pub(ic.access);
        w = new ClassWriter(0); mn.accept(w); Files.write(pm, w.toByteArray());
        System.out.println("gpu redirect " + n);
    }
}
