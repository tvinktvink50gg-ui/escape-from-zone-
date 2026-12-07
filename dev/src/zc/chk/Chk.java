import org.objectweb.asm.*;
import java.util.*; import java.util.zip.*; import java.io.*; import java.nio.file.*;
public class Chk {
  static Map<String,ClassNode2> lib=new HashMap<>();
  static class ClassNode2{String sup; String[] itf; Set<String> m=new HashSet<>(), f=new HashSet<>();}
  static void load(String jar)throws Exception{ try(ZipFile z=new ZipFile(jar)){ for(var e:Collections.list(z.entries())){ if(!e.getName().endsWith(".class"))continue;
    ClassReader r=new ClassReader(z.getInputStream(e)); ClassNode2 n=new ClassNode2(); 
    r.accept(new ClassVisitor(Opcodes.ASM9){
      public void visit(int v,int a,String name,String s,String sup,String[] itf){n.sup=sup;n.itf=itf;lib.put(name,n);}
      public MethodVisitor visitMethod(int a,String nm,String d,String s,String[] ex){n.m.add(nm+d);return null;}
      public FieldVisitor visitField(int a,String nm,String d,String s,Object v){n.f.add(nm);return null;}},ClassReader.SKIP_CODE);}}}
  static boolean has(String o,String key,boolean meth){ Deque<String> q=new ArrayDeque<>(List.of(o)); while(!q.isEmpty()){String c=q.poll(); ClassNode2 n=lib.get(c); if(n==null){ if(c.startsWith("java/")){ if(key.startsWith("equals")||key.startsWith("hashCode")||key.startsWith("toString")||key.startsWith("getClass"))return true; continue;} if(!c.startsWith("net/minecraft")) return true; continue;}
      if(meth?n.m.contains(key):n.f.contains(key))return true; if(n.sup!=null)q.add(n.sup); if(n.itf!=null)q.addAll(List.of(n.itf));} return false;}
  public static void main(String[] a)throws Exception{
    for(int i=1;i<a.length;i++)load(a[i]);
    Set<String> miss=new TreeSet<>();
    Files.walk(Path.of(a[0])).filter(p->p.toString().endsWith(".class")).forEach(p->{ try{
      String self=p.toString();
      new ClassReader(Files.readAllBytes(p)).accept(new ClassVisitor(Opcodes.ASM9){
        public MethodVisitor visitMethod(int ac,String nm,String d,String s,String[] ex){return new MethodVisitor(Opcodes.ASM9){
          void chk(String o,String n,String desc,boolean m){ if(o.startsWith("[")) return; if(!(o.startsWith("net/minecraftforge")||o.startsWith("net/minecraft/")))return;
            if(!lib.containsKey(o)){miss.add("CLASS "+o);return;} if(!has(o,m?n+desc:n,m))miss.add((m?"M ":"F ")+o+"."+n+(m?desc:""));}
          public void visitMethodInsn(int op,String o,String n,String desc,boolean itf){chk(o,n,desc,true);}
          public void visitFieldInsn(int op,String o,String n,String desc){chk(o,n,desc,false);}
          public void visitTypeInsn(int op,String t){ if((t.startsWith("net/minecraftforge")||t.startsWith("net/minecraft/"))&&!lib.containsKey(t))miss.add("CLASS "+t);}
        };}},0);}catch(Exception e){throw new RuntimeException(e);}});
    miss.forEach(System.out::println);
  }}
