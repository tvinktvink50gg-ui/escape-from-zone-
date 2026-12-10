import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;

/** Добавляет id костюмов в SuitMeshClient.AVAILABLE: после присваивания AVAILABLE = SuitAdd.add(AVAILABLE, id). */
public class AddSuit {
    public static void main(String[] a) throws Exception {
        byte[] in = Files.readAllBytes(Path.of(a[0]));
        ClassNode cn = new ClassNode(); new ClassReader(in).accept(cn, 0);
        String owner = cn.name;
        for (MethodNode m : cn.methods) {
            if (!m.name.equals("<clinit>")) continue;
            for (AbstractInsnNode i : m.instructions) {
                if (i instanceof FieldInsnNode f && f.getOpcode() == Opcodes.PUTSTATIC && f.owner.equals(owner) && f.name.equals("AVAILABLE")) {
                    InsnList l = new InsnList();
                    for (String id : a[2].split(",")) {
                        l.add(new FieldInsnNode(Opcodes.GETSTATIC, owner, "AVAILABLE", "Ljava/util/Set;"));
                        l.add(new LdcInsnNode(id));
                        l.add(new MethodInsnNode(Opcodes.INVOKESTATIC, "ru/tvink/stalzone/client/SuitAdd", "add", "(Ljava/util/Set;Ljava/lang/String;)Ljava/util/Set;", false));
                        l.add(new FieldInsnNode(Opcodes.PUTSTATIC, owner, "AVAILABLE", "Ljava/util/Set;"));
                    }
                    m.instructions.insert(f, l);
                    System.out.println("AVAILABLE += " + a[2]);
                    break;
                }
            }
        }
        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS); cn.accept(cw);
        Files.write(Path.of(a[1]), cw.toByteArray());
    }
}
