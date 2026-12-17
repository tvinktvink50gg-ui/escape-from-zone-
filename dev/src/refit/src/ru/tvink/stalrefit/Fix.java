package ru.tvink.stalrefit;

import com.mojang.blaze3d.vertex.PoseStack;
import org.joml.Matrix4f;

/** PoseStack.scale(s, -s, s) портит нормали (кубический корень от отрицательного числа) — свет ложился мозаикой.
 *  Как ванильные значки предметов: матрица позиции отдельно, нормали не трогаем. */
public final class Fix {
    public static void scale(PoseStack ps, float x, float y, float z) { ps.mulPoseMatrix(new Matrix4f().scaling(x, y, z)); }
}
