package ru.tvink.stalnpc.ai;

/** Запись в журнал игры (logs/latest.log). System.out.printf туда не попадает — только println, поэтому свой логгер. */
public final class Log {
    private Log() {}
    private static final org.slf4j.Logger L = org.slf4j.LoggerFactory.getLogger("stalnpc");
    public static void info(String s) { L.info(s); }
}
