package ru.tvink.stalinterior;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;

final class BeReg {
    private BeReg() {}
    static BlockEntityType<ZDoorBE> door(Block... b) { return BlockEntityType.Builder.of(ZDoorBE::new, b).build(null); }
    static BlockEntityType<MimicBE> make(Block... b) { return BlockEntityType.Builder.of(MimicBE::new, b).build(null); }
}
