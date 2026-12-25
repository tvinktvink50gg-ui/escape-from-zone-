package ru.tvink.stalrefit;

import com.tacz.guns.api.item.IGun;
import com.tacz.guns.api.item.attachment.AttachmentType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

import java.util.Map;

/** Пушки со съёмной планкой: планка — деталь TACZ типа «приклад» (это место у них свободно), прицел ставится только на неё.
 *  В модели: кость с именем планки внутри attachment_adapter, метка места — rail_pos. Модель и описание — guns/addparts.py. */
public final class Rail {
    static final AttachmentType SLOT = AttachmentType.STOCK;
    static final Map<String, String> GUNS = Map.of("zone:akm", "zone:akm_rail", "zone:ak74m", "zone:akm_rail", "zone:aks74u", "zone:akm_rail", "zone:rpk", "zone:akm_rail");

    static String of(ItemStack gun) { IGun g = IGun.getIGunOrNull(gun); if (g == null) return null; ResourceLocation id = g.getGunId(gun); return id == null ? null : GUNS.get(id.toString()); }
    static boolean slot(ItemStack gun, AttachmentType t) { return t == SLOT && of(gun) != null; }
    /** прицел некуда поставить: у пушки должна быть планка, а её нет */
    public static boolean missing(ItemStack gun, AttachmentType t) {
        if (t != AttachmentType.SCOPE) return false; String r = of(gun); if (r == null) return false; IGun g = IGun.getIGunOrNull(gun);
        return !r.equals(String.valueOf(g.getAttachmentId(gun, SLOT)));
    }
}
