package ru.tvink.stalnpc.ai;

import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/** Граната для игрока (Ф-1 или светошумовая): ПКМ — бросок (те же физика и взрыв, что у НПС). */
public class GrenadeItem extends Item {
    private final boolean flash;
    private boolean smoke;
    public GrenadeItem smoke() { smoke = true; return this; }
    public GrenadeItem(Properties p, boolean flash) { super(p); this.flash = flash; }

    @Override
    public InteractionResultHolder<ItemStack> use(Level lv, Player pl, InteractionHand hand) {
        ItemStack st = pl.getItemInHand(hand);
        lv.playSound(null, pl.getX(), pl.getY(), pl.getZ(), SoundEvents.SNOWBALL_THROW, SoundSource.PLAYERS, 0.6f, 0.6f);
        if (!lv.isClientSide) {
            GrenadeEntity g = smoke ? new SmokeEntity(lv, pl) : flash ? new FlashEntity(lv, pl) : new GrenadeEntity(lv, pl);
            g.setItem(st);
            g.shootFromRotation(pl, pl.getXRot(), pl.getYRot(), 0f, 1.1f, 1.0f);
            lv.addFreshEntity(g);
        }
        pl.getCooldowns().addCooldown(this, 20);
        if (!pl.getAbilities().instabuild) st.shrink(1);
        return InteractionResultHolder.sidedSuccess(st, lv.isClientSide);
    }
}
