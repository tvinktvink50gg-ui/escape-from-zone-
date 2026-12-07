import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.nio.file.*; import java.util.*;

/** Удаляет вызовы Level.addParticle / ServerLevel.sendParticles в указанных методах класса. */
public class NoParticles {
    public static void main(String[] a) throws Exception {
        byte[] b = Files.readAllBytes(Path.of(a[0]));
        Set<String> methods = new HashSet<>(Arrays.asList(a).subList(2, a.length));
        ClassNode cn = new ClassNode(); new ClassReader(b).accept(cn, 0);
        int n = 0;
        for (MethodNode m : cn.methods) {
            if (!methods.contains(m.name)) continue;
            for (AbstractInsnNode in : m.instructions.toArray()) {
                if (!(in instanceof MethodInsnNode mi)) continue;
                InsnList rep = new InsnList();
                if (mi.desc.equals("(Lnet/minecraft/core/particles/ParticleOptions;DDDDDD)V")) {
                    for (int i = 0; i < 6; i++) rep.add(new InsnNode(Opcodes.POP2));
                    rep.add(new InsnNode(Opcodes.POP)); rep.add(new InsnNode(Opcodes.POP));
                } else if (mi.desc.equals("(Lnet/minecraft/core/particles/ParticleOptions;DDDIDDDD)I")) {
                    for (int i = 0; i < 4; i++) rep.add(new InsnNode(Opcodes.POP2));
                    rep.add(new InsnNode(Opcodes.POP));
                    for (int i = 0; i < 3; i++) rep.add(new InsnNode(Opcodes.POP2));
                    rep.add(new InsnNode(Opcodes.POP)); rep.add(new InsnNode(Opcodes.POP));
                    rep.add(new InsnNode(Opcodes.ICONST_0));
                } else continue;
                m.instructions.insert(mi, rep); m.instructions.remove(mi); n++;
            }
        }
        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS);
        cn.accept(cw);
        Files.write(Path.of(a[1]), cw.toByteArray());
        System.out.println("убрано вызовов частиц: " + n);
    }
}
