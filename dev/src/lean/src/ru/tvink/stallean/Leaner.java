package ru.tvink.stallean;

/** Наклон игрока (миксин Player): куда хочет, где сейчас */
public interface Leaner {
    /** −1 влево, 0, 1 вправо */
    void stallean$want(int side);
    int stallean$want();
    /** −1…1, между тиками плавно */
    float stallean$lean(float pt);
    void stallean$tick();
}
