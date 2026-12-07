import java.net.*; import java.nio.file.*; import java.util.*;
public class VLoad { public static void main(String[] a) throws Exception {
  List<URL> u = new ArrayList<>(); for (String p : a[0].split(":")) if (!p.isEmpty()) u.add(Paths.get(p).toUri().toURL());
  URLClassLoader cl = new URLClassLoader(u.toArray(new URL[0]), null);
  for (int i = 1; i < a.length; i++) { try { Class<?> c = Class.forName(a[i], false, cl); c.getDeclaredMethods(); java.lang.invoke.MethodHandles.lookup(); 
      try { Class.forName(a[i], true, cl); } catch (ExceptionInInitializerError | NoClassDefFoundError e) { }
      System.out.println("ok " + a[i]); } catch (VerifyError e) { System.out.println("VERIFY " + a[i] + " " + e.getMessage().split("\n")[0]); } catch (Throwable t) { System.out.println("other " + a[i] + " " + t); } }
}}
