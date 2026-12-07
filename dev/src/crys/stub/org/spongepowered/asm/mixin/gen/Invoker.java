package org.spongepowered.asm.mixin.gen;
import java.lang.annotation.*;
@Retention(RetentionPolicy.RUNTIME) public @interface Invoker { String value() default ""; boolean remap() default true; }
