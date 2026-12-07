import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
public class Perf {
    public static void main(String[] a) throws Exception {
        // a0 GltfArts in, a1 out, a2 GltfArtsImpl in, a3 out
        ClassNode cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(a[0]))).accept(cn, 0);
        for (MethodNode m : cn.methods) if (m.name.equals("skipHalo")) {
            m.instructions.clear(); m.tryCatchBlocks.clear(); if (m.localVariables != null) m.localVariables.clear();
            m.instructions.add(new InsnNode(Opcodes.ICONST_0)); m.instructions.add(new InsnNode(Opcodes.IRETURN)); m.maxStack = 1; System.out.println("skipHalo: без StackWalker");
        }
        ClassWriter w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[1]), w.toByteArray());
        cn = new ClassNode(); new ClassReader(Files.readAllBytes(Paths.get(a[2]))).accept(cn, 0);
        for (MethodNode m : cn.methods) if (m.name.equals("render") && m.desc.startsWith("(Lru/tvink/stalarts/client/ArtMeshRenderer;")) {
            // glTF-рендер только в своей руке; на земле/в рамке/у других — лёгкий artmesh
            InsnList l = new InsnList(); LabelNode ok = new LabelNode();
            l.add(new VarInsnNode(Opcodes.ALOAD, 2));
            l.add(new FieldInsnNode(Opcodes.GETSTATIC, "net/minecraft/world/item/ItemDisplayContext", "FIRST_PERSON_RIGHT_HAND", "Lnet/minecraft/world/item/ItemDisplayContext;"));
            l.add(new JumpInsnNode(Opcodes.IF_ACMPEQ, ok));
            l.add(new VarInsnNode(Opcodes.ALOAD, 2));
            l.add(new FieldInsnNode(Opcodes.GETSTATIC, "net/minecraft/world/item/ItemDisplayContext", "FIRST_PERSON_LEFT_HAND", "Lnet/minecraft/world/item/ItemDisplayContext;"));
            l.add(new JumpInsnNode(Opcodes.IF_ACMPEQ, ok));
            l.add(new InsnNode(Opcodes.ICONST_0)); l.add(new InsnNode(Opcodes.IRETURN));
            l.add(ok); l.add(new FrameNode(Opcodes.F_SAME, 0, null, 0, null));
            m.instructions.insert(l); System.out.println("glTF только в руке");
        }
        w = new ClassWriter(0); cn.accept(w); Files.write(Paths.get(a[3]), w.toByteArray());
    }
}
