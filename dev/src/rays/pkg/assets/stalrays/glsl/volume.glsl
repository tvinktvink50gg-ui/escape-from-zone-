uniform sampler3D Vol0, Vol1; uniform vec3 Org0, Org1, Size; uniform float Mix;
// r — доля солнца, g — свет неба; a — насколько точка внутри расчёта (к краям гаснет)
vec3 light(vec3 p) {
    vec3 a = (p + Org0) / Size, b = (p + Org1) / Size; vec2 x = texture(Vol0, a.xzy).rg, y = texture(Vol1, b.xzy).rg; vec3 e = min(a, 1. - a) * Size; float in_ = clamp(min(min(e.x, e.z), e.y + 4.) / 10., 0., 1.); return vec3(mix(y, x, Mix), in_);
}
