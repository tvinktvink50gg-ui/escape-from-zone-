package ru.tvink.stalprops;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.*;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.*;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.client.ChunkRenderTypeSet;
import net.minecraftforge.client.event.ModelEvent;
import net.minecraftforge.client.model.data.ModelData;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import ru.tvink.staldecor.client.FineClient;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/** Клиент точной установки: готовые модели мелочей, повёрнутые и сдвинутые на место. */
public final class FreeModel implements BakedModel {
    private final BakedModel base; private static final RenderType[] TYPES = {RenderType.solid(), RenderType.cutoutMipped(), RenderType.cutout(), RenderType.translucent()}; private static final Map<String, Long> SEED = new ConcurrentHashMap<>();
    private FreeModel(BakedModel b) { base = b; }
    static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((ModelEvent.ModifyBakingResult e) -> e.getModels().replaceAll((k, m) -> k instanceof ModelResourceLocation r && r.getNamespace().equals("stalprops") && r.getPath().equals("free") && !r.getVariant().equals("inventory") ? new FreeModel(m) : m));
        FineClient.GHOSTS.put(StalProps.PropItem.class, (s, yaw, kind) -> { List<BakedQuad> o = new ArrayList<>(); for (RenderType t : TYPES) o.addAll(quads(new Free.One(((StalProps.PropItem) s.getItem()).prop.id, kind, yaw, 0, 0, 0), t)); return o; });
    }
    /** число, с которым игра сама выберет нужный вид из n */
    private static long seed(int kind, int n) { return SEED.computeIfAbsent(kind + "/" + n, k -> { for (long s = 0; ; s++) if (Math.abs((int) RandomSource.create(s).nextLong()) % n == kind) return s; }); }
    private static List<BakedQuad> quads(Free.One o, RenderType t) {
        StalProps.Prop p = o.prop(); BlockState st = p.defaultBlockState(); BakedModel m = Minecraft.getInstance().getBlockRenderer().getBlockModel(st); long sd = seed(Math.floorMod(o.kind(), p.kinds), p.kinds); if (!m.getRenderTypes(st, RandomSource.create(sd), ModelData.EMPTY).contains(t)) return List.of();
        List<BakedQuad> q = new ArrayList<>(m.getQuads(st, null, RandomSource.create(sd), ModelData.EMPTY, t)); for (Direction d : Direction.values()) q.addAll(m.getQuads(st, d, RandomSource.create(sd), ModelData.EMPTY, t)); double a = Math.toRadians(o.yaw() * 2.5); float c = (float) Math.cos(a), s = (float) Math.sin(a), ox = o.x() / 16f, oy = o.y() / 16f, oz = o.z() / 16f; List<BakedQuad> out = new ArrayList<>(q.size());
        for (BakedQuad b : q) {
            int[] v = b.getVertices().clone(); float nx = 0, ny = 0, nz = 0; for (int i = 0; i < 4; i++) { int k = i * 8; float x = Float.intBitsToFloat(v[k]) - .5f, z = Float.intBitsToFloat(v[k + 2]) - .5f; v[k] = Float.floatToRawIntBits(x * c + z * s + ox); v[k + 1] = Float.floatToRawIntBits(Float.intBitsToFloat(v[k + 1]) + oy); v[k + 2] = Float.floatToRawIntBits(-x * s + z * c + oz); float ax = (byte) v[k + 7] / 127f, ay = (byte) (v[k + 7] >> 8) / 127f, az = (byte) (v[k + 7] >> 16) / 127f, rx = ax * c + az * s, rz = -ax * s + az * c; v[k + 7] = ((byte) (rx * 127) & 255) | ((byte) (ay * 127) & 255) << 8 | ((byte) (rz * 127) & 255) << 16 | v[k + 7] & 0xFF000000; nx += rx; ny += ay; nz += rz; }
            out.add(new BakedQuad(v, b.getTintIndex(), nx == 0 && ny == 0 && nz == 0 ? b.getDirection() : Direction.getNearest(nx, ny, nz), b.getSprite(), b.isShade(), b.hasAmbientOcclusion()));
        } return out;
    }
    @Override public List<BakedQuad> getQuads(BlockState st, Direction side, RandomSource r, ModelData d, RenderType t) { List<Free.One> l = side == null && t != null ? d.get(Free.BE.LIST) : null; if (l == null) return List.of(); List<BakedQuad> o = new ArrayList<>(); for (Free.One x : l) o.addAll(quads(x, t)); return o; }
    @Override public ChunkRenderTypeSet getRenderTypes(BlockState s, RandomSource r, ModelData d) { return ChunkRenderTypeSet.of(TYPES); }
    @Override public List<BakedQuad> getQuads(BlockState s, Direction d, RandomSource r) { return List.of(); }
    @Override public boolean useAmbientOcclusion() { return false; } @Override public boolean isGui3d() { return true; } @Override public boolean usesBlockLight() { return true; } @Override public boolean isCustomRenderer() { return false; } @Override public TextureAtlasSprite getParticleIcon() { return base.getParticleIcon(); } @Override public ItemOverrides getOverrides() { return ItemOverrides.EMPTY; }
}
