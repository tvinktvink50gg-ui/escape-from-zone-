package ru.tvink.stalzone.client;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.core.NonNullList;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RenderLivingEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.ForgeRegistries;
import ru.tvink.stalzone.StalZone;

import java.lang.reflect.Field;
import java.util.*;

/**
 * Скруглённые модели для игроков и НПС: обычное тело со скином сущности
 * и отдельные модели костюмов «Артефактов Зоны» (у кого они уже есть).
 */
public final class SuitMeshClient {
    private SuitMeshClient() {}

    /** Костюмы, у которых уже есть скруглённая модель. */
    static final Set<String> AVAILABLE = Set.of("bastion", "milscout", "milmedic");
    /** Костюмы без своей головы: лицо берётся со скина. */
    static final Set<String> SKIN_HEAD = Set.of("milmedic");
    static final Map<String, Optional<SuitMesh>> CACHE = new HashMap<>();

    record Active(SuitMesh mesh, boolean body, boolean slim, boolean[] outer, SuitMesh head) {}
    static final Map<Integer, Active> ACTIVE = new HashMap<>();
    static final Map<Integer, Object[]> HIDDEN = new HashMap<>();

    static Field SLIM, LAYERS, MOB_ARMOR;

    public static void init(IEventBus mod) {
        try {
            SLIM = PlayerModel.class.getDeclaredField("f_103380_"); SLIM.setAccessible(true);
            LAYERS = LivingEntityRenderer.class.getDeclaredField("f_115291_"); LAYERS.setAccessible(true);
            MOB_ARMOR = Mob.class.getDeclaredField("f_21351_"); MOB_ARMOR.setAccessible(true);
        } catch (Exception e) { StalZone.LOG.error("Модели тел: поля не найдены", e); }
        mod.addListener(SuitMeshClient::layers);
        MinecraftForge.EVENT_BUS.addListener(EventPriority.LOWEST, false, RenderLivingEvent.Pre.class, SuitMeshClient::pre);
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, true, RenderLivingEvent.Post.class, SuitMeshClient::post);
        MinecraftForge.EVENT_BUS.addListener(SuitMeshClient::tick);
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    static void addFirst(LivingEntityRenderer r) {
        try {
            List<Object> list = (List<Object>) LAYERS.get(r);
            list.add(0, new MeshLayer(r));
        } catch (Exception ex) { StalZone.LOG.error("Слой модели не добавлен", ex); }
    }

    @SuppressWarnings("rawtypes")
    static void layers(EntityRenderersEvent.AddLayers e) {
        for (String skin : e.getSkins()) {
            LivingEntityRenderer r = e.getSkin(skin);
            if (r != null) addFirst(r);
        }
        // НПС и другие человекоподобные сущности с моделью игрока
        for (EntityType<?> t : ForgeRegistries.ENTITY_TYPES.getValues()) {
            ResourceLocation id = ForgeRegistries.ENTITY_TYPES.getKey(t);
            if (id == null || !(id.getNamespace().equals("stalnpc") || id.getNamespace().equals("tacznpcs"))) continue;
            try {
                @SuppressWarnings("unchecked") EntityRenderer<?> r = e.getRenderer((EntityType) t);
                if (r instanceof LivingEntityRenderer<?, ?> lr && lr.getModel() instanceof PlayerModel<?>) addFirst(lr);
            } catch (Exception ignored) {}
        }
    }

    static SuitMesh mesh(String id) {
        return CACHE.computeIfAbsent(id, k -> Optional.ofNullable(SuitMesh.load(k))).orElse(null);
    }

    static String suitId(ItemStack s) {
        if (s.isEmpty()) return null;
        ResourceLocation id = ForgeRegistries.ITEMS.getKey(s.getItem());
        if (id == null || !"stalarts".equals(id.getNamespace()) || !AVAILABLE.contains(id.getPath())) return null;
        return id.getPath();
    }

    @SuppressWarnings("unchecked")
    static NonNullList<ItemStack> armor(LivingEntity e) {
        if (e instanceof Player p) return p.getInventory().armor;
        if (e instanceof Mob && MOB_ARMOR != null) try { return (NonNullList<ItemStack>) MOB_ARMOR.get(e); } catch (Exception ignored) {}
        return null;
    }

    static ModelPart[] bones(PlayerModel<?> m) { return new ModelPart[]{m.head, m.body, m.rightArm, m.leftArm, m.rightLeg, m.leftLeg}; }

    static ModelPart[] skin(PlayerModel<?> m) {
        return new ModelPart[]{m.head, m.hat, m.body, m.jacket, m.rightArm, m.leftArm,
                m.rightSleeve, m.leftSleeve, m.rightLeg, m.leftLeg, m.rightPants, m.leftPants};
    }

    static void scale(PlayerModel<?> m, float s) {
        for (ModelPart part : skin(m)) { part.xScale = s; part.yScale = s; part.zScale = s; }
    }

    static boolean slim(PlayerModel<?> m) {
        try { return SLIM != null && SLIM.getBoolean(m); } catch (Exception e) { return false; }
    }

    static void pre(RenderLivingEvent.Pre<?, ?> e) {
        if (!(e.getRenderer().getModel() instanceof PlayerModel<?> model)) return;
        if (!(e.getRenderer() instanceof LivingEntityRenderer<?, ?>)) return;
        LivingEntity ent = e.getEntity();
        if (ent.isInvisible()) return;
        ItemStack chest = ent.getItemBySlot(EquipmentSlot.CHEST);
        String sid = suitId(chest);
        SuitMesh suit = sid == null ? null : mesh(sid);
        boolean sl = slim(model);
        Active a;
        if (suit != null) {
            NonNullList<ItemStack> arm = armor(ent);
            if (arm == null) return;
            HIDDEN.put(ent.getId(), new Object[]{arm, chest});
            arm.set(EquipmentSlot.CHEST.getIndex(), ItemStack.EMPTY);
            a = new Active(suit, false, sl, null, SKIN_HEAD.contains(sid) ? mesh(sl ? "body_slim" : "body_default") : null);
        } else {
            SuitMesh body = mesh(sl ? "body_slim" : "body_default");
            if (body == null) return;
            boolean[] outer = {model.hat.visible, model.jacket.visible, model.rightSleeve.visible, model.leftSleeve.visible,
                    model.rightPants.visible, model.leftPants.visible};
            a = new Active(body, true, sl, outer, null);
        }
        ACTIVE.put(ent.getId(), a);
        scale(model, 0f);   // кубическое тело сжато в точку
    }

    static void post(RenderLivingEvent.Post<?, ?> e) {
        if (e.getRenderer().getModel() instanceof PlayerModel<?> model) scale(model, 1f);
        restore(e.getEntity().getId());
    }

    @SuppressWarnings("unchecked")
    static void restore(int id) {
        ACTIVE.remove(id);
        Object[] h = HIDDEN.remove(id);
        if (h != null) {
            NonNullList<ItemStack> arm = (NonNullList<ItemStack>) h[0];
            if (arm.get(EquipmentSlot.CHEST.getIndex()).isEmpty()) arm.set(EquipmentSlot.CHEST.getIndex(), (ItemStack) h[1]);
        }
    }

    static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase == TickEvent.Phase.START && !HIDDEN.isEmpty())
            for (Integer id : new ArrayList<>(HIDDEN.keySet())) restore(id);
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    static final class MeshLayer extends RenderLayer {
        MeshLayer(RenderLayerParent parent) { super(parent); }

        @Override
        public void render(PoseStack ps, MultiBufferSource buf, int light, net.minecraft.world.entity.Entity ent, float limb, float limbAmt,
                           float pt, float age, float yaw, float pitch) {
            if (!(getParentModel() instanceof PlayerModel<?> model) || !(ent instanceof LivingEntity le)) return;
            Active a = ACTIVE.get(ent.getId());
            if (a == null) return;
            scale(model, 1f);   // для остальных слоёв (предметы в руках, броня) всё на месте
            int overlay = LivingEntityRenderer.getOverlayCoords(le, 0f);
            if (a.body()) a.mesh().render(ps, buf, light, overlay, bones(model), getTextureLocation(ent), a.outer());
            else {
                a.mesh().render(ps, buf, light, overlay, bones(model));
                if (a.head() != null) a.head().render(ps, buf, light, overlay, bones(model), getTextureLocation(ent), null, 0);
            }
        }
    }
}
