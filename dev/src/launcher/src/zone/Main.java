package zone;

import javax.swing.*;
import java.awt.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;

/** Лаунчер «Сталкер: Зона». */
public final class Main {
    static Bridge BRIDGE; static Path DATA, GAME; static Properties CFG = new Properties(); static Map<String, Object> MAN;
    static JLabel status; static JProgressBar bar; static JButton play, test, solo, upd; static JTextField nick; static JSpinner ram; static JTextArea news; static JFrame frame;

    public static void main(String[] a) throws Exception {
        if (a.length > 0 && a[0].equals("publish")) { Pack.publish(a); return; }
        if (a.length > 1 && a[0].equals("hash")) { System.out.println(Pack.sha256(a[1])); return; }
        String app = System.getenv("APPDATA");
        DATA = Paths.get(app != null ? app : System.getProperty("user.home"), ".stalker-zone");
        Files.createDirectories(DATA);
        try (var in = Files.newInputStream(DATA.resolve("launcher.properties"))) { CFG.load(in); } catch (IOException ignored) {}
        if (CFG.getProperty("gameRoot") != null) GAME = Paths.get(CFG.getProperty("gameRoot"));
        else if (Files.isDirectory(DATA.resolve("minecraft"))) { GAME = DATA; CFG.setProperty("gameRoot", DATA.toString()); save(); }
        SwingUtilities.invokeLater(Main::ui);
        new Thread(Main::loadManifest, "manifest").start();
    }

    static String manifestUrl() {
        Path local = Paths.get("zone-launcher.cfg");
        try { local = Paths.get(Main.class.getProtectionDomain().getCodeSource().getLocation().toURI()).getParent().resolve("zone-launcher.cfg"); } catch (Exception ignored) {}    // рядом с лаунчером можно переопределить адрес манифеста
        try { if (Files.exists(local)) return Files.readString(local).trim(); } catch (IOException ignored) {}
        try (var in = Main.class.getResourceAsStream("/zone.properties")) { Properties p = new Properties(); p.load(new InputStreamReader(in, "UTF-8")); return p.getProperty("manifest"); }
        catch (Exception e) { return null; }
    }

    static void save() { try (var out = Files.newOutputStream(DATA.resolve("launcher.properties"))) { CFG.store(out, "ZoneLauncher"); } catch (IOException ignored) {} }

    static final Color BG = new Color(18, 20, 16), FG = new Color(214, 206, 170), ACC = new Color(196, 160, 60), DIM = new Color(120, 118, 96);

    static void ui() {
        frame = new JFrame("Escape from Zone");
        frame.setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        try { frame.setIconImage(javax.imageio.ImageIO.read(Main.class.getResourceAsStream("/icon.png"))); } catch (Exception ignored) {}
        JPanel root = new JPanel(new BorderLayout()) {
            @Override protected void paintComponent(Graphics g0) {
                Graphics2D g = (Graphics2D) g0; int w = getWidth(), h = getHeight();
                g.setPaint(new GradientPaint(0, 0, new Color(40, 44, 30), 0, h, new Color(10, 11, 9))); g.fillRect(0, 0, w, h);
                Random r = new Random(7); g.setColor(new Color(255, 255, 255, 10));
                for (int i = 0; i < 1400; i++) g.fillRect(r.nextInt(w), r.nextInt(h), 1, 1);
                g.setColor(new Color(196, 160, 60, 28)); g.setStroke(new BasicStroke(3));
                int cx = w - 150, cy = 150; for (int k = 0; k < 3; k++) g.fillArc(cx - 90, cy - 90, 180, 180, 90 + k * 120 - 30, 60);
                g.fillOval(cx - 16, cy - 16, 32, 32);
            }
        };
        root.setBorder(BorderFactory.createEmptyBorder(24, 28, 22, 28));
        JLabel title = new JLabel("ESCAPE FROM ZONE"); title.setFont(new Font("Dialog", Font.BOLD, 40)); title.setForeground(ACC);
        JLabel sub = new JLabel("Добро пожаловать в Зону, сталкер."); sub.setForeground(DIM); sub.setFont(new Font("Dialog", Font.PLAIN, 14));
        JPanel top = new JPanel(new GridLayout(2, 1)); top.setOpaque(false); top.add(title); top.add(sub);
        news = new JTextArea("Загрузка новостей…"); news.setEditable(false); news.setLineWrap(true); news.setWrapStyleWord(true);
        news.setOpaque(false); news.setForeground(FG); news.setFont(new Font("Dialog", Font.PLAIN, 14));
        JScrollPane sp = new JScrollPane(news); sp.setOpaque(false); sp.getViewport().setOpaque(false); sp.setBorder(BorderFactory.createMatteBorder(1, 0, 1, 0, new Color(90, 84, 60)));

        nick = field(CFG.getProperty("nick", ""));
        ram = new JSpinner(new SpinnerNumberModel(Math.max(3, Math.min(Integer.parseInt(CFG.getProperty("ram", String.valueOf(recRam()))), maxRam())), 3, maxRam(), 1));
        status = new JLabel(" "); status.setForeground(FG);
        bar = new JProgressBar(0, 1000); bar.setStringPainted(false); bar.setForeground(ACC); bar.setBackground(new Color(30, 32, 26)); bar.setBorderPainted(false);
        play = btn("ИГРАТЬ"); play.setEnabled(false); play.addActionListener(e -> start("release"));
        test = btn("ТЕСТ-СЕРВЕР"); test.setVisible(false); test.addActionListener(e -> start("test"));
        solo = btn("ОДИНОЧНАЯ"); solo.setVisible(false); solo.setToolTipText("Тестовая сборка в отдельной папке game-solo: одиночная игра, без сервера, свои правки не стираются");
        solo.addActionListener(e -> start("solo"));
        JButton admin = new JButton("⚙ Настройки"); admin.setFocusPainted(false); admin.setForeground(FG); admin.setBackground(new Color(40, 42, 34)); admin.setBorder(BorderFactory.createEmptyBorder(8, 14, 8, 14));
        admin.addActionListener(e -> settings());
        upd = new JButton("⟳ Обновить сборку"); upd.setFocusPainted(false); upd.setForeground(FG); upd.setBackground(new Color(40, 42, 34)); upd.setBorder(BorderFactory.createEmptyBorder(8, 14, 8, 14));
        upd.setEnabled(false); upd.addActionListener(e -> update());

        JPanel form = new JPanel(new FlowLayout(FlowLayout.LEFT, 10, 0)); form.setOpaque(false);
        form.add(lbl("Ник:")); form.add(nick); form.add(admin); form.add(upd);
        JPanel btns = new JPanel(new FlowLayout(FlowLayout.RIGHT, 10, 0)); btns.setOpaque(false); btns.add(solo); btns.add(test); btns.add(play);
        JPanel south = new JPanel(new BorderLayout(0, 8)); south.setOpaque(false);
        JPanel row = new JPanel(new BorderLayout()); row.setOpaque(false); row.add(form, BorderLayout.WEST); row.add(btns, BorderLayout.EAST);
        south.add(status, BorderLayout.NORTH); south.add(bar, BorderLayout.CENTER); south.add(row, BorderLayout.SOUTH);
        root.add(top, BorderLayout.NORTH); root.add(sp, BorderLayout.CENTER); root.add(south, BorderLayout.SOUTH);
        frame.setContentPane(root); frame.setSize(960, 580); frame.setLocationRelativeTo(null); frame.setVisible(true);
        if (GAME == null) chooseRoot(true);
    }

    static JTextField field(String v) { JTextField f = new JTextField(v, 14); f.setBackground(new Color(30, 32, 26)); f.setForeground(FG); f.setCaretColor(FG); f.setBorder(BorderFactory.createCompoundBorder(BorderFactory.createLineBorder(new Color(90, 84, 60)), BorderFactory.createEmptyBorder(4, 6, 4, 6))); return f; }
    static JLabel lbl(String s) { JLabel l = new JLabel(s); l.setForeground(FG); return l; }
    static JButton btn(String s) { JButton b = new JButton(s); b.setFont(new Font("Dialog", Font.BOLD, 18)); b.setForeground(new Color(20, 20, 14)); b.setBackground(ACC); b.setFocusPainted(false); b.setBorder(BorderFactory.createEmptyBorder(10, 28, 10, 28)); return b; }
    static void ui(Runnable r) { SwingUtilities.invokeLater(r); }
    static void say(String s) { ui(() -> status.setText(s)); }
    static void prog(long d, long t) { ui(() -> bar.setValue((int) (1000.0 * d / Math.max(1, t)))); }

    static void loadManifest() {
        String url = manifestUrl();
        try {
            if (url == null || url.isBlank() || url.contains("ЗАДАТЬ")) throw new IOException("не задан адрес обновлений");
            MAN = Json.obj(Json.parse(Net.text(url)));
            String n = Json.str(MAN, "news");
            ui(() -> { news.setText(n == null || n.isBlank() ? "Новостей пока нет." : n); play.setEnabled(true); upd.setEnabled(true); refreshAdmin(); say("Готов к запуску"); closedCheck(); });
            new Thread(Main::checkUpdates, "check").start();
            autoBridge();
            new Thread(Main::weakHw, "hw").start();   // видеокарту узнаём заранее, чтобы запуск и настройки не ждали
            new Thread(Main::selfUpdateExe, "exe").start();
        } catch (Exception e) { ui(() -> news.setText("Не удалось получить обновления: " + e.getMessage() + "\nПроверь интернет и перезапусти лаунчер.")); say("Нет связи с сервером обновлений"); }
    }

    static int totalGb() { return (int) (((com.sun.management.OperatingSystemMXBean) java.lang.management.ManagementFactory.getOperatingSystemMXBean()).getTotalMemorySize() / (1L << 30)); }
    static int maxRam() { return Math.max(4, totalGb() - 2); }
    /** Рекомендация: сборка тяжёлая, но системе нужно оставить память. */
    static int recRam() { int t = totalGb(); return t >= 32 ? 10 : t >= 24 ? 8 : t >= 16 ? 7 : t >= 12 ? 6 : t >= 8 ? 4 : 3; }

    // ------------------------------------------------------------ «Слабый ПК»
    static volatile Boolean WEAK;

    /** Слабый компьютер: меньше 8 ГБ памяти, меньше 4 потоков или только встроенная графика. */
    static boolean weakHw() {
        if (WEAK != null) return WEAK;
        String gpu = "";
        try {
            if (Mc.os().equals("windows")) {
                Process p = new ProcessBuilder("powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name").redirectErrorStream(true).start();
                if (p.waitFor(10, java.util.concurrent.TimeUnit.SECONDS)) gpu = new String(p.getInputStream().readAllBytes()); else p.destroyForcibly();
            }
        } catch (Exception ignored) {}
        String g = gpu.toLowerCase();
        boolean discrete = g.matches("(?s).*(nvidia|geforce|quadro|rtx|gtx|radeon rx|radeon pro|arc a|arc b).*");
        boolean integrated = g.matches("(?s).*(intel|uhd|iris|radeon\\(tm\\) graphics|radeon graphics|vega).*");
        int cores = Runtime.getRuntime().availableProcessors();
        WEAK = totalGb() < 7 || cores < 4 || (!discrete && integrated);
        return WEAK;
    }

    static boolean lowPc() {
        String m = CFG.getProperty("lowpc", "auto");
        return m.equals("on") || (m.equals("auto") && weakHw());
    }

    /** Один раз на папку игры: лёгкие настройки графики. Потом игрок может менять их сам — лаунчер их больше не трогает. */
    static void lowSettings(Path game) {
        Path mark = game.resolve(".lowpc-applied");
        if (Files.exists(mark)) return;
        try {
            Path opt = game.resolve("options.txt");
            Map<String, String> set = new LinkedHashMap<>();
            set.put("renderDistance", "8"); set.put("simulationDistance", "6"); set.put("graphicsMode", "0"); set.put("particles", "1");
            set.put("entityDistanceScaling", "0.75"); set.put("biomeBlendRadius", "1"); set.put("entityShadows", "false"); set.put("mipmapLevels", "2");
            List<String> lines = Files.exists(opt) ? new ArrayList<>(Files.readAllLines(opt)) : new ArrayList<>();
            for (int i = 0; i < lines.size(); i++) {
                int k = lines.get(i).indexOf(':'); if (k < 0) continue;
                String v = set.remove(lines.get(i).substring(0, k)); if (v != null) lines.set(i, lines.get(i).substring(0, k + 1) + v);
            }
            for (var e : set.entrySet()) lines.add(e.getKey() + ":" + e.getValue());
            Files.write(opt, lines);
            Path oc = game.resolve("config/oculus.properties");                   // шейдеры выключены
            Files.createDirectories(oc.getParent());
            List<String> ol = Files.exists(oc) ? new ArrayList<>(Files.readAllLines(oc)) : new ArrayList<>();
            ol.removeIf(l -> l.startsWith("enableShaders")); ol.add("enableShaders=false");
            Files.write(oc, ol);
            Files.writeString(mark, "applied");
            say("Слабый ПК: включены лёгкие настройки графики.");
        } catch (IOException ignored) {}
    }

    static void settings() {
        JDialog d = new JDialog(frame, "Настройки", true); JPanel p = new JPanel(new GridBagLayout()); p.setBackground(BG); p.setBorder(BorderFactory.createEmptyBorder(16, 18, 16, 18));
        GridBagConstraints c = new GridBagConstraints(); c.insets = new Insets(6, 6, 6, 6); c.anchor = GridBagConstraints.WEST; c.fill = GridBagConstraints.HORIZONTAL;
        JSlider sl = new JSlider(3, maxRam(), ((Number) ram.getValue()).intValue()); sl.setMajorTickSpacing(Math.max(1, maxRam() / 8)); sl.setPaintTicks(true); sl.setPaintLabels(true); sl.setSnapToTicks(false); sl.setBackground(BG); sl.setForeground(FG);
        JLabel rl = lbl(""); Runnable upd = () -> rl.setText("Оперативная память: " + sl.getValue() + " ГБ  (у компьютера " + totalGb() + " ГБ, рекомендуем " + recRam() + " ГБ)"); upd.run(); sl.addChangeListener(e -> upd.run());
        JCheckBox fs = new JCheckBox("Запускать в полноэкранном режиме", Boolean.parseBoolean(CFG.getProperty("fullscreen", "false"))); fs.setBackground(BG); fs.setForeground(FG);
        JButton rec = new JButton("Рекомендуемое"); rec.addActionListener(e -> sl.setValue(recRam()));
        JButton folder = new JButton("Открыть папку игры"); folder.addActionListener(e -> { try { Files.createDirectories(GAME.resolve("game")); Desktop.getDesktop().open(GAME.resolve("game").toFile()); } catch (Exception ignored) {} });
        JButton where = new JButton("Папка игры: " + GAME + " — изменить…"); where.addActionListener(e -> { d.dispose(); chooseRoot(false); });
        JButton code = new JButton("Код администратора…"); code.addActionListener(e -> adminCode());
        JButton srv = new JButton("Сервер exaroton…"); srv.setVisible(isAdmin()); srv.addActionListener(e -> { d.dispose(); serverPanel(); });
        JButton soloDir = new JButton("Папка одиночной сборки"); soloDir.setVisible(isAdmin());
        soloDir.addActionListener(e -> { try { Files.createDirectories(GAME.resolve("game-solo")); Desktop.getDesktop().open(GAME.resolve("game-solo").toFile()); } catch (Exception ignored) {} });
        JButton soloUpd = new JButton("Одиночная: обновить из теста…"); soloUpd.setVisible(isAdmin()); soloUpd.addActionListener(e -> { d.dispose(); soloUpdate(); });
        String[] lpModes = {"auto", "on", "off"};
        JComboBox<String> lp = new JComboBox<>(new String[]{"Слабый ПК: авто (" + (weakHw() ? "включится" : "не нужен") + ")", "Слабый ПК: всегда", "Слабый ПК: никогда"});
        lp.setSelectedIndex(Math.max(0, java.util.Arrays.asList(lpModes).indexOf(CFG.getProperty("lowpc", "auto"))));
        lp.setToolTipText("Упрощённые модели вдали, меньше дальность прорисовки и частиц, шейдеры выключены. Авто — включается сам на слабом компьютере.");
        JButton ok = btn("Сохранить"); ok.addActionListener(e -> { ram.setValue(sl.getValue()); CFG.setProperty("ram", String.valueOf(sl.getValue())); CFG.setProperty("fullscreen", String.valueOf(fs.isSelected())); CFG.setProperty("lowpc", lpModes[lp.getSelectedIndex()]); save(); d.dispose(); });
        c.gridx = 0; c.gridy = 0; c.gridwidth = 2; p.add(rl, c); c.gridy++; p.add(sl, c); c.gridy++; c.gridwidth = 1; p.add(rec, c); c.gridx = 1; p.add(fs, c);
        c.gridx = 0; c.gridy++; p.add(folder, c); c.gridx = 1; p.add(code, c); c.gridx = 0; c.gridy++; p.add(srv, c); c.gridx = 1; p.add(soloDir, c); c.gridx = 0; c.gridy++; p.add(soloUpd, c); c.gridy++; c.gridwidth = 2; p.add(lp, c); c.gridy++; p.add(where, c); c.gridwidth = 1; c.gridy++; c.gridwidth = 2; c.anchor = GridBagConstraints.EAST; c.fill = GridBagConstraints.NONE; p.add(ok, c);
        d.setContentPane(p); d.pack(); d.setLocationRelativeTo(frame); d.setVisible(true);
    }

    static boolean isAdmin() {
        try { String code = CFG.getProperty("admin", ""); if (code.isEmpty() || MAN == null) return false;
            String h = Pack.sha256(code); for (Object o : Json.arr(MAN.get("admins"))) if (h.equalsIgnoreCase(o.toString())) return true; } catch (Exception ignored) {}
        return false;
    }
    /** Основной сервер можно временно закрыть флагом "closed" в манифесте. */
    static void closedCheck() {
        try {
            Map<String, Object> rel = Json.obj(Json.obj(MAN.get("channels")).get("release"));
            if (Boolean.TRUE.equals(rel.get("closed"))) {
                play.setText("СЕРВЕР ЗАКРЫТ"); play.setEnabled(false);
                String msg = Json.str(rel, "closedMessage");
                say(msg != null ? msg : "Основной сервер временно закрыт. Игра идёт на тестовом сервере — нужен код (⚙ Настройки → Код администратора).");
            } else { play.setText("ИГРАТЬ"); }
        } catch (Exception ignored) {}
    }

    static void refreshAdmin() { boolean t = isAdmin() && MAN != null && Json.obj(MAN.getOrDefault("channels", Map.of())).containsKey("test");
        test.setVisible(t); solo.setVisible(t); frame.revalidate(); }
    static void adminCode() {
        String c = JOptionPane.showInputDialog(frame, "Код администратора:", CFG.getProperty("admin", ""));
        if (c == null) return; CFG.setProperty("admin", c.trim()); save(); refreshAdmin();
        if (!c.isBlank() && !isAdmin()) JOptionPane.showMessageDialog(frame, "Код не подошёл.");
        closedCheck();
    }

    static void start(String chan) {
        String n = nick.getText().trim();
        if (!n.matches("[A-Za-z0-9_]{3,16}")) { JOptionPane.showMessageDialog(frame, "Ник: 3–16 символов, латиница, цифры и _"); return; }
        CFG.setProperty("nick", n); CFG.setProperty("ram", ram.getValue().toString()); save();
        play.setEnabled(false); test.setEnabled(false); solo.setEnabled(false);
        boolean single = chan.equals("solo");
        new Thread(() -> {
            try {
                Map<String, Object> ch = Json.obj(Json.obj(MAN.get("channels")).get(single ? "test" : chan));
                Path mc = GAME.resolve("minecraft"), game = GAME.resolve(single ? "game-solo" : chan.equals("release") ? "game" : "game-test");
                Files.createDirectories(game);
                Path java = Paths.get(System.getProperty("java.home"), "bin", Mc.os().equals("windows") ? "javaw.exe" : "java");
                Path javaCli = Paths.get(System.getProperty("java.home"), "bin", Mc.os().equals("windows") ? "java.exe" : "java");
                Mc m = new Mc(mc, Main::say, Main::prog);
                String ver = Json.str(MAN, "minecraft");
                m.vanilla(ver);
                String id = m.forge(ver, Json.str(MAN, "forge"), Json.str(MAN, "forgeInstaller"), javaCli);
                if (single) Pack.fill(ch, game, false, Main::say, Main::prog); else Pack.sync(ch, game, Main::say, Main::prog);
                Net.saveCache();
                say("Запуск игры…"); prog(1, 1);
                List<String> cmd = m.command(id, java, game, n, ((Number) ram.getValue()).intValue() * 1024, single ? null : Json.str(ch, "server"));
                if (Boolean.parseBoolean(CFG.getProperty("fullscreen", "false"))) cmd.add("--fullscreen");
                if (lowPc()) { cmd.add(1, "-Dzone.lowpc=true"); lowSettings(game); }
                long t0 = System.currentTimeMillis();
                Process proc = new ProcessBuilder(cmd).directory(game.toFile()).redirectErrorStream(true).redirectOutput(game.resolve("launcher-game.log").toFile()).start();
                Thread.sleep(3000);
                ui(() -> { frame.setVisible(BRIDGE != null); frame.setState(Frame.ICONIFIED); play.setEnabled(true); test.setEnabled(true); solo.setEnabled(true); closedCheck(); say(single ? "Одиночная игра запущена (папка game-solo)." : "Игра запущена."); });
                int code = proc.waitFor();
                if (code == 0 && BRIDGE == null) System.exit(0);
                if (code != 0) crashed(game, t0, code);
            } catch (Throwable e) {
                e.printStackTrace();
                try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(DATA.resolve("launcher-error.log")))) { e.printStackTrace(w); } catch (IOException ignored) {}
                ui(() -> { JOptionPane.showMessageDialog(frame, "Ошибка: " + e + "\nПодробности: " + DATA.resolve("launcher-error.log")); play.setEnabled(true); test.setEnabled(true); solo.setEnabled(true); closedCheck(); });
                say("Ошибка");
            }
        }, "start").start();
    }

    /** Одиночная сборка: подтянуть свежие файлы тестовой сборки (лишнее и свои моды не трогаем). */
    static void soloUpdate() {
        int r = JOptionPane.showConfirmDialog(frame, "<html>Скачать в одиночную сборку (папка game-solo) свежие файлы тестовой сборки?<br>"
                + "Файлы с теми же именами заменятся версиями из теста.<br>Добавленные тобой моды, миры и настройки останутся.</html>", "Одиночная сборка", JOptionPane.OK_CANCEL_OPTION);
        if (r != JOptionPane.OK_OPTION) return;
        solo.setEnabled(false);
        new Thread(() -> {
            try {
                MAN = Json.obj(Json.parse(Net.text(manifestUrl())));
                Path game = GAME.resolve("game-solo"); Files.createDirectories(game);
                int n = Pack.fill(Json.obj(Json.obj(MAN.get("channels")).get("test")), game, true, Main::say, Main::prog); prog(1, 1);
                say("Одиночная сборка обновлена: файлов — " + n + ".");
            } catch (Throwable e) { ui(() -> JOptionPane.showMessageDialog(frame, "Не удалось обновить: " + e.getMessage())); say("Ошибка обновления"); }
            ui(() -> solo.setEnabled(true));
        }, "solo-update").start();
    }

    /** Админ: обновление сервера exaroton из лаунчера. */
    static void serverPanel() {
        JDialog d = new JDialog(frame, "Сервер exaroton", false); JPanel p = new JPanel(new GridBagLayout()); p.setBackground(BG); p.setBorder(BorderFactory.createEmptyBorder(16, 18, 16, 18));
        GridBagConstraints c = new GridBagConstraints(); c.insets = new Insets(5, 6, 5, 6); c.anchor = GridBagConstraints.WEST; c.fill = GridBagConstraints.HORIZONTAL;
        JPasswordField key = new JPasswordField(CFG.getProperty("exaKey", ""), 34);
        JComboBox<String> box = new JComboBox<>(); List<Map<String, Object>> list = new ArrayList<>();
        JComboBox<String> chan = new JComboBox<>(new String[]{"Основная сборка (ИГРАТЬ)", "Тестовая сборка (ТЕСТ-СЕРВЕР)"});
        JLabel st = lbl("Вставь API-ключ из exaroton.com/account и нажми «Найти серверы»."); JProgressBar pb = new JProgressBar(0, 1000);
        JButton find = new JButton("Найти серверы"), upd = btn("Обновить сервер"), crack = new JButton("Разрешить вход через лаунчер"), wl = new JButton("Добавить ник в whitelist…"), rs = new JButton("Перезапустить"), lg = new JButton("Скачать лог");
        Runnable[] load = new Runnable[1];
        java.util.function.Function<Runnable, java.awt.event.ActionListener> bg = r -> e -> new Thread(() -> {
            ui(() -> { for (JButton b : List.of(find, upd, crack, wl, rs, lg)) b.setEnabled(false); });
            try { r.run(); } catch (RuntimeException ex) {
                Throwable t = ex.getCause() != null ? ex.getCause() : ex;
                try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(DATA.resolve("server-error.log")))) { t.printStackTrace(w); } catch (IOException ignored) {}
                ui(() -> { st.setText("Ошибка: " + t.getMessage()); JOptionPane.showMessageDialog(d, "Ошибка: " + t.getMessage()); });
            }
            ui(() -> { for (JButton b : List.of(find, upd, crack, wl, rs, lg)) b.setEnabled(true); });
        }, "exaroton").start();
        java.util.function.Supplier<Exa> exa = () -> { String k = new String(key.getPassword()).trim(); CFG.setProperty("exaKey", k); save(); return new Exa(k); };
        java.util.function.Supplier<String> sid = () -> { int i = box.getSelectedIndex(); if (i < 0 || i >= list.size()) throw new RuntimeException(new IOException("Сначала нажми «Найти серверы»")); CFG.setProperty("exaServer" + chan.getSelectedIndex(), Json.str(list.get(i), "id")); save(); return Json.str(list.get(i), "id"); };
        load[0] = () -> { try {
            List<Object> s = exa.get().servers(); list.clear(); for (Object o : s) list.add(Json.obj(o));
            ui(() -> { box.removeAllItems(); for (var m : list) box.addItem(Json.str(m, "name") + "  —  " + Json.str(m, "address") + "  (" + stName(m) + ")");
                String want = CFG.getProperty("exaServer" + chan.getSelectedIndex(), "");
                for (int i = 0; i < list.size(); i++) if (want.equals(Json.str(list.get(i), "id"))) box.setSelectedIndex(i);
                st.setText(list.isEmpty() ? "Серверов нет — создай его на exaroton.com" : "Выбери сервер и действие."); });
        } catch (Exception ex) { throw new RuntimeException(ex); } };
        find.addActionListener(bg.apply(load[0]));
        chan.addActionListener(e -> { String want = CFG.getProperty("exaServer" + chan.getSelectedIndex(), ""); for (int i = 0; i < list.size(); i++) if (want.equals(Json.str(list.get(i), "id"))) box.setSelectedIndex(i); });
        upd.addActionListener(bg.apply(() -> { try {
            String id = sid.get(); String ch = chan.getSelectedIndex() == 0 ? "release" : "test";
            MAN = Json.obj(Json.parse(Net.text(manifestUrl())));
            Map<String, Object> m = Json.obj(Json.obj(MAN.get("channels")).get(ch));
            Path game = GAME.resolve(ch.equals("release") ? "game" : "game-test"); Files.createDirectories(game);
            java.util.function.Consumer<String> say = s -> ui(() -> st.setText(s)); java.util.function.BiConsumer<Long, Long> pr = (a, b) -> ui(() -> pb.setValue((int) (1000.0 * a / Math.max(1, b))));
            Pack.sync(m, game, say, pr);
            Exa x = exa.get(); x.stopAndWait(id, say); String res = x.sync(id, m, game, say, pr);
            say.accept("Запускаю сервер…"); x.restart(id, false); res += "\nСервер запускается (3–5 минут).";
            String r2 = res; ui(() -> { st.setText("Готово. " + r2.replace("\n", " ")); JOptionPane.showMessageDialog(d, "Сервер обновлён.\n" + r2); });
        } catch (Exception ex) { throw new RuntimeException(ex); } }));
        crack.addActionListener(bg.apply(() -> { try { exa.get().cracked(sid.get()); ui(() -> st.setText("Готово: вход через лаунчер разрешён (online-mode=false). Перезапусти сервер."));
        } catch (Exception ex) { throw new RuntimeException(new IOException(ex.getMessage() + ". Включи вручную: exaroton → Options → Cracked")); } }));
        wl.addActionListener(e -> { String n = JOptionPane.showInputDialog(d, "Ник игрока:"); if (n == null || n.isBlank()) return;
            bg.apply(() -> { try { Exa x = exa.get(); String id = sid.get(); x.command(id, "whitelist on"); x.command(id, "whitelist add " + n.trim()); ui(() -> st.setText("Добавлен в whitelist: " + n.trim())); } catch (Exception ex) { throw new RuntimeException(ex); } }).actionPerformed(e); });
        rs.addActionListener(bg.apply(() -> { try { Exa x = exa.get(); String id = sid.get(); int stt = 0; for (var s : x.servers()) if (id.equals(Json.str(s, "id"))) stt = ((Number) Json.obj(s).getOrDefault("status", 0)).intValue();
            x.restart(id, stt == 1); ui(() -> st.setText("Команда отправлена.")); } catch (Exception ex) { throw new RuntimeException(ex); } }));
        lg.addActionListener(bg.apply(() -> { try { Exa x = exa.get(); String id = sid.get();
            String log = x.log(id); if (log != null) Files.writeString(DATA.resolve("server-console.log"), log);
            int ss = x.status(id); if (ss != 0 && ss != 1) x.stopAndWait(id, s -> ui(() -> st.setText(s)));
            ui(() -> st.setText("Скачиваю логи сервера…"));
            Path out = DATA.resolve("server-logs"); Files.createDirectories(out);
            StringBuilder ls = new StringBuilder();
            for (String dir : List.of(".", "logs", "crash-reports")) { ls.append("== ").append(dir).append('\n'); for (String n : x.listAll(id, dir)) ls.append(n).append('\n'); }
            List<String> want = new ArrayList<>(List.of("logs/latest.log", "logs/debug.log"));
            List<String> cr = new ArrayList<>(x.list(id, "crash-reports")); Collections.sort(cr); if (!cr.isEmpty()) want.add("crash-reports/" + cr.get(cr.size() - 1));
            for (String n : x.list(id, ".")) if (n.startsWith("hs_err")) want.add(n);
            for (String w : want) { String t = x.read(id, w); if (t != null) { if (t.length() > 3_000_000) t = t.substring(t.length() - 3_000_000); Files.writeString(out.resolve(w.replace('/', '_')), t); } }
            Files.writeString(out.resolve("_files.txt"), ls + "\n" + x.diag);
            ui(() -> st.setText("Лог сохранён в папку лаунчера — напиши Claude, он посмотрит сам."));
        } catch (Exception ex) { throw new RuntimeException(ex); } }));
        JCheckBox br = new JCheckBox("Разрешить Claude работать с сервером через лаунчер (пока окно лаунчера открыто)"); br.setBackground(BG); br.setForeground(ACC);
        br.addActionListener(e -> {
            CFG.setProperty("bridge", String.valueOf(br.isSelected())); save();
            if (!br.isSelected()) { if (BRIDGE != null) BRIDGE.stop(); BRIDGE = null; st.setText("Мост для Claude выключен."); return; }
            new Thread(() -> { try { String id = sid.get(); Exa x = exa.get(); if (BRIDGE != null) BRIDGE.stop();
                BRIDGE = new Bridge(x, DATA, s -> ui(() -> st.setText(s))); BRIDGE.start(id);
                Files.writeString(DATA.resolve("claude").resolve("server.txt"), id + "\n" + box.getSelectedItem());
                ui(() -> st.setText("Мост включён: Claude видит консоль сервера и может им управлять."));
            } catch (Exception ex) { ui(() -> { br.setSelected(false); st.setText("Ошибка моста: " + ex.getMessage()); }); } }).start();
        });
        c.gridx = 0; c.gridy = 0; p.add(lbl("API-ключ:"), c); c.gridx = 1; p.add(key, c); c.gridx = 2; p.add(find, c);
        c.gridx = 0; c.gridy++; p.add(lbl("Сервер:"), c); c.gridx = 1; c.gridwidth = 2; p.add(box, c);
        c.gridx = 0; c.gridy++; c.gridwidth = 1; p.add(lbl("Сборка:"), c); c.gridx = 1; c.gridwidth = 2; p.add(chan, c);
        c.gridx = 0; c.gridy++; c.gridwidth = 3; p.add(st, c); c.gridy++; p.add(pb, c);
        JPanel row = new JPanel(new FlowLayout(FlowLayout.LEFT, 8, 0)); row.setOpaque(false); row.add(crack); row.add(wl); row.add(rs); row.add(lg); row.add(upd);
        br.setSelected(BRIDGE != null);
        c.gridy++; p.add(row, c); c.gridy++; p.add(br, c);
        d.setContentPane(p); d.pack(); d.setLocationRelativeTo(frame); d.setVisible(true);
        if (!CFG.getProperty("exaKey", "").isBlank()) find.doClick();
    }

    /** Если админ включал мост раньше — поднимаем его сразу при запуске лаунчера. */
    static void autoBridge() {
        try {
            if (!isAdmin() || !Boolean.parseBoolean(CFG.getProperty("bridge", "false")) || BRIDGE != null) return;
            String k = CFG.getProperty("exaKey", ""), id = CFG.getProperty("exaServer0", ""); if (k.isBlank() || id.isBlank()) return;
            BRIDGE = new Bridge(new Exa(k), DATA, Main::say); BRIDGE.start(id); say("Мост для Claude включён");
        } catch (Exception e) { say("Мост: " + e.getMessage()); }
    }

    static String stName(Map<String, Object> m) {
        int s = ((Number) m.getOrDefault("status", -1)).intValue();
        return switch (s) { case 0 -> "выключен"; case 1 -> "работает"; case 2 -> "запускается"; case 3 -> "выключается"; case 4 -> "перезапуск"; case 7 -> "упал"; default -> "статус " + s; };
    }

    /** Выбор диска/папки для файлов игры (≈3 ГБ). Сам лаунчер и Java остаются в AppData. */
    static void chooseRoot(boolean first) {
        List<String> items = new ArrayList<>(); List<Path> paths = new ArrayList<>();
        items.add("Стандартно (" + DATA + ")  — свободно " + (DATA.toFile().getUsableSpace() >> 30) + " ГБ"); paths.add(DATA);
        for (File r : File.listRoots()) {
            if (r.getTotalSpace() == 0) continue;
            Path p = r.toPath().resolve("StalkerZone"); items.add("Диск " + r + "  →  " + p + "  — свободно " + (r.getUsableSpace() >> 30) + " ГБ"); paths.add(p);
        }
        items.add("Другая папка…"); paths.add(null);
        JComboBox<String> box = new JComboBox<>(items.toArray(new String[0]));
        if (GAME != null) { for (int i = 0; i < paths.size(); i++) if (GAME.equals(paths.get(i))) box.setSelectedIndex(i); }
        else if (!DATA.toString().matches("\\p{ASCII}*") && paths.size() > 2) box.setSelectedIndex(1);   // русские буквы в пути ломают некоторые библиотеки игры
        JPanel p = new JPanel(new BorderLayout(0, 8)); p.add(new JLabel("<html>Куда установить игру? Нужно около <b>3 ГБ</b>.<br>Ярлык лаунчера всё равно будет на рабочем столе.</html>"), BorderLayout.NORTH); p.add(box, BorderLayout.CENTER);
        int r = JOptionPane.showConfirmDialog(frame, p, first ? "Установка Escape from Zone" : "Папка игры", first ? JOptionPane.DEFAULT_OPTION : JOptionPane.OK_CANCEL_OPTION, JOptionPane.PLAIN_MESSAGE);
        if (r != JOptionPane.OK_OPTION && !first) return;
        Path sel = paths.get(Math.max(0, box.getSelectedIndex()));
        if (sel == null) {
            JFileChooser fc = new JFileChooser(); fc.setFileSelectionMode(JFileChooser.DIRECTORIES_ONLY); fc.setDialogTitle("Папка для игры");
            sel = fc.showOpenDialog(frame) == JFileChooser.APPROVE_OPTION ? fc.getSelectedFile().toPath().resolve("StalkerZone") : (GAME != null ? GAME : DATA);
        }
        try { Files.createDirectories(sel); } catch (IOException e) { JOptionPane.showMessageDialog(frame, "Не удалось создать папку: " + e.getMessage()); sel = DATA; }
        boolean moved = GAME != null && !GAME.equals(sel);
        GAME = sel; CFG.setProperty("gameRoot", sel.toString()); save();
        if (moved) JOptionPane.showMessageDialog(frame, "Готово. Игра будет в " + sel + ".\nПри следующем нажатии «ИГРАТЬ» лаунчер скачает туда сборку.\nСтарую папку можно удалить вручную.");
        if (MAN != null) new Thread(Main::checkUpdates, "check").start();
    }

    /** Фоновая проверка: есть ли что обновить в основной сборке. */
    static void checkUpdates() {
        try {
            if (GAME == null || MAN == null) return;
            Path game = GAME.resolve("game");
            if (!Files.isDirectory(game.resolve("mods"))) { say("Сборка ещё не установлена — нажми «ИГРАТЬ» или «Обновить сборку»"); return; }
            int n = Pack.pending(Json.obj(Json.obj(MAN.get("channels")).get("release")), game);
            if (n > 0) ui(() -> { status.setText("Доступно обновление сборки: " + n + " файл(ов). Нажми «⟳ Обновить сборку» или сразу «ИГРАТЬ»."); upd.setBackground(ACC); upd.setForeground(new Color(20, 20, 14)); });
            else say("Сборка актуальна. Готов к запуску");
        } catch (Exception ignored) {}
    }

    /** Кнопка «Обновить сборку»: всё сама, без запуска игры. */
    static void update() {
        play.setEnabled(false); upd.setEnabled(false);
        new Thread(() -> {
            try {
                MAN = Json.obj(Json.parse(Net.text(manifestUrl())));
                Map<String, Object> ch = Json.obj(Json.obj(MAN.get("channels")).get("release"));
                Path mc = GAME.resolve("minecraft"), game = GAME.resolve("game"); Files.createDirectories(game);
                Path javaCli = Paths.get(System.getProperty("java.home"), "bin", Mc.os().equals("windows") ? "java.exe" : "java");
                Mc m = new Mc(mc, Main::say, Main::prog); String ver = Json.str(MAN, "minecraft");
                m.vanilla(ver); m.forge(ver, Json.str(MAN, "forge"), Json.str(MAN, "forgeInstaller"), javaCli);
                int n = Pack.sync(ch, game, Main::say, Main::prog); prog(1, 1);
                String nw = Json.str(MAN, "news");
                ui(() -> { news.setText(nw == null ? "" : nw); upd.setBackground(new Color(40, 42, 34)); upd.setForeground(FG);
                    status.setText(n == 0 ? "Сборка уже актуальна." : "Сборка обновлена: изменено файлов — " + n + "."); });
            } catch (Throwable e) {
                ui(() -> JOptionPane.showMessageDialog(frame, "Не удалось обновить: " + e.getMessage() + "\nПроверь интернет и попробуй ещё раз."));
                say("Ошибка обновления");
            }
            ui(() -> { play.setEnabled(true); upd.setEnabled(true); closedCheck(); });
        }, "update").start();
    }

    /** Игра вылетела: показываем окно и даём одной кнопкой отправить отчёт (ссылка на mclo.gs). */
    static void crashed(Path game, long t0, int code) {
        ui(() -> {
            frame.setVisible(true); frame.setState(Frame.NORMAL); frame.toFront();
            Object[] opts = {"Отправить отчёт", "Закрыть"};
            int r = JOptionPane.showOptionDialog(frame, "Игра вылетела (код " + code + ").\nНажми «Отправить отчёт» — лаунчер выложит лог и скопирует ссылку.\nПерешли её админу.",
                    "Escape from Zone", JOptionPane.DEFAULT_OPTION, JOptionPane.ERROR_MESSAGE, null, opts, opts[0]);
            if (r != 0) return;
            new Thread(() -> {
                try {
                    String log = null;
                    Path cr = game.resolve("crash-reports");
                    if (Files.isDirectory(cr)) try (var s = Files.list(cr)) {
                        Path last = s.filter(p -> p.toString().endsWith(".txt")).max(Comparator.comparingLong(p -> p.toFile().lastModified())).orElse(null);
                        if (last != null && last.toFile().lastModified() >= t0) log = Files.readString(last);
                    }
                    String gl = Files.readString(game.resolve("launcher-game.log"));
                    if (gl.length() > 4_000_000) gl = gl.substring(gl.length() - 4_000_000);
                    log = log == null ? gl : log + "\n\n===== launcher-game.log =====\n" + gl.substring(Math.max(0, gl.length() - 1_500_000));
                    String body = "content=" + java.net.URLEncoder.encode(log, java.nio.charset.StandardCharsets.UTF_8);
                    var resp = Net.HC.send(java.net.http.HttpRequest.newBuilder(java.net.URI.create("https://api.mclo.gs/1/log")).header("Content-Type", "application/x-www-form-urlencoded")
                            .POST(java.net.http.HttpRequest.BodyPublishers.ofString(body)).build(), java.net.http.HttpResponse.BodyHandlers.ofString());
                    String url = Json.str(Json.parse(resp.body()), "url");
                    if (url == null) throw new IOException("mclo.gs: " + resp.statusCode());
                    Files.writeString(DATA.resolve("last-crash-url.txt"), url);
                    ui(() -> { Toolkit.getDefaultToolkit().getSystemClipboard().setContents(new java.awt.datatransfer.StringSelection(url), null);
                        JOptionPane.showMessageDialog(frame, "Ссылка на отчёт скопирована:\n" + url + "\n\nВставь её в чат (Ctrl+V) и отправь админу."); });
                } catch (Exception e) {
                    ui(() -> JOptionPane.showMessageDialog(frame, "Не удалось отправить отчёт: " + e.getMessage() + "\nЛог лежит здесь: " + game.resolve("launcher-game.log")));
                }
            }, "report").start();
        });
    }

    /** Обновляет загрузчик StalkerZone.exe в папке игры и переименовывает старый ярлык (лаунчер теперь «Escape from Zone»). */
    static void selfUpdateExe() {
        try {
            if (!Mc.os().equals("windows")) return;
            Object b = MAN.get("bootstrap");
            Path exe = DATA.resolve("StalkerZone.exe");
            if (b != null && Files.exists(exe)) {
                String url = Json.str(b, "url"), sha = Json.str(b, "sha1");
                if (url != null && sha != null && !sha.equalsIgnoreCase(Net.sha1(exe))) {
                    Path tmp = DATA.resolve("StalkerZone.exe.new"); Net.get(url, tmp, sha);
                    Files.move(tmp, exe, StandardCopyOption.REPLACE_EXISTING);
                }
            }
            // старые копии лаунчера: StalkerZone*.exe в «Загрузках» и на рабочем столе, старый набор ZoneLauncher (Play.bat)
            String clean = "$dl=Join-Path $env:USERPROFILE 'Downloads';$d=[Environment]::GetFolderPath('Desktop');"
                    + "foreach($f in @($dl,$d)){Get-ChildItem -LiteralPath $f -Filter 'StalkerZone*.exe' -ErrorAction SilentlyContinue|Remove-Item -Force -ErrorAction SilentlyContinue};"
                    + "$k=Join-Path $dl 'ZoneLauncher';if(Test-Path (Join-Path $k 'Play.bat')){Remove-Item -LiteralPath $k -Recurse -Force -ErrorAction SilentlyContinue}";
            new ProcessBuilder("powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-EncodedCommand",
                    java.util.Base64.getEncoder().encodeToString(clean.getBytes(java.nio.charset.StandardCharsets.UTF_16LE))).start().waitFor();
            Path mark = DATA.resolve("launcher").resolve("rename.done");
            if (!Files.exists(mark)) {
                String ps = "$d=[Environment]::GetFolderPath('Desktop');$o=[IO.Path]::Combine($d,'Сталкер Зона.lnk');if(Test-Path -LiteralPath $o){"
                        + "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([IO.Path]::Combine($d,'Escape from Zone.lnk'));$s.TargetPath='" + exe + "';$s.WorkingDirectory='" + DATA
                        + "';$s.IconLocation='" + exe + ",0';$s.Description='Escape from Zone';$s.Save();Remove-Item -LiteralPath $o}";
                String enc = java.util.Base64.getEncoder().encodeToString(ps.getBytes(java.nio.charset.StandardCharsets.UTF_16LE));
                Process p = new ProcessBuilder("powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-EncodedCommand", enc).start();
                if (p.waitFor() == 0) Files.writeString(mark, "ok");
            }
        } catch (Exception ignored) {}
    }
}
