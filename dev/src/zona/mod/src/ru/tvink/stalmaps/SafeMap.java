package ru.tvink.stalmaps;

import java.util.HashMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Function;

/** Карта значений, которую можно спрашивать из нескольких потоков сразу: прорисовка чанков идёт в 10 потоков. */
public final class SafeMap<K, V> extends HashMap<K, V> {
    private final ConcurrentHashMap<K, V> in = new ConcurrentHashMap<>();
    @Override public V computeIfAbsent(K k, Function<? super K, ? extends V> f) { return in.computeIfAbsent(k, f); }
    @Override public V get(Object k) { return in.get(k); }
    @Override public V put(K k, V v) { return in.put(k, v); }
    @Override public boolean containsKey(Object k) { return in.containsKey(k); }
    @Override public V remove(Object k) { return in.remove(k); }
    @Override public void clear() { in.clear(); }
    @Override public int size() { return in.size(); }
}
