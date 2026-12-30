package ru.tvink.stalstyle;
import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.logging.LogUtils;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.FogRenderer;
import net.minecraft.client.renderer.block.BlockModelShaper;
import net.minecraft.client.renderer.texture.*;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FogType;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.*;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.AddPackFindersEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.IExtensionPoint;
import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.registries.ForgeRegistries;
import org.slf4j.Logger;
import java.util.*;
/** Стиль Зоны: один вид для стен, дерева, крыш, стёкол, травы и декора всех модов. Только клиент. */
@Mod("stalstyle")
public class StalStyle {
    public static final Logger LOG = LogUtils.getLogger();
    public StalStyle() {
        ModLoadingContext.get().registerExtensionPoint(IExtensionPoint.DisplayTest.class, () -> new IExtensionPoint.DisplayTest(() -> "any", (a, b) -> true));
        if (FMLEnvironment.dist != Dist.CLIENT) return;
        Cfg.load(); var bus = FMLJavaModLoadingContext.get().getModEventBus(); bus.register(Bus.class); MinecraftForge.EVENT_BUS.register(Sky.class);
    }
    public static class Bus {
        @SubscribeEvent public static void packs(AddPackFindersEvent e) {
            if (e.getPackType() != PackType.CLIENT_RESOURCES) return;
            e.addRepositorySource(c -> { Pack p = Pack.readMetaAndCreate("stalstyle", Component.literal("Стиль Зоны"), true, id -> new StylePack(), PackType.CLIENT_RESOURCES, Pack.Position.TOP, PackSource.BUILT_IN); if (p != null) c.accept(p); });
        }
        @SubscribeEvent public static void stitched(TextureStitchEvent.Post e) {
            if (!e.getAtlas().location().equals(TextureAtlas.LOCATION_BLOCKS)) return; Map<ResourceLocation, TextureAtlasSprite[]> m = new HashMap<>(); Map<ResourceLocation, TextureAtlasSprite> all = new HashMap<>();
            for (ResourceLocation k : e.getAtlas().getTextureLocations()) if (k.getNamespace().equals("stalstyle") && k.getPath().startsWith("span/")) { String s = k.getPath().substring(5); int i = s.indexOf('/'); all.put(new ResourceLocation(s.substring(0, i), "block/" + s.substring(i + 1)), e.getAtlas().getSprite(k)); }
            all.forEach((k, s) -> { if (k.getPath().matches(".*_v[12]$")) return; TextureAtlasSprite a = all.get(k.withSuffix("_v1")), b = all.get(k.withSuffix("_v2")); m.put(k, a != null && b != null ? new TextureAtlasSprite[]{s, a, b} : new TextureAtlasSprite[]{s}); });
            for (String l : StylePack.lines("alias.txt")) { String[] a = l.split(" "); TextureAtlasSprite[] o = m.get(new ResourceLocation(a[0].replace(":", ":block/"))); if (o != null) for (int i = 1; i < a.length; i++) m.putIfAbsent(new ResourceLocation(a[i].replace(":", ":block/")), o); }
            SpanModel.BIG = m; Map<String, Long> px = new TreeMap<>(); for (ResourceLocation k : e.getAtlas().getTextureLocations()) { var c = e.getAtlas().getSprite(k).contents(); px.merge(k.getNamespace(), (long) c.width() * c.height(), Long::sum); }
            StringBuilder q = new StringBuilder(); if (System.getProperty("stalstyle.debug") != null) try { java.nio.file.Files.write(java.nio.file.Path.of("/tmp/lab/sprites.txt"), e.getAtlas().getTextureLocations().stream().map(k -> { var c = e.getAtlas().getSprite(k).contents(); return k + " " + c.width() + " " + c.height(); }).sorted().toList()); } catch (Exception x) { }
            px.forEach((k, v) -> { if (v > 300000) q.append(' ').append(k).append('=').append(v / 100000 / 10F); }); LOG.info("Стиль Зоны: полотен в атласе {}; мегапиксели по модам:{}", m.size(), q);
        }
        static final Set<String> WALLNS = Set.of("minecraft", "stalhouse", "sbm", "doomsday_decoration", "zcraft_decorations", "stalinterior", "stalunder", "stalbuild", "staldecor");
        @SubscribeEvent(priority = EventPriority.LOW) public static void bake(ModelEvent.ModifyBakingResult e) {
            WRAP.invalidateAll(); PLAN = Map.of(); if (!Cfg.spans) return; Map<Block, Boolean> plan = new IdentityHashMap<>();
            for (Map.Entry<net.minecraft.resources.ResourceKey<Block>, Block> en : ForgeRegistries.BLOCKS.getEntries()) {
                String ns = en.getKey().location().getNamespace(), id = en.getKey().location().getPath(); if (!WALLNS.contains(ns)) continue; Block b = en.getValue();
                if (b instanceof AirBlock || b instanceof BushBlock || b instanceof LeavesBlock || b instanceof LiquidBlock || b instanceof GrassBlock || id.equals("dirt") || id.equals("coarse_dirt") || id.equals("podzol") || id.equals("dirt_path") || id.endsWith("glass") || id.contains("ore") || ns.equals("staldecor") && (id.startsWith("asphalt") || id.startsWith("dirt_road") || id.startsWith("crushed"))) continue;
                boolean full = b.defaultBlockState().canOcclude(); boolean span = full || ns.equals("stalhouse") || b instanceof StairBlock || b instanceof SlabBlock || b instanceof WallBlock || b instanceof FenceBlock || b instanceof FenceGateBlock; if (!span) continue;
                boolean planar = ns.equals("minecraft") && (id.endsWith("concrete_powder") || id.endsWith("sand") || id.equals("stone") || id.equals("deepslate") || id.equals("gravel"));
                plan.put(b, planar);
            }
            PLAN = plan; LOG.info("Стиль Зоны: блоков с полотнами {}", plan.size());
        }
        // модель оборачивается, когда её спрашивают (ShaperMixin). Через ModifyBakingResult нельзя: с ModernFix get() держит в памяти все 58 тысяч моделей, а replaceAll сначала зовёт функцию с пустой моделью и, получив пустую, молча ничего не меняет — так полотна пропадали в версии 1.2.0
        static volatile Map<Block, Boolean> PLAN = Map.of(); static final com.google.common.cache.Cache<net.minecraft.client.resources.model.BakedModel, SpanModel> WRAP = com.google.common.cache.CacheBuilder.newBuilder().weakKeys().softValues().build();
        public static net.minecraft.client.resources.model.BakedModel wrap(net.minecraft.world.level.block.state.BlockState s, net.minecraft.client.resources.model.BakedModel m) { Boolean pl = PLAN.get(s.getBlock()); if (pl == null || m == null || m instanceof SpanModel) return m; SpanModel w = WRAP.getIfPresent(m); if (w == null) WRAP.put(m, w = new SpanModel(m, pl)); return w; }
    }
    public static class Sky {
        @SubscribeEvent public static void cmd(RegisterClientCommandsEvent e) {
            var r = Commands.literal("zstyle");
            r.then(Commands.literal("sky").then(Commands.argument("v", FloatArgumentType.floatArg(0, 1)).executes(c -> { Cfg.sky = FloatArgumentType.getFloat(c, "v"); Cfg.save(); return 1; })));
            r.then(Commands.literal("haze").then(Commands.argument("v", FloatArgumentType.floatArg(0, 1)).executes(c -> { Cfg.haze = FloatArgumentType.getFloat(c, "v"); Cfg.save(); return 1; })));
            r.then(Commands.literal("reload").executes(c -> { Cfg.load(); Minecraft.getInstance().reloadResourcePacks(); return 1; }));
            e.getDispatcher().register(r);
        }
        /** цвет неба/горизонта → пасмурный */
        public static Vec3 gray(Vec3 c, float k) { double l = c.x * .3 + c.y * .59 + c.z * .11; double t = l * .93; return new Vec3(c.x + (t * .985 - c.x) * k, c.y + (t * 1.005 - c.y) * k, c.z + (t * 1.0 - c.z) * k); }
        static boolean out() { Minecraft m = Minecraft.getInstance(); return m.level != null && m.level.dimensionType().hasSkyLight(); }
        @SubscribeEvent(priority = EventPriority.LOW) public static void color(ViewportEvent.ComputeFogColor e) {
            if (Cfg.sky <= 0 || !out() || e.getCamera().getFluidInCamera() != FogType.NONE) return; Vec3 v = gray(new Vec3(e.getRed(), e.getGreen(), e.getBlue()), Cfg.sky * .9F); e.setRed((float) v.x); e.setGreen((float) v.y); e.setBlue((float) v.z);
        }
        @SubscribeEvent(priority = EventPriority.LOW) public static void fog(ViewportEvent.RenderFog e) {
            if (Cfg.haze <= 0 || e.isCanceled() || e.getMode() != FogRenderer.FogMode.FOG_TERRAIN || e.getType() != FogType.NONE || !out()) return;
            float far = e.getFarPlaneDistance(); e.setNearPlaneDistance(far * (.80F - .75F * Cfg.haze)); e.setFarPlaneDistance(far * (1.35F - .30F * Cfg.haze)); e.setCanceled(true);
        }
    }
}
