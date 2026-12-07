package org.spongepowered.asm.mixin;
import java.lang.annotation.*;
@Retention(RetentionPolicy.RUNTIME) public @interface Shadow { String prefix() default "shadow$"; boolean remap() default true; String[] aliases() default {}; }
