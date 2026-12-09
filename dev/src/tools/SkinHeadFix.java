import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*;
import java.util.*;

/** Убирает из SuitMeshClient.SKIN_HEAD костюмы, у которых голова целиком закрыта (иначе поверх рисуется голова скина). */
public class SkinHeadFix {
    public static void main(String[] a) throws Exception {
        byte[] in = Files.readAllBytes(Path.of(a[0]));
        Set<String> remove = new HashSet<>(Arrays.asList(a[2].split(",")));
        ClassNode cn = new ClassNode(); new ClassReader(in).accept(cn, 0);
        String owner = cn.name;
        for (MethodNode m : cn.methods) {
            if (!m.name.equals("<clinit>")) continue;
            List<LdcInsnNode> pending = new ArrayList<>();
            for (AbstractInsnNode i : m.instructions) {
                if (i instanceof LdcInsnNode l && l.cst instanceof String) pending.add(l);
                if (i instanceof FieldInsnNode f && f.getOpcode() == Opcodes.PUTSTATIC) {
                    if (f.owner.equals(owner) && f.name.equals("SKIN_HEAD")) {
                        int n = 0;
                        for (LdcInsnNode l : pending) if (remove.contains(l.cst)) { l.cst = "~" + l.cst; n++; }
                        System.out.println("SKIN_HEAD: убрано " + n);
                        pending.clear();
                        break;          // только первое присваивание (Set.of …)
                    }
                    pending.clear();
                }
            }
        }
        ClassWriter cw = new ClassWriter(0); cn.accept(cw);
        Files.write(Path.of(a[1]), cw.toByteArray());
    }
}
