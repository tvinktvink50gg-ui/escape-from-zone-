package ru.tvink.stalsuits;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;

import java.util.function.Consumer;

/** Костюм целиком (голова, тело, руки, ноги) — надевается в слот нагрудника. */
public class SuitItem extends ArmorItem {
    public enum Cls {
        LIGHT(4, 0f, 0f, 300), MEDIUM(6, 1f, 0f, 450), HEAVY(8, 2.5f, 0.1f, 650), HAZMAT(4, 0f, 0f, 350);
        final int def; final float tough, kb; final int dur;
        Cls(int d, float t, float k, int du) { def = d; tough = t; kb = k; dur = du; }
    }

    final String id; final java.util.Set<String> parts;
    public SuitItem(String id, Cls c, String flags) { super(mat(c), Type.CHESTPLATE, new Properties().stacksTo(1)); this.id = id;
        parts = new java.util.HashSet<>(java.util.Arrays.asList(flags.split(","))); }

    static ArmorMaterial mat(Cls c) {
        return new ArmorMaterial() {
            public int getDurabilityForType(Type t) { return c.dur; }
            public int getDefenseForType(Type t) { return c.def; }
            public int getEnchantmentValue() { return 8; }
            public SoundEvent getEquipSound() { return c == Cls.HEAVY ? SoundEvents.ARMOR_EQUIP_IRON : SoundEvents.ARMOR_EQUIP_LEATHER; }
            public Ingredient getRepairIngredient() { return Ingredient.EMPTY; }
            public String getName() { return "stalsuits:" + c.name().toLowerCase(); }
            public float getToughness() { return c.tough; }
            public float getKnockbackResistance() { return c.kb; }
        };
    }

    public String getArmorTexture(ItemStack s, Entity e, EquipmentSlot slot, String type) {
        return "stalsuits:textures/models/suit/" + id + ".png";
    }

    public void initializeClient(Consumer<IClientItemExtensions> c) {
        c.accept(new IClientItemExtensions() {
            @Override public HumanoidModel<?> getHumanoidArmorModel(LivingEntity e, ItemStack s, EquipmentSlot slot, HumanoidModel<?> def) {
                SuitModel m = Client.model(); m.on = parts; m.id = id; return m;
            }
        });
    }

    static final class Client {
        static SuitModel M;
        static SuitModel model() {
            if (M == null) M = new SuitModel(LayerDefinition.create(PlayerModel.createMesh(CubeDeformation.NONE, false), 64, 64).bakeRoot());
            return M;
        }
    }

    /** Скруглённая модель костюма (меш по костям), подходит к телу stalzone. */
    static class SuitModel extends PlayerModel<LivingEntity> {
        static final java.util.Map<String, float[][]> MESH = new java.util.HashMap<>();
        static final java.util.Map<String, int[]> BONE = new java.util.HashMap<>();
        java.util.Set<String> on = java.util.Set.of();
        String id = "";
        SuitModel(net.minecraft.client.model.geom.ModelPart root) { super(root, false); }

        static void load(String id) {
            if (MESH.containsKey(id)) return;
            java.util.List<float[]> ch = new java.util.ArrayList<>(); java.util.List<Integer> bo = new java.util.ArrayList<>();
            try {
                java.util.Optional<net.minecraft.server.packs.resources.Resource> r = net.minecraft.client.Minecraft.getInstance().getResourceManager()
                        .getResource(new net.minecraft.resources.ResourceLocation("stalsuits", "meshes/" + id + ".bin"));
                if (r.isPresent()) try (java.io.DataInputStream d = new java.io.DataInputStream(new java.io.BufferedInputStream(r.get().open(), 1 << 16))) {
                    if (d.readInt() == 0x53544D32) {
                        int n = d.readInt();
                        for (int i = 0; i < n; i++) {
                            int b = d.readByte(); d.readByte(); int c = d.readInt();
                            float[] v = new float[c * 8];
                            for (int k = 0; k < v.length; k++) v[k] = d.readFloat();
                            ch.add(v); bo.add(b);
                        }
                    }
                }
            } catch (Exception e) { org.slf4j.LoggerFactory.getLogger("stalsuits").error("mesh " + id, e); }
            MESH.put(id, ch.toArray(new float[0][]));
            int[] b = new int[bo.size()]; for (int i = 0; i < b.length; i++) b[i] = bo.get(i);
            BONE.put(id, b);
        }

        @Override public void renderToBuffer(com.mojang.blaze3d.vertex.PoseStack p, com.mojang.blaze3d.vertex.VertexConsumer vc, int light, int ov, float r, float g, float b, float a) {
            load(id);
            float[][] ch = MESH.get(id); int[] bo = BONE.get(id);
            if (ch == null || ch.length == 0) return;
            net.minecraft.client.model.geom.ModelPart[] parts = {head, body, rightArm, leftArm, rightLeg, leftLeg};
            if (young) { p.pushPose(); p.scale(0.5f, 0.5f, 0.5f); p.translate(0, 1.5f, 0); }
            for (int i = 0; i < ch.length; i++) {
                p.pushPose();
                parts[bo[i]].translateAndRotate(p);
                org.joml.Matrix4f mat = p.last().pose(); org.joml.Matrix3f nm = p.last().normal();
                float[] v = ch[i];
                for (int o = 0; o < v.length; o += 8)
                    vc.vertex(mat, v[o], v[o + 1], v[o + 2]).color(r, g, b, a).uv(v[o + 6], v[o + 7]).overlayCoords(ov).uv2(light)
                            .normal(nm, v[o + 3], v[o + 4], v[o + 5]).endVertex();
                p.popPose();
            }
            if (young) p.popPose();
        }
    }
}
