package ru.tvink.stalnpc.client;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.AbstractSliderButton;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.CycleButton;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import ru.tvink.stalnpc.AiConfig;

import java.util.function.Consumer;
import java.util.function.Supplier;

/** Меню настроек боевого ИИ НПС. */
public class AiScreen extends Screen {
    private final Screen parent;
    private int row;

    public AiScreen(Screen parent) { super(Component.literal("Боевой ИИ НПС")); this.parent = parent; }

    @Override protected void init() {
        AiConfig.ensure();
        row = 0;
        CycleButton<Integer> diff = CycleButton.<Integer>builder(v -> Component.literal(v == 1 ? "обычный" : v == 2 ? "хардкор" : "кошмар"))
                .withValues(1, 2, 3).withInitialValue(AiConfig.difficulty).create(x(0), y(), 150, 20, Component.literal("Сложность"), (btn, v) -> AiConfig.difficulty = v);
        diff.setTooltip(Tooltip.create(Component.literal("Хардкор — как в Escape From Tarkov: прицел сходится на вас, поблажек нет. Кошмар — ещё быстрее и точнее")));
        addRenderableWidget(diff); row++;
        toggle("Ранения НПС", () -> AiConfig.wounds, v -> AiConfig.wounds = v, "Нога — хромает, рука — хуже целится, кровь — теряет здоровье и оставляет след, пока не перевяжется");
        toggle("Давят на перезарядке", () -> AiConfig.punish, v -> AiConfig.punish = v, "Слышат, что вы перезаряжаетесь или лечитесь рядом, и идут на вас именно тогда");
        slider("Меткость", "%", 5, 100, 0, () -> AiConfig.accuracy, v -> AiConfig.accuracy = v, "Чем выше, тем точнее стреляют НПС");
        slider("Время реакции", " с", 0, 3, 1, () -> AiConfig.reaction, v -> AiConfig.reaction = v, "Сколько НПС целится, прежде чем открыть огонь после того, как увидел цель");
        slider("Дальность боя", " бл.", 8, 96, 0, () -> AiConfig.range, v -> AiConfig.range = v, "С какого расстояния НПС начинают стрелять");
        slider("Длина очереди", " выстр.", 1, 30, 0, () -> AiConfig.burst, v -> AiConfig.burst = v, "Сколько выстрелов в одной очереди (в среднем)");
        slider("Пауза между очередями", " с", 0.1f, 4, 1, () -> AiConfig.burstPause, v -> AiConfig.burstPause = v, "Отдых между очередями: на дальней дистанции в 1,5 раза дольше");
        slider("Упреждение", "%", 0, 100, 0, () -> AiConfig.lead, v -> AiConfig.lead = v, "Насколько НПС стреляют на опережение по бегущей цели");
        toggle("Искать укрытия", () -> AiConfig.cover, v -> AiConfig.cover = v, "НПС перебегают к укрытиям: сидя их не видно, стоя можно выглянуть и стрелять");
        toggle("Приседать", () -> AiConfig.crouch, v -> AiConfig.crouch = v, "Прячутся сидя за укрытием, стреляют сидя на дальней дистанции (меньше разброс и меньше силуэт)");
        slider("Смена позиции раз в", " с", 2, 30, 0, () -> AiConfig.reposition, v -> AiConfig.reposition = v, "Как часто НПС перебегают к новому укрытию");
        slider("Время в укрытии", " с", 0.3f, 6, 1, () -> AiConfig.hideTime, v -> AiConfig.hideTime = v, "Сколько сидят за укрытием, прежде чем выглянуть");
        toggle("Подавление огнём", () -> AiConfig.suppression, v -> AiConfig.suppression = v, "Раненый НПС хуже целится и прячется в укрытие");
        toggle("Прикрывать союзников", () -> AiConfig.coverAllies, v -> AiConfig.coverAllies = v, "Пока союзник перебегает или перезаряжается, остальные ведут огонь, а не бегут");
        slider("Отход при здоровье ниже", "%", 0, 90, 0, () -> AiConfig.retreatHp, v -> AiConfig.retreatHp = v, "Раненый НПС отступает в укрытие подальше от врага. 0 — не отступать");

        toggle("Штурм отрядом", () -> AiConfig.assault, v -> AiConfig.assault = v, "При численном перевесе отряд сближается, заходит с разных сторон и выкуривает игрока из укрытий и домов");
        slider("Мин. отряд для штурма", " НПС", 2, 10, 0, () -> AiConfig.pushMin, v -> AiConfig.pushMin = v, "Сколько НПС (включая самого) нужно для штурма. Меньше — осторожный бой");
        slider("Радиус оценки отряда", " бл.", 8, 64, 0, () -> AiConfig.squadRadius, v -> AiConfig.squadRadius = v, "В каком радиусе НПС считает союзников и врагов (проверка раз в 15 тиков)");
        slider("Радиус преследования", " бл.", 10, 96, 0, () -> AiConfig.pursuit, v -> AiConfig.pursuit = v, "Как далеко штурмующие гонятся за целью, в том числе внутрь зданий");
        slider("Дистанция осторожного боя", " бл.", 6, 48, 0, () -> AiConfig.cautiousDist, v -> AiConfig.cautiousDist = v, "Какую дистанцию держат 1–2 НПС: не лезут ближе и отходят, не поворачиваясь спиной");
        toggle("Открывать двери", () -> AiConfig.doors, v -> AiConfig.doors = v, "НПС прокладывают путь через двери и открывают их");

        addRenderableWidget(Button.builder(Component.literal("Готово"), b -> onClose())
                .bounds(width / 2 - 100, height - 24, 200, 20).build());
    }

    private int x(int col) { return width / 2 - 155 + col * 160; }
    private int y() { return 22 + (row / 2) * Math.min(22, Math.max(20, (height - 56) / 11)); }

    private void slider(String name, String unit, float lo, float hi, int dec, Supplier<Float> get, Consumer<Float> set, String tip) {
        int col = row % 2, yy = y(); row++;
        AbstractSliderButton s = new AbstractSliderButton(x(col), yy, 150, 20, Component.empty(), (get.get() - lo) / (hi - lo)) {
            { updateMessage(); }
            float val() { float v = lo + (float) value * (hi - lo); float k = (float) Math.pow(10, dec); return Math.round(v * k) / k; }
            @Override protected void updateMessage() {
                float v = val();
                setMessage(Component.literal(name + ": " + (dec == 0 ? String.valueOf((int) v) : String.format("%.1f", v)) + unit));
            }
            @Override protected void applyValue() { set.accept(Mth.clamp(val(), lo, hi)); }
        };
        s.setTooltip(Tooltip.create(Component.literal(tip)));
        addRenderableWidget(s);
    }

    private void toggle(String name, Supplier<Boolean> get, Consumer<Boolean> set, String tip) {
        int col = row % 2, yy = y(); row++;
        CycleButton<Boolean> b = CycleButton.onOffBuilder(get.get())
                .create(x(col), yy, 150, 20, Component.literal(name), (btn, v) -> set.accept(v));
        b.setTooltip(Tooltip.create(Component.literal(tip)));
        addRenderableWidget(b);
    }

    @Override public void render(GuiGraphics g, int mx, int my, float pt) {
        renderBackground(g);
        g.drawCenteredString(font, title, width / 2, 8, 0xFFFFFF);
        super.render(g, mx, my, pt);
    }

    @Override public void onClose() {
        AiConfig.save();
        minecraft.setScreen(parent);
    }
}
