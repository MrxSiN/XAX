// Baseline arm (XAX_BENCHMARKS.md 15.0g): the HLSL twin of hash_records.batch, with the XAX module's bindings.
[[vk::binding(0, 0)]] StructuredBuffer<uint> src;
[[vk::binding(1, 0)]] RWStructuredBuffer<uint> dst;
[[vk::binding(2, 0)]] RWStructuredBuffer<uint> status;
struct Launch { uint count; };
[[vk::push_constant]] Launch launch;

uint rotr(uint x, uint k) { return (x >> k) | (x << (32u - k)); }

[numthreads(64, 1, 1)]
void main(uint3 id : SV_DispatchThreadID) {
    uint i = id.x;
    if (i >= launch.count) return;
    uint h = 0x811C9DC5u;
    for (uint j = 0u; j < 16u; ++j) h = rotr(h ^ src[i * 16u + j], 13u) * 0x85EBCA6Bu + 0xC2B2AE35u;
    h ^= rotr(h, 16u);
    h *= 0x27D4EB2Fu;
    h ^= rotr(h, 15u);
    dst[i] = h;
}
